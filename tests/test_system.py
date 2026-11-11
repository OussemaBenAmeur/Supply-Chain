import os,tempfile,unittest
from datetime import date,timedelta
os.environ['DATABASE_URL']=os.getenv('TEST_DATABASE_URL','sqlite:///'+tempfile.mktemp(suffix='.db'))
os.environ['DEMO_PASSWORD']='test-password-only'
from fastapi.testclient import TestClient
from app.main import app
from app.db import Session,Order
from pipeline.metrics import frames,calculate
from pipeline.run import validate_orders
class SystemTests(unittest.TestCase):
    def setUp(self):
        self.ctx=TestClient(app);self.client=self.ctx.__enter__();self.csrf=''
    def tearDown(self):self.ctx.__exit__(None,None,None)
    def login(self,role):
        r=self.client.post('/api/login',json={'username':role,'password':'test-password-only'})
        self.assertEqual(r.status_code,200);self.csrf=r.json()['csrf'];self.client.headers['X-CSRF-Token']=self.csrf
    def test_authentication_and_csrf(self):
        self.assertEqual(self.client.get('/api/orders').status_code,401)
        self.assertEqual(self.client.post('/api/login',json={'username':'manager','password':'wrong'}).status_code,401)
        self.login('manager');self.client.headers.pop('X-CSRF-Token')
        self.assertEqual(self.client.post('/api/logout').status_code,403)
    def test_customer_isolation_and_create(self):
        self.login('customer');rows=self.client.get('/api/orders').json()
        self.assertTrue(rows);self.assertTrue(all(o['customer_id']==1 for o in rows))
        self.assertEqual(self.client.get('/api/dashboard').status_code,403)
        body={'customer_id':2,'part_id':1,'quantity':2,'priority':'Critical','expected_date':str(date.today()+timedelta(days=10))}
        self.assertEqual(self.client.post('/api/orders',json=body).status_code,403)
        body['customer_id']=1;r=self.client.post('/api/orders',json=body);self.assertEqual(r.status_code,201)
        self.assertIn(str(r.json()['id']),self.client.get('/api/export').text)
    def test_supplier_scope(self):
        self.login('supplier');ids={p['id'] for p in self.client.get('/api/catalog').json()['parts']}
        self.assertTrue(all(o['part_id'] in ids for o in self.client.get('/api/orders').json()))
        self.assertEqual(self.client.get('/api/dashboard').status_code,403)
    def test_update_validation_and_persistence(self):
        self.login('manager');o=next(o for o in self.client.get('/api/orders').json() if o['status']!='Delivered')
        body={'status':'Delivered','expected_date':o['expected_date'],'actual_date':None,'delivered_quantity':o['quantity']}
        self.assertEqual(self.client.patch('/api/orders/'+str(o['id']),json=body).status_code,422)
        self.assertEqual(self.client.post('/api/orders/'+str(o['id'])+'/shipments',json={'quantity':o['quantity'],'delivered_date':str(date.today()),'reference':'legacy-test-delivery'}).status_code,201)
        with Session() as db:self.assertEqual(db.get(Order,o['id']).status,'Delivered')
    def test_kpi_arithmetic(self):
        with Session() as db:f=frames(db)
        o=f['orders'].iloc[:2].copy();o['status']='Delivered';o['created_date']=date(2026,1,1);o['expected_date']=date(2026,1,10);o['actual_date']=[date(2026,1,9),date(2026,1,12)];o['quantity']=10;o['delivered_quantity']=[9,10];o['processed_date']=date(2026,1,3);f['orders']=o
        k=calculate(f)['kpis'];self.assertEqual(k['otd'],50);self.assertEqual(k['otif'],0);self.assertEqual(k['processing_days'],2);self.assertEqual(k['backlog'],0)
    def test_quality_rejection(self):
        with Session() as db:f=frames(db)
        import pandas as pd
        source=f['orders'].iloc[:3].copy();source.loc[source.index[0],'quantity']=-1
        source=pd.concat([source,source.iloc[[1]]],ignore_index=True)
        good,bad=validate_orders(source);self.assertEqual(len(good),2);self.assertEqual(len(bad),2)
    def test_empty_metrics(self):
        with Session() as db:f=frames(db)
        f['orders']=f['orders'].iloc[:0];f['purchase_orders']=f['purchase_orders'].iloc[:0]
        k=calculate(f)['kpis'];self.assertIsNone(k['otd']);self.assertEqual(k['backlog'],0)
if __name__=='__main__':unittest.main()
