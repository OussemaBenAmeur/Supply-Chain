import csv, io, os, secrets, hashlib, hmac, time
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, func
from app.db import Session, Order, Part, Customer, Supplier, PurchaseOrder, Shipment
from pipeline.metrics import frames, calculate
from pipeline.seed import seed

# Opaque sessions are held only on the server; restarting revokes all sessions.
sessions={}
PASSWORD=os.getenv('DEMO_PASSWORD')
if not PASSWORD: PASSWORD=secrets.token_urlsafe(12)
PASSWORD_HASH=hashlib.scrypt(PASSWORD.encode(),salt=b'supply-chain-demo',n=16384,r=8,p=1)
@asynccontextmanager
async def lifespan(app):
    seed()
    if not os.getenv('DEMO_PASSWORD'):
        print(f'Local demo password (all demo accounts): {PASSWORD}',flush=True)
    yield
app=FastAPI(title='Supply Chain Operations',lifespan=lifespan)
app.mount('/static',StaticFiles(directory=Path(__file__).parent/'static'),name='static')
def database():
    with Session() as db: yield db

def user(request:Request):
    token=request.cookies.get('session')
    entry=sessions.get(token)
    if not entry or entry['expires']<time.time(): raise HTTPException(401,'Sign in to continue')
    if request.method not in ('GET','HEAD','OPTIONS') and not hmac.compare_digest(request.headers.get('X-CSRF-Token',''),entry['csrf']): raise HTTPException(403,'Invalid CSRF token')
    return entry

def manager(u=Depends(user)):
    if u['role']!='manager': raise HTTPException(403,'Manager access required')
    return u
class Login(BaseModel):
    username: Literal['manager','customer','supplier']
    password: str = Field(max_length=200)
@app.post('/api/login')
def login(body:Login,response:Response):
    supplied=hashlib.scrypt(body.password.encode(),salt=b'supply-chain-demo',n=16384,r=8,p=1)
    if not hmac.compare_digest(supplied,PASSWORD_HASH): raise HTTPException(401,'Invalid credentials')
    token=secrets.token_urlsafe(32); csrf=secrets.token_urlsafe(24)
    sessions[token]={'role':body.username,'entity_id':1,'csrf':csrf,'expires':time.time()+28800}
    response.set_cookie('session',token,httponly=True,samesite='strict',secure=os.getenv('COOKIE_SECURE')=='true',max_age=28800)
    return {'role':body.username,'csrf':csrf}
@app.get('/api/me')
def me(u=Depends(user)): return {'role':u['role'],'csrf':u['csrf']}
@app.post('/api/logout')
def logout(request:Request,response:Response,u=Depends(user)):
    sessions.pop(request.cookies.get('session'),None); response.delete_cookie('session'); return {'ok':True}
def visible(db,u):
    stmt=select(Order)
    if u['role']=='customer': stmt=stmt.where(Order.customer_id==u['entity_id'])
    if u['role']=='supplier': stmt=stmt.join(Part).where(Part.supplier_id==u['entity_id'])
    return stmt

def row(r): return {c.name:getattr(r,c.name) for c in r.__table__.columns}
@app.get('/api/orders')
def orders(u=Depends(user),db=Depends(database)):
    return [row(o) for o in db.scalars(visible(db,u).order_by(Order.expected_date))]
@app.get('/api/catalog')
def catalog(u=Depends(user),db=Depends(database)):
    parts=select(Part)
    if u['role']=='supplier': parts=parts.where(Part.supplier_id==u['entity_id'])
    return {'parts':[{'id':p.id,'sku':p.sku,'name':p.name,**({'stock':p.stock,'reorder_point':p.reorder_point,'unit_cost':float(p.unit_cost)} if u['role']=='manager' else {})} for p in db.scalars(parts)],'customers':[row(c) for c in db.scalars(select(Customer).where(Customer.id==u['entity_id']) if u['role']=='customer' else select(Customer))] if u['role']!='supplier' else []}
