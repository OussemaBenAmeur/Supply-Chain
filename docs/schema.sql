-- Generated from app/db.py; PostgreSQL dialect

CREATE TABLE customers (
	id SERIAL NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	PRIMARY KEY (id)
)

;

CREATE TABLE suppliers (
	id SERIAL NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	target_lead_days INTEGER NOT NULL, 
	PRIMARY KEY (id)
)

;

CREATE TABLE parts (
	id SERIAL NOT NULL, 
	sku VARCHAR(40) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	supplier_id INTEGER NOT NULL, 
	stock INTEGER NOT NULL, 
	reorder_point INTEGER NOT NULL, 
	unit_cost NUMERIC(12, 2) NOT NULL, 
	opening_stock INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (stock >= 0 AND reorder_point >= 0 AND unit_cost > 0), 
	UNIQUE (sku), 
	FOREIGN KEY(supplier_id) REFERENCES suppliers (id)
)

;

CREATE TABLE orders (
	id SERIAL NOT NULL, 
	customer_id INTEGER NOT NULL, 
	part_id INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	delivered_quantity INTEGER NOT NULL, 
	priority VARCHAR(20) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	team VARCHAR(40) NOT NULL, 
	created_date DATE NOT NULL, 
	expected_date DATE NOT NULL, 
	actual_date DATE, 
	processed_date DATE, 
	PRIMARY KEY (id), 
	CHECK (quantity > 0 AND delivered_quantity >= 0 AND delivered_quantity <= quantity), 
	CHECK (status IN ('Submitted','Procurement','Processing','Dispatched','Delivered')), 
	CHECK (priority IN ('Low','Normal','High','Critical')), 
	CHECK (expected_date >= created_date), 
	CHECK (actual_date IS NULL OR actual_date >= created_date), 
	CHECK ((status = 'Delivered' AND actual_date IS NOT NULL) OR (status <> 'Delivered' AND actual_date IS NULL)), 
	FOREIGN KEY(customer_id) REFERENCES customers (id), 
	FOREIGN KEY(part_id) REFERENCES parts (id)
)

;

CREATE TABLE purchase_orders (
	id SERIAL NOT NULL, 
	supplier_id INTEGER NOT NULL, 
	part_id INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	cost NUMERIC(14, 2) NOT NULL, 
	ordered_date DATE NOT NULL, 
	expected_date DATE NOT NULL, 
	received_date DATE, 
	PRIMARY KEY (id), 
	CHECK (quantity > 0 AND cost > 0), 
	FOREIGN KEY(supplier_id) REFERENCES suppliers (id), 
	FOREIGN KEY(part_id) REFERENCES parts (id)
)

;

CREATE TABLE shipments (
	id SERIAL NOT NULL, 
	order_id INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	delivered_date DATE NOT NULL, 
	reference VARCHAR(100) NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (quantity > 0), 
	FOREIGN KEY(order_id) REFERENCES orders (id), 
	UNIQUE (reference)
)

;

CREATE TABLE inventory_movements (
	id SERIAL NOT NULL, 
	part_id INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	movement_date DATE NOT NULL, 
	reason VARCHAR(200) NOT NULL, 
	shipment_id INTEGER, 
	purchase_order_id INTEGER, 
	PRIMARY KEY (id), 
	CHECK (quantity <> 0), 
	FOREIGN KEY(part_id) REFERENCES parts (id), 
	UNIQUE (shipment_id), 
	FOREIGN KEY(shipment_id) REFERENCES shipments (id), 
	UNIQUE (purchase_order_id), 
	FOREIGN KEY(purchase_order_id) REFERENCES purchase_orders (id)
)

;