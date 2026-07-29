from datetime import date
import pandas as pd
from sqlalchemy import select
from app.db import Order, Part, Supplier, Customer, PurchaseOrder, Shipment, InventoryMovement

def frames(db):
    return {m.__tablename__: pd.DataFrame([dict((c.name,getattr(r,c.name)) for c in m.__table__.columns) for r in db.scalars(select(m))],columns=[c.name for c in m.__table__.columns]) for m in [Order,Part,Supplier,Customer,PurchaseOrder,Shipment,InventoryMovement]}

def calculate(f, as_of=None):
    today=pd.Timestamp(as_of or date.today())
    o=f['orders'].copy(); p=f['parts'].copy(); po=f['purchase_orders'].copy()
    for k in ['created_date','expected_date','actual_date','processed_date']: o[k]=pd.to_datetime(o[k])
    for k in ['ordered_date','expected_date','received_date']: po[k]=pd.to_datetime(po[k])
    done=o[(o.status=='Delivered') & (o.actual_date<=today)]; active=o[(o.status!='Delivered') & (o.created_date<=today)]
    received=po[po.received_date<=today]
    pct=lambda v: round(float(v.mean()*100),1) if len(v) else None
    avg=lambda v: round(float(v.mean()),1) if len(v) else None
    inventory_value=float((p.stock*p.unit_cost.astype(float)).sum())
    average_value=float(((p.opening_stock+p.stock)/2*p.unit_cost.astype(float)).sum())
    costs=p[['id','unit_cost']].rename(columns={'id':'part_id'})
    fulfilled=done[['part_id','delivered_quantity']].merge(costs,on='part_id')
    cogs=float((fulfilled.delivered_quantity*fulfilled.unit_cost.astype(float)).sum())
    # Open requests contribute the delivered portions through dated shipment events.
    if 'shipments' in f and len(f['shipments']):
        shipped=f['shipments'].copy()
        shipped=shipped[pd.to_datetime(shipped.delivered_date)<=today]
        partial=shipped.merge(active[['id','part_id']],left_on='order_id',right_on='id').merge(costs,on='part_id')
        cogs+=float((partial.quantity*partial.unit_cost.astype(float)).sum())

    kpis={'otd':pct(done.actual_date<=done.expected_date),'otif':pct((done.actual_date<=done.expected_date)&(done.delivered_quantity==done.quantity)), 'processing_days':avg((o[o.processed_date<=today].processed_date-o[o.processed_date<=today].created_date).dt.days), 'supplier_lead_days':avg((received.received_date-received.ordered_date).dt.days), 'backlog':len(active), 'stockout_rate':pct(p.stock==0), 'supplier_reliability':pct(received.received_date<=received.expected_date), 'resolution_days':avg((done.actual_date-done.created_date).dt.days), 'inventory_turnover':round(cogs/average_value,2) if average_value else None, 'inventory_value':round(inventory_value,2), 'overdue':int((active.expected_date<today).sum()), 'delivered':len(done)}
    suppliers=[]
    for s in f['suppliers'].to_dict('records'):
        sub=received[received.supplier_id==s['id']]
        suppliers.append({**s,'reliability':pct(sub.received_date<=sub.expected_date),'lead_days':avg((sub.received_date-sub.ordered_date).dt.days),'received':len(sub)})
    trends=[]
    for month,sub in done.groupby(done.actual_date.dt.strftime('%Y-%m')):
        trends.append({'month':month,'otd':pct(sub.actual_date<=sub.expected_date),'deliveries':len(sub)})
    return {'as_of':str(today.date()),'kpis':kpis,'workload':active.groupby('team').size().to_dict(),'suppliers':suppliers,'trends':trends}
