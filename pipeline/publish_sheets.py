"""Publish one aggregate snapshot atomically, preserving native formatting and charts."""
import argparse
import copy
import json
from pathlib import Path

DEFAULT_SPREADSHEET_ID = '1LxJwVJfTPMZ56xVeH1jQ9o9fgMm9P0vTRE_XzWIJu5U'

def aggregate_rows(snapshot):
    supplier_fields=['id','name','target_lead_days','reliability','lead_days','received']
    return {
        'KPIs':[['metric','value','as_of']]+[[k,v,snapshot['as_of']] for k,v in snapshot['kpis'].items()],
        'Suppliers':[supplier_fields]+[[s[k] for k in supplier_fields] for s in snapshot['suppliers']],
        'Trends':[['month','otd','deliveries']]+[[s[k] for k in ['month','otd','deliveries']] for s in snapshot['trends']],
        'Workload':[['team','open_requests']]+[[k,v] for k,v in snapshot['workload'].items()],
    }

def requests_for(snapshot,metadata):
    sheets={s['properties']['title']:s for s in metadata['sheets']}
    tables=aggregate_rows(snapshot)
    missing=set(tables)-set(sheets)
    if missing:raise ValueError(f'Missing required tabs: {sorted(missing)}')
    requests=[]
    for title,rows in tables.items():
        sheet=sheets[title];prop=sheet['properties'];sheet_id=prop['sheetId']
        grid=prop['gridProperties'];height=max(grid['rowCount'],len(rows));width=len(rows[0])
        if height>grid['rowCount'] or width>grid['columnCount']:
            requests.append({'updateSheetProperties':{'properties':{'sheetId':sheet_id,'gridProperties':{'rowCount':height,'columnCount':max(width,grid['columnCount'])}},'fields':'gridProperties(rowCount,columnCount)'}})
        def cell(value):
            if value is None:return {}
            return {'userEnteredValue':{'numberValue':value} if isinstance(value,(int,float)) else {'stringValue':str(value)}}
        # Rows omitted within the bounded range are cleared, removing stale values.
        requests.append({'updateCells':{'range':{'sheetId':sheet_id,'startRowIndex':0,'endRowIndex':height,'startColumnIndex':0,'endColumnIndex':width},'rows':[{'values':[cell(v) for v in r]} for r in rows],'fields':'userEnteredValue'}})
        for chart in sheet.get('charts',[]):
            spec=copy.deepcopy(chart['spec'])
            def extend(obj):
                if isinstance(obj,dict):
                    if obj.get('sheetId')==sheet_id and 'endRowIndex' in obj:obj['endRowIndex']=len(rows)
                    for v in obj.values():extend(v)
                elif isinstance(obj,list):
                    for v in obj:extend(v)
            extend(spec)
            requests.append({'updateChartSpec':{'chartId':chart['chartId'],'spec':spec}})
    return requests

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--spreadsheet-id',default=DEFAULT_SPREADSHEET_ID);parser.add_argument('--reports',default='reports');parser.add_argument('--dry-run',action='store_true');args=parser.parse_args()
    snapshot=json.loads((Path(args.reports)/'kpis.json').read_text())
    if args.dry_run:
        print(json.dumps(aggregate_rows(snapshot),indent=2));return
    import google.auth
    from googleapiclient.discovery import build
    credentials,_=google.auth.default(scopes=['https://www.googleapis.com/auth/spreadsheets'])
    service=build('sheets','v4',credentials=credentials)
    metadata=service.spreadsheets().get(spreadsheetId=args.spreadsheet_id,fields='sheets(properties,charts)').execute()
    service.spreadsheets().batchUpdate(spreadsheetId=args.spreadsheet_id,body={'requests':requests_for(snapshot,metadata)}).execute()
    print(f'Published snapshot {snapshot["as_of"]} to four aggregate tabs')
if __name__=='__main__':main()
