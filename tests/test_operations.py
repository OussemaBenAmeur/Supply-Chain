import unittest,uuid
from datetime import date,timedelta
import test_system  # Establish isolated DATABASE_URL before application imports.
from fastapi.testclient import TestClient
from app.main import app
from app.db import Session,Part,Order,InventoryMovement
from sqlalchemy import select,func

class OperationsTests(unittest.TestCase):
    def setUp(self):
        self.ctx=TestClient(app);self.c=self.ctx.__enter__();self.login('manager')
    def tearDown(self):self.ctx.__exit__(None,None,None)
    def login(self,role):
        r=self.c.post('/api/login',json={'username':role,'password':'test-password-only'})
        self.assertEqual(r.status_code,200);self.c.headers['X-CSRF-Token']=r.json()['csrf']
    def stock(self):
        with Session() as db:return db.get(Part,1).stock
    def new_order(self,quantity=4):
        r=self.c.post('/api/orders',json={'customer_id':1,'part_id':1,'quantity':quantity,'expected_date':str(date.today()+timedelta(days=3))})
        self.assertEqual(r.status_code,201);return r.json()['id']
    def shipment(self,id,qty,reference=None):
        return self.c.post(f'/api/orders/{id}/shipments',json={'quantity':qty,'delivered_date':str(date.today()),'reference':reference or uuid.uuid4().hex})
    def test_partial_then_complete_delivery(self):
        start=self.stock();oid=self.new_order()
        self.assertEqual(self.shipment(oid,1).status_code,201)
        with Session() as db:
            o=db.get(Order,oid);self.assertEqual(o.delivered_quantity,1);self.assertEqual(o.status,'Dispatched');self.assertIsNone(o.actual_date)
        self.assertEqual(self.stock(),start-1)
        self.assertEqual(self.shipment(oid,3).status_code,201)
        with Session() as db:self.assertEqual(db.get(Order,oid).status,'Delivered')
        self.assertEqual(self.stock(),start-4)
        self.assertEqual(len(self.c.get(f'/api/orders/{oid}/shipments').json()),2)
        self.assertEqual(self.shipment(oid,1).status_code,409)
    def test_failed_delivery_rolls_back(self):
        start=self.stock();oid=self.new_order(start+1)
        self.assertEqual(self.shipment(oid,start+1).status_code,409);self.assertEqual(self.stock(),start)
        self.assertEqual(self.c.get(f'/api/orders/{oid}/shipments').json(),[])
    def test_duplicate_and_overdelivery(self):
        start=self.stock();oid=self.new_order();ref=uuid.uuid4().hex
        self.assertEqual(self.shipment(oid,1,ref).status_code,201)
        self.assertEqual(self.shipment(oid,1,ref).status_code,409)
        self.assertEqual(self.shipment(oid,4).status_code,422)
        self.assertEqual(self.stock(),start-1)
    def test_receipt_and_duplicate_protection(self):
        start=self.stock();r=self.c.post('/api/purchase-orders',json={'part_id':1,'quantity':7,'cost':'42.10','expected_date':str(date.today())})
        self.assertEqual(r.status_code,201);pid=r.json()['id']
        path=f'/api/purchase-orders/{pid}/receipt';body={'received_date':str(date.today())}
        self.assertEqual(self.c.post(path,json=body).status_code,200);self.assertEqual(self.stock(),start+7)
        self.assertEqual(self.c.post(path,json=body).status_code,409);self.assertEqual(self.stock(),start+7)
        self.assertEqual(self.c.patch(f'/api/purchase-orders/{pid}',json={'expected_date':str(date.today())}).status_code,409)
    def test_adjustments_and_roles(self):
        start=self.stock()
        self.assertEqual(self.c.post('/api/parts/1/adjustments',json={'quantity':-start-1,'reason':'Cycle count'}).status_code,409)
        self.assertEqual(self.stock(),start)
        self.assertEqual(self.c.post('/api/parts/1/adjustments',json={'quantity':2,'reason':'Cycle count'}).status_code,201)
        self.assertEqual(self.stock(),start+2)
        self.login('supplier')
        self.assertTrue(all(p['supplier_id']==1 for p in self.c.get('/api/purchase-orders').json()))
        self.assertEqual(self.c.post('/api/parts/1/adjustments',json={'quantity':1,'reason':'test'}).status_code,403)
        self.assertEqual(self.c.get('/api/inventory-movements').status_code,403)
        self.login('customer');self.assertEqual(self.c.get('/api/purchase-orders').status_code,403)
    def test_supplier_promise_scope(self):
        po=next(p for p in self.c.get('/api/purchase-orders').json() if p['supplier_id']!=1 and p['received_date'] is None)
        self.login('supplier')
        self.assertEqual(self.c.patch(f"/api/purchase-orders/{po['id']}",json={'expected_date':po['expected_date']}).status_code,404)
    def test_cannot_bypass_ledger_via_update(self):
        oid=self.new_order();self.shipment(oid,1)
        r=self.c.patch(f'/api/orders/{oid}',json={'status':'Processing','expected_date':str(date.today()),'actual_date':None,'delivered_quantity':1})
        self.assertEqual(r.status_code,409)
        r=self.c.patch(f'/api/orders/{oid}',json={'status':'Delivered','expected_date':str(date.today()),'actual_date':str(date.today()),'delivered_quantity':4})
        self.assertEqual(r.status_code,422)

    def test_reports_and_dashboard_links_are_scoped(self):
        import os,json
        os.environ['DASHBOARD_LINKS']=json.dumps([{'name':'Manager dashboard','url':'https://example.com/report','roles':['manager']},{'name':'Unsafe','url':'javascript:alert(1)','roles':['manager']}])
        try:
            self.assertEqual(len(self.c.get('/api/dashboard-links').json()),1)
            self.assertEqual(self.c.get('/api/reports').status_code,200)
            self.assertEqual(self.c.get('/api/reports/unsupported').status_code,404)
            self.login('customer')
            self.assertEqual(self.c.get('/api/dashboard-links').json(),[])
            self.assertEqual(self.c.get('/api/reports').status_code,403)
            self.assertEqual(self.c.get('/api/reports/pdf').status_code,403)
        finally:os.environ.pop('DASHBOARD_LINKS',None)

    def test_partial_export_and_ingestion_protection(self):
        import tempfile,pandas as pd
        from pathlib import Path
        from pipeline.run import validate_orders
        from pipeline.ingest import ingest
        oid=self.new_order();self.assertEqual(self.shipment(oid,1).status_code,201)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'orders.csv';path.write_text(self.c.get('/api/export').text)
            source=pd.read_csv(path);good,bad=validate_orders(source)
            self.assertIn(oid,good.id.values)
            before=self.stock();result=ingest(path,directory)
            self.assertGreaterEqual(result['rejected'],1);self.assertEqual(self.stock(),before)
            rejected=pd.read_csv(Path(directory)/'ingestion_rejects.csv')
            self.assertIn(oid,rejected.id.values)
