"""Deterministic, fictional industrial data. Never overwrites an existing database."""
import random
from datetime import date, timedelta
from sqlalchemy import select
from app.db import Base, engine, Session, Customer, Supplier, Part, Order, PurchaseOrder

def seed(as_of=None):
    today = as_of or date.today()
    rng = random.Random(42)
    Base.metadata.create_all(engine)
    with Session.begin() as db:
        if db.scalar(select(Customer.id).limit(1)): return
        db.add_all([Customer(id=i+1, name=n) for i,n in enumerate(['Northline Manufacturing','Atlas Works','Meridian Industrial','Delta Assembly','Pioneer Systems','Coastal Engineering'])])
        db.add_all([Supplier(id=i+1,name=n,target_lead_days=t) for i,(n,t) in enumerate([('Kern Components',14),('Vectra Metals',21),('Nord Bearings',10),('Helix Hydraulics',18)])])
        db.flush()
        names = ['Precision bearing','Hydraulic seal','Drive belt','Pressure valve','Steel coupling','Oil filter','Sensor assembly','Motor bracket','Pneumatic cylinder','Gear set','Relay module','Pump impeller']
        for i,n in enumerate(names,1):
            db.add(Part(id=i,sku=f'SP-{1000+i}',name=n,supplier_id=(i-1)%4+1,stock=0 if i in [2,9] else rng.randint(10,180),opening_stock=150,reorder_point=35,unit_cost=round(rng.uniform(18,750),2)))
        db.flush()
        for i in range(1,361):
            created=today-timedelta(days=rng.randint(3,180)); expected=created+timedelta(days=rng.randint(10,35))
            delivered=expected<today-timedelta(days=12) or (expected<=today and rng.random()<.65)
            actual=min(today,expected+timedelta(days=rng.choices([-3,0,4,11],[2,5,2,1])[0])) if delivered else None
            qty=rng.randint(1,24)
            status='Delivered' if delivered else rng.choice(['Submitted','Procurement','Processing','Dispatched'])
            db.add(Order(id=i,customer_id=rng.randint(1,6),part_id=rng.randint(1,12),quantity=qty,delivered_quantity=qty if delivered and rng.random()<.92 else (max(0,qty-2) if delivered else 0),priority=rng.choices(['Low','Normal','High','Critical'],[1,5,3,1])[0],status=status,team={'Submitted':'Customer service','Procurement':'Procurement','Processing':'Warehouse','Dispatched':'Logistics','Delivered':'Logistics'}[status],created_date=created,expected_date=expected,actual_date=actual,processed_date=created+timedelta(days=2) if status!='Submitted' else None))
        for i in range(1,121):
            part=(i-1)%12+1; supplier=(part-1)%4+1
            ordered=today-timedelta(days=rng.randint(7,180)); expected=ordered+timedelta(days=[14,21,10,18][supplier-1])
            received=expected+timedelta(days=rng.choice([-2,0,0,3,8]))
            db.add(PurchaseOrder(id=i,supplier_id=supplier,part_id=part,quantity=40,cost=round(rng.uniform(800,8000),2),ordered_date=ordered,expected_date=expected,received_date=received if received<=today else None))
        db.flush()
        from pipeline.sequences import sync_sequences
        sync_sequences(db,['customers','suppliers','parts','orders','purchase_orders'])
if __name__ == '__main__': seed()
