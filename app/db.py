import os
from datetime import date
from sqlalchemy import create_engine, event, ForeignKey, CheckConstraint, String, Date, Integer, Numeric
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./supply_chain.db')
engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False} if DATABASE_URL.startswith('sqlite') else {})
if DATABASE_URL.startswith('sqlite'):
    @event.listens_for(engine, 'connect')
    def enable_fk(connection, _):
        connection.execute('PRAGMA foreign_keys=ON')
Session = sessionmaker(engine)
class Base(DeclarativeBase): pass
class Customer(Base):
    __tablename__ = 'customers'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
class Supplier(Base):
    __tablename__ = 'suppliers'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    target_lead_days: Mapped[int]
class Part(Base):
    __tablename__ = 'parts'
    __table_args__ = (CheckConstraint('stock >= 0 AND reorder_point >= 0 AND unit_cost > 0'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    supplier_id: Mapped[int] = mapped_column(ForeignKey('suppliers.id'))
    stock: Mapped[int]
    reorder_point: Mapped[int]
    unit_cost: Mapped[float] = mapped_column(Numeric(12, 2))
    opening_stock: Mapped[int]
class Order(Base):
    __tablename__ = 'orders'
    __table_args__ = (
        CheckConstraint('quantity > 0 AND delivered_quantity >= 0 AND delivered_quantity <= quantity'),
        CheckConstraint("status IN ('Submitted','Procurement','Processing','Dispatched','Delivered')"),
        CheckConstraint("priority IN ('Low','Normal','High','Critical')"),
        CheckConstraint('expected_date >= created_date'),
        CheckConstraint('actual_date IS NULL OR actual_date >= created_date'),
        CheckConstraint("(status = 'Delivered' AND actual_date IS NOT NULL) OR (status <> 'Delivered' AND actual_date IS NULL)"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey('customers.id'))
    part_id: Mapped[int] = mapped_column(ForeignKey('parts.id'))
    quantity: Mapped[int]
    delivered_quantity: Mapped[int] = mapped_column(default=0)
    priority: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))
    team: Mapped[str] = mapped_column(String(40))
    created_date: Mapped[date] = mapped_column(Date)
    expected_date: Mapped[date] = mapped_column(Date)
    actual_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    processed_date: Mapped[date | None] = mapped_column(Date, nullable=True)
class PurchaseOrder(Base):
    __tablename__ = 'purchase_orders'
    __table_args__ = (CheckConstraint('quantity > 0 AND cost > 0'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey('suppliers.id'))
    part_id: Mapped[int] = mapped_column(ForeignKey('parts.id'))
    quantity: Mapped[int]
    cost: Mapped[float] = mapped_column(Numeric(14, 2))
    ordered_date: Mapped[date] = mapped_column(Date)
    expected_date: Mapped[date] = mapped_column(Date)
    received_date: Mapped[date | None] = mapped_column(Date, nullable=True)

class Shipment(Base):
    __tablename__ = 'shipments'
    __table_args__ = (CheckConstraint('quantity > 0'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey('orders.id'), index=True)
    quantity: Mapped[int]
    delivered_date: Mapped[date] = mapped_column(Date)
    reference: Mapped[str] = mapped_column(String(100), unique=True)

class InventoryMovement(Base):
    __tablename__ = 'inventory_movements'
    __table_args__ = (CheckConstraint('quantity <> 0'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    part_id: Mapped[int] = mapped_column(ForeignKey('parts.id'), index=True)
    quantity: Mapped[int]
    movement_date: Mapped[date] = mapped_column(Date)
    reason: Mapped[str] = mapped_column(String(200))
    shipment_id: Mapped[int | None] = mapped_column(ForeignKey('shipments.id'), nullable=True, unique=True)
    purchase_order_id: Mapped[int | None] = mapped_column(ForeignKey('purchase_orders.id'), nullable=True, unique=True)
