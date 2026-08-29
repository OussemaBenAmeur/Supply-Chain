"""Validate and transactionally upsert an operational orders CSV into the database.

Intended for a trusted scheduled data source, not an untrusted web upload.
Rejected records are retained; valid rows are committed in one transaction.
"""
import argparse,json
from pathlib import Path
from datetime import date
import pandas as pd
from app.db import Session,Order,Shipment
from sqlalchemy import select
from pipeline.metrics import frames
from pipeline.run import validate_orders
from pipeline.seed import seed

def ingest(path,output='reports'):
    seed(); dest=Path(output);dest.mkdir(parents=True,exist_ok=True)
    source=pd.read_csv(path);clean,rejected=validate_orders(source)
    with Session.begin() as db:
        f=frames(db)
        fk=~clean.customer_id.isin(f['customers'].id)|~clean.part_id.isin(f['parts'].id)
        rejected=pd.concat([rejected,clean[fk].assign(reason='unknown customer or part')]);clean=clean[~fk]
        protected=clean.id.isin(list(db.scalars(select(Shipment.order_id))))
        rejected=pd.concat([rejected,clean[protected].assign(reason='request has shipment ledger entries; use operational API')]);clean=clean[~protected]
        for _,record in clean.iterrows():
            values={k:int(record[k]) for k in ['id','customer_id','part_id','quantity','delivered_quantity']}
            values.update({k:str(record[k]) for k in ['status','priority']})
            values['team']={'Submitted':'Customer service','Procurement':'Procurement','Processing':'Warehouse','Dispatched':'Logistics','Delivered':'Logistics'}[values['status']]
            for k in ['created_date','expected_date','actual_date','processed_date']:
                values[k]=None if pd.isna(record[k]) else record[k].date()
            db.merge(Order(**values))
        db.flush()
        from pipeline.sequences import sync_sequences
        sync_sequences(db,['orders'])
    rejected.to_csv(dest/'ingestion_rejects.csv',index=False)
    result={'source':len(source),'upserted':len(clean),'rejected':len(rejected)}
    (dest/'ingestion_quality.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--out',default='reports');a=p.parse_args();print(ingest(a.csv,a.out))
