"""Snapshot, quality checks, KPI aggregation, and portable reporting."""
import argparse, json, csv, zipfile
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape
import pandas as pd
from app.db import Session
from pipeline.metrics import frames, calculate
from pipeline.seed import seed

def validate_orders(df):
    data=df.copy()
    required=['id','customer_id','part_id','quantity','delivered_quantity','created_date','expected_date','status','priority']
    missing=set(required)-set(data.columns)
    if missing: raise ValueError(f'Missing columns: {sorted(missing)}')
    duplicate=data.duplicated('id',keep='first')
    bad=data[required].isna().any(axis=1)
    for col in ['id','customer_id','part_id','quantity','delivered_quantity']:
        data[col]=pd.to_numeric(data[col],errors='coerce')
        bad |= data[col].isna() | (data[col]%1!=0)
    bad |= (data.quantity<=0)|(data.delivered_quantity<0)|(data.delivered_quantity>data.quantity)
    for col in ['created_date','expected_date','actual_date','processed_date']:
        if col not in data: data[col]=None
        original=data[col].notna()
        data[col]=pd.to_datetime(data[col],errors='coerce')
        if col in ['created_date','expected_date']: bad |= data[col].isna()
        else: bad |= original & data[col].isna()
    bad |= data.created_date>pd.Timestamp(date.today())
    bad |= data.processed_date<data.created_date
    bad |= data.processed_date>pd.Timestamp(date.today())
    bad |= data.expected_date<data.created_date
    bad |= data.actual_date<data.created_date
    bad |= data.actual_date>pd.Timestamp(date.today())
    delivered=data.status=='Delivered'
    bad |= delivered & data.actual_date.isna()
    bad |= ~delivered & data.actual_date.notna()
    bad |= ~delivered & (data.delivered_quantity>=data.quantity)
    bad |= ~delivered & (data.delivered_quantity>0) & (data.status!='Dispatched')
    bad |= ~data.status.isin(['Submitted','Procurement','Processing','Dispatched','Delivered'])
    bad |= ~data.priority.isin(['Low','Normal','High','Critical'])
    rejected=data[bad|duplicate].copy(); rejected['reason']=['duplicate id' if duplicate.loc[i] else 'invalid or missing field' for i in rejected.index]
    return data[~bad&~duplicate],rejected

def workbook(path,sheets):
    """Write typed OOXML cells, frozen headers and operational conditional formatting."""
    import numbers
    from decimal import Decimal
    from datetime import datetime
    def column(index):
        result=''
        while index:
            index,remainder=divmod(index-1,26);result=chr(65+remainder)+result
        return result
    styles='''<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFF0F0F0"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles><dxfs count="2"><dxf><fill><patternFill patternType="solid"><fgColor rgb="FFFFDDD2"/><bgColor indexed="64"/></patternFill></fill></dxf><dxf><fill><patternFill patternType="solid"><fgColor rgb="FFFFF4CD"/><bgColor indexed="64"/></patternFill></fill></dxf></dxfs></styleSheet>'''
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        names=list(sheets)
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'+''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1,len(names)+1))+'</Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'+''.join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i,n in enumerate(names,1))+'</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,len(names)+1))+'<Relationship Id="styles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr('xl/styles.xml',styles)
        for i,(name,df) in enumerate(sheets.items(),1):
            rows=[list(df.columns)]+list(df.itertuples(index=False,name=None))
            last=f'{column(len(df.columns))}{len(rows)}'
            xml='<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><dimension ref="A1:'+last+'"/><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols><col min="1" max="'+str(len(df.columns))+'" width="22" customWidth="1"/></cols><sheetData>'
            for ri,row in enumerate(rows,1):
                xml+=f'<row r="{ri}">'
                for ci,value in enumerate(row,1):
                    attrs=f'r="{column(ci)}{ri}" s="{1 if ri==1 else 0}"'
                    if pd.isna(value):xml+=f'<c {attrs}/>'
                    elif isinstance(value,(numbers.Number,Decimal)) and not isinstance(value,bool):xml+=f'<c {attrs}><v>{value}</v></c>'
                    else:
                        if isinstance(value,(date,datetime,pd.Timestamp)):value=value.isoformat()[:10]
                        xml+=f'<c {attrs} t="inlineStr"><is><t xml:space="preserve">{escape(str(value))}</t></is></c>'
                xml+='</row>'
            xml+='</sheetData><autoFilter ref="A1:'+last+'"/>'
            if name=='Orders' and len(df):
                priority=column(list(df.columns).index('priority')+1);status=column(list(df.columns).index('status')+1);due=column(list(df.columns).index('expected_date')+1)
                overdue=f'AND(${status}2&lt;&gt;"Delivered",${due}2&lt;&gt;"",${due}2&lt;TEXT(TODAY(),"yyyy-mm-dd"))'
                xml+=f'<conditionalFormatting sqref="A2:{last}"><cfRule type="expression" dxfId="0" priority="1" stopIfTrue="1"><formula>{overdue}</formula></cfRule><cfRule type="expression" dxfId="1" priority="2"><formula>${priority}2="Critical"</formula></cfRule></conditionalFormatting>'
            xml+='</worksheet>'
            z.writestr(f'xl/worksheets/sheet{i}.xml',xml)

def run(out='reports',input_path=None):
    seed(); output=Path(out); output.mkdir(exist_ok=True,parents=True)
    with Session() as db: f=frames(db)
    source=pd.read_csv(input_path) if input_path else f['orders']
    clean,rejected=validate_orders(source)
    fk_bad=~clean.customer_id.isin(f['customers'].id)|~clean.part_id.isin(f['parts'].id)
    foreign=clean[fk_bad].assign(reason='unknown customer or part')
    rejected=pd.concat([rejected,foreign]); clean=clean[~fk_bad]
    rejected.to_csv(output/'rejected_orders.csv',index=False)
    f['orders']=clean
    for name,df in f.items(): df.to_csv(output/f'{name}.csv',index=False)
    result=calculate(f)
    (output/'kpis.json').write_text(json.dumps(result,indent=2))
    k=pd.DataFrame([{'metric':key,'value':value} for key,value in result['kpis'].items()])
    k.to_csv(output/'kpis.csv',index=False)
    pd.DataFrame(result['suppliers']).to_csv(output/'supplier_summary.csv',index=False)
    pd.DataFrame(result['trends']).to_csv(output/'monthly_trends.csv',index=False)
    workbook(output/'weekly_report.xlsx',{'KPIs':k,'Orders':clean,'Parts':f['parts'],'Suppliers':pd.DataFrame(result['suppliers']),'Purchase orders':f['purchase_orders'],'Shipments':f['shipments'],'Movements':f['inventory_movements']})
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(8.27,11.69)); ax.axis('off')
    ax.text(0,1,'Supply chain weekly performance',fontsize=20,weight='bold',transform=ax.transAxes)
    ax.text(0,.96,f"As of {result['as_of']} · Synthetic industrial data",fontsize=10,transform=ax.transAxes)
    tab=ax.table(cellText=k.values,colLabels=k.columns,loc='center',cellLoc='left');tab.auto_set_font_size(False);tab.set_fontsize(11);tab.scale(1,2)
    fig.savefig(output/'weekly_report.pdf',bbox_inches='tight');plt.close(fig)
    quality={'source_rows':len(source),'accepted':len(clean),'rejected':len(rejected)}
    (output/'quality.json').write_text(json.dumps(quality,indent=2))
    print(json.dumps(quality)); return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',default='reports');p.add_argument('--input',help='Clean a replacement orders CSV for reporting; does not overwrite live operational records');args=p.parse_args();run(args.out,args.input)
