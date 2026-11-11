import unittest
from pipeline.publish_sheets import aggregate_rows,requests_for

class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.snapshot={'as_of':'2026-11-26','kpis':{'otd':75.6,'otif':None},'suppliers':[{'id':1,'name':'Test supplier','target_lead_days':10,'reliability':90.,'lead_days':11.,'received':2}],'trends':[{'month':'2026-11','otd':75.6,'deliveries':3}],'workload':{'Warehouse':2}}
        self.metadata={'sheets':[{'properties':{'sheetId':i,'title':name,'gridProperties':{'rowCount':50,'columnCount':26}}} for i,name in enumerate(['KPIs','Suppliers','Trends','Workload'])]}
    def test_aggregates_are_typed_and_no_order_records(self):
        tables=aggregate_rows(self.snapshot)
        self.assertEqual(set(tables),{'KPIs','Suppliers','Trends','Workload'})
        self.assertEqual(tables['KPIs'][1],['otd',75.6,'2026-11-26'])
        self.assertNotIn('customer_id',str(tables))
    def test_missing_tabs_fail_before_mutation(self):
        with self.assertRaises(ValueError):requests_for(self.snapshot,{'sheets':[]})
    def test_stale_rows_cleared_and_numeric_cells_preserved(self):
        req=requests_for(self.snapshot,self.metadata)
        self.assertEqual(len(req),4)
        cells=req[0]['updateCells'];self.assertEqual(cells['range']['endRowIndex'],50)
        self.assertEqual(cells['fields'],'userEnteredValue')
        self.assertEqual(cells['rows'][1]['values'][1]['userEnteredValue'],{'numberValue':75.6})
        self.assertEqual(cells['rows'][2]['values'][1],{})
    def test_charts_extend_without_mutating_metadata(self):
        self.metadata['sheets'][2]['charts']=[{'chartId':20,'spec':{'title':'OTD','basicChart':{'domains':[{'domain':{'sourceRange':{'sources':[{'sheetId':2,'startRowIndex':0,'endRowIndex':7,'startColumnIndex':0,'endColumnIndex':1}]}}}]}}}]
        req=requests_for(self.snapshot,self.metadata)
        chart=next(r['updateChartSpec'] for r in req if 'updateChartSpec' in r)
        self.assertEqual(chart['spec']['basicChart']['domains'][0]['domain']['sourceRange']['sources'][0]['endRowIndex'],2)
        self.assertEqual(self.metadata['sheets'][2]['charts'][0]['spec']['basicChart']['domains'][0]['domain']['sourceRange']['sources'][0]['endRowIndex'],7)