@app.get('/api/dashboard')
def dashboard(u=Depends(manager),db=Depends(database)): return calculate(frames(db))
class NewOrder(BaseModel):
    customer_id:int=Field(gt=0)
    part_id:int=Field(gt=0)
    quantity:int=Field(gt=0,le=100000)
    priority:Literal['Low','Normal','High','Critical']='Normal'
    expected_date:date
@app.post('/api/orders',status_code=201)
def create(body:NewOrder,u=Depends(user),db=Depends(database)):
    if u['role']=='supplier': raise HTTPException(403,'Suppliers cannot submit customer requests')
    if u['role']=='customer' and body.customer_id!=u['entity_id']: raise HTTPException(403,'Customer account mismatch')
    if body.expected_date<date.today(): raise HTTPException(422,'Expected date must be today or later')
    if not db.get(Customer,body.customer_id) or not db.get(Part,body.part_id): raise HTTPException(422,'Unknown customer or part')
    o=Order(**body.model_dump(),status='Submitted',team='Customer service',created_date=date.today(),delivered_quantity=0)
    db.add(o); db.commit(); db.refresh(o); return row(o)
class Delivery(BaseModel):
    status:Literal['Submitted','Procurement','Processing','Dispatched','Delivered']
    expected_date:date
    actual_date:date|None=None
    delivered_quantity:int=Field(ge=0)
@app.patch('/api/orders/{order_id}')
def update(order_id:int,body:Delivery,u=Depends(user),db=Depends(database)):
    if u['role']=='customer': raise HTTPException(403,'Customers cannot update delivery records')
    o=db.scalar(visible(db,u).where(Order.id==order_id).with_for_update())
    if not o: raise HTTPException(404,'Request not found')
    if o.status=='Delivered' and body.expected_date!=o.expected_date:raise HTTPException(409,'Closed delivery promises cannot be changed')
    if body.expected_date<o.created_date or body.delivered_quantity>o.quantity: raise HTTPException(422,'Invalid date or delivered quantity')
    if body.status=='Delivered' and (body.actual_date is None or not o.created_date<=body.actual_date<=date.today()): raise HTTPException(422,'Delivery requires a valid actual date')
    if body.delivered_quantity!=o.delivered_quantity or body.actual_date!=o.actual_date or (body.status=='Delivered' and o.status!='Delivered'):
        raise HTTPException(422,'Record delivery quantities through the shipment action')
    if o.status=='Delivered' and body.status!='Delivered':raise HTTPException(409,'Closed requests cannot be reopened')
    if db.scalar(select(func.count()).select_from(Shipment).where(Shipment.order_id==o.id)) and body.status not in ['Dispatched','Delivered']:
        raise HTTPException(409,'A partially delivered request must remain Dispatched')
    if u['role']=='supplier' and body.status!=o.status: raise HTTPException(403,'Only managers can change fulfillment stage')
    for k,v in body.model_dump().items(): setattr(o,k,v)
    o.team={'Submitted':'Customer service','Procurement':'Procurement','Processing':'Warehouse','Dispatched':'Logistics','Delivered':'Logistics'}[o.status]
    if o.status in ['Processing','Dispatched','Delivered'] and not o.processed_date: o.processed_date=date.today()
    db.commit(); return row(o)
@app.get('/api/export')
def export(u=Depends(user),db=Depends(database)):
    rows=[row(o) for o in db.scalars(visible(db,u))]
    out=io.StringIO(); writer=csv.DictWriter(out,fieldnames=[c.name for c in Order.__table__.columns]); writer.writeheader(); writer.writerows(rows)
    return Response(out.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=orders.csv'})
@app.get('/health')
def health(): return {'status':'ok'}
@app.get('/')
def index(): return FileResponse(Path(__file__).parent/'static/index.html')

from app.operations_api import create_router
app.include_router(create_router(database,user,manager,visible,row))
from app.reporting_api import create_router as create_reporting_router
app.include_router(create_reporting_router(user,manager))
