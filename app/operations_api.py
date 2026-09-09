from datetime import date
from decimal import Decimal
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.db import Order,Part,Supplier,PurchaseOrder,Shipment,InventoryMovement
from app.operations import fulfill,receive,move_stock

def create_router(database,user,manager,visible,row):
    router=APIRouter(prefix='/api')
    class ShipmentInput(BaseModel):
        quantity:int=Field(gt=0,le=100000)
        delivered_date:date
        reference:str=Field(min_length=1,max_length=100,pattern=r'^[A-Za-z0-9][A-Za-z0-9._/-]*$')
    @router.get('/orders/{order_id}/shipments')
    def shipments(order_id:int,u=Depends(user),db=Depends(database)):
        if not db.scalar(visible(db,u).where(Order.id==order_id)):raise HTTPException(404,'Request not found')
        return [row(s) for s in db.scalars(select(Shipment).where(Shipment.order_id==order_id).order_by(Shipment.delivered_date,Shipment.id))]
    @router.post('/orders/{order_id}/shipments',status_code=201)
    def ship(order_id:int,body:ShipmentInput,u=Depends(manager),db=Depends(database)):
        try:
            shipment=fulfill(db,order_id,body.quantity,body.delivered_date,body.reference)
            db.commit();db.refresh(shipment);return row(shipment)
        except IntegrityError:
            db.rollback();raise HTTPException(409,'Shipment has already been recorded')
    class Adjustment(BaseModel):
        quantity:int=Field(ge=-100000,le=100000)
        reason:str=Field(min_length=3,max_length=200)
    @router.post('/parts/{part_id}/adjustments',status_code=201)
    def adjust(part_id:int,body:Adjustment,u=Depends(manager),db=Depends(database)):
        if body.quantity==0:raise HTTPException(422,'Adjustment must be nonzero')
        move_stock(db,part_id,body.quantity)
        movement=InventoryMovement(part_id=part_id,quantity=body.quantity,movement_date=date.today(),reason=body.reason)
        db.add(movement);db.commit();db.refresh(movement);return row(movement)
    @router.get('/inventory-movements')
    def movements(u=Depends(manager),db=Depends(database)):
        return [row(m) for m in db.scalars(select(InventoryMovement).order_by(InventoryMovement.id.desc()))]
    @router.get('/suppliers')
    def suppliers(u=Depends(manager),db=Depends(database)):
        return [row(s) for s in db.scalars(select(Supplier))]
    @router.get('/purchase-orders')
    def purchase_orders(u=Depends(user),db=Depends(database)):
        if u['role']=='customer':raise HTTPException(403,'Procurement access required')
        stmt=select(PurchaseOrder)
        if u['role']=='supplier':stmt=stmt.where(PurchaseOrder.supplier_id==u['entity_id'])
        return [row(p) for p in db.scalars(stmt.order_by(PurchaseOrder.expected_date))]
    class POInput(BaseModel):
        part_id:int=Field(gt=0)
        quantity:int=Field(gt=0,le=100000)
        cost:Decimal=Field(gt=0,max_digits=14,decimal_places=2)
        expected_date:date
    @router.post('/purchase-orders',status_code=201)
    def create_po(body:POInput,u=Depends(manager),db=Depends(database)):
        part=db.get(Part,body.part_id)
        if not part:raise HTTPException(422,'Unknown part')
        if body.expected_date<date.today():raise HTTPException(422,'Promise cannot precede order date')
        po=PurchaseOrder(**body.model_dump(),supplier_id=part.supplier_id,ordered_date=date.today())
        db.add(po);db.commit();db.refresh(po);return row(po)
    class Promise(BaseModel):
        expected_date:date
    @router.patch('/purchase-orders/{po_id}')
    def promise(po_id:int,body:Promise,u=Depends(user),db=Depends(database)):
        if u['role']=='customer':raise HTTPException(403,'Procurement access required')
        po=db.scalar(select(PurchaseOrder).where(PurchaseOrder.id==po_id).with_for_update())
        if not po or (u['role']=='supplier' and po.supplier_id!=u['entity_id']):raise HTTPException(404,'Purchase order not found')
        if po.received_date:raise HTTPException(409,'Received purchase orders are immutable')
        if body.expected_date<po.ordered_date:raise HTTPException(422,'Promise cannot precede order date')
        po.expected_date=body.expected_date;db.commit();return row(po)
    class Receipt(BaseModel):
        received_date:date
    @router.post('/purchase-orders/{po_id}/receipt')
    def receipt(po_id:int,body:Receipt,u=Depends(manager),db=Depends(database)):
        try:
            po=receive(db,po_id,body.received_date);db.commit();db.refresh(po);return row(po)
        except IntegrityError:
            db.rollback();raise HTTPException(409,'Receipt already recorded')
    return router
