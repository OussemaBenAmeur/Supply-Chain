"""Transactional stock operations. Conditional updates prevent double consumption."""
from datetime import date
from fastapi import HTTPException
from sqlalchemy import select, update, func
from app.db import Part, Order, PurchaseOrder, Shipment, InventoryMovement

def move_stock(db,part_id,delta):
    result=db.execute(update(Part).where(Part.id==part_id,Part.stock+delta>=0).values(stock=Part.stock+delta))
    if result.rowcount!=1: raise HTTPException(409,'Insufficient stock or unknown part')

def fulfill(db,order_id,quantity,delivered_date,reference):
    order=db.scalar(select(Order).where(Order.id==order_id).with_for_update())
    if not order: raise HTTPException(404,'Request not found')
    if db.scalar(select(Shipment.id).where(Shipment.reference==reference)): raise HTTPException(409,'Shipment reference already recorded')
    if order.status=='Delivered': raise HTTPException(409,'Request is already closed')
    if not order.created_date<=delivered_date<=date.today(): raise HTTPException(422,'Invalid delivery date')
    last=db.scalar(select(func.max(Shipment.delivered_date)).where(Shipment.order_id==order.id))
    if last and delivered_date<last: raise HTTPException(422,'Delivery date cannot precede the previous shipment')
    total=order.delivered_quantity+quantity
    if total>order.quantity: raise HTTPException(422,'Shipment exceeds remaining quantity')
    claimed=db.execute(update(Order).where(Order.id==order.id,Order.delivered_quantity==order.delivered_quantity,Order.status==order.status).values(delivered_quantity=total))
    if claimed.rowcount!=1:raise HTTPException(409,'Request changed; reload before recording delivery')
    move_stock(db,order.part_id,-quantity)
    shipment=Shipment(order_id=order.id,quantity=quantity,delivered_date=delivered_date,reference=reference)
    db.add(shipment);db.flush()
    db.add(InventoryMovement(part_id=order.part_id,quantity=-quantity,movement_date=delivered_date,reason='Customer delivery',shipment_id=shipment.id))
    order.delivered_quantity=total
    order.status='Delivered' if total==order.quantity else 'Dispatched'
    order.actual_date=delivered_date if total==order.quantity else None
    order.team='Logistics'
    if not order.processed_date:order.processed_date=delivered_date
    return shipment

def receive(db,po_id,received_date):
    po=db.scalar(select(PurchaseOrder).where(PurchaseOrder.id==po_id).with_for_update())
    if not po:raise HTTPException(404,'Purchase order not found')
    if po.received_date:raise HTTPException(409,'Purchase order already received')
    if not po.ordered_date<=received_date<=date.today():raise HTTPException(422,'Invalid receipt date')
    # A conditional claim also protects SQLite, where FOR UPDATE is ignored.
    result=db.execute(update(PurchaseOrder).where(PurchaseOrder.id==po.id,PurchaseOrder.received_date.is_(None)).values(received_date=received_date))
    if result.rowcount!=1:raise HTTPException(409,'Purchase order already received')
    move_stock(db,po.part_id,po.quantity)
    db.add(InventoryMovement(part_id=po.part_id,quantity=po.quantity,movement_date=received_date,reason='Purchase order receipt',purchase_order_id=po.id))
    return po
