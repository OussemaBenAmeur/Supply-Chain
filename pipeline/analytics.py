"""Time-separated evaluation; predictors use only information available at submission."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, brier_score_loss, roc_auc_score
from app.db import Session
from pipeline.metrics import frames

def run():
    with Session() as db: f=frames(db)
    o=f['orders']; o=o[o.status=='Delivered'].sort_values(['created_date','id']).copy()
    o['promise_days']=(pd.to_datetime(o.expected_date)-pd.to_datetime(o.created_date)).dt.days
    o['late']=(pd.to_datetime(o.actual_date)>pd.to_datetime(o.expected_date)).astype(int)
    dates=sorted(o.created_date.unique()); boundary=dates[int(len(dates)*.7)]
    train=o[o.created_date<boundary]; test=o[o.created_date>=boundary]
    cols=['part_id','priority','quantity','promise_days']
    results={}
    for name,model in [('majority',DummyClassifier(strategy='prior')),('logistic',make_pipeline(ColumnTransformer([('categories',OneHotEncoder(handle_unknown='ignore'),['part_id','priority']),('numbers','passthrough',['quantity','promise_days'])]),LogisticRegression(max_iter=1000)))]:
        model.fit(train[cols],train.late);prob=model.predict_proba(test[cols])[:,list(model.classes_).index(1)]
        results[name]={'accuracy':accuracy_score(test.late,prob>=.5),'brier':brier_score_loss(test.late,prob),'roc_auc':roc_auc_score(test.late,prob) if test.late.nunique()==2 else None}
        if name=='logistic':
            active=f['orders'][f['orders'].status!='Delivered'].copy()
            active['promise_days']=(pd.to_datetime(active.expected_date)-pd.to_datetime(active.created_date)).dt.days
            if len(active):
                active['late_probability']=model.predict_proba(active[cols])[:,1]
                active[['id','late_probability']].to_csv('reports/request_risk.csv',index=False)
    po=f['purchase_orders'].dropna(subset=['received_date']).copy();po['lead_days']=(pd.to_datetime(po.received_date)-pd.to_datetime(po.ordered_date)).dt.days
    po['median']=po.groupby('supplier_id').lead_days.transform('median');po['mad']=(po.lead_days-po['median']).abs().groupby(po.supplier_id).transform('median')
    po['abnormal']=(po.lead_days-po['median']).abs()>3*po.mad.clip(lower=1)
    po.to_csv('reports/supplier_anomalies.csv',index=False)
    results['evaluation']={'train':len(train),'test':len(test),'split_date':str(boundary),'note':'Synthetic outcomes are randomized; model may not beat baseline. No causal or production claims.'}
    Path('reports/analytics.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
if __name__=='__main__':run()
