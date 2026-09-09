import json,os
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from fastapi import APIRouter,Depends,HTTPException
from fastapi.responses import FileResponse

def create_router(user,manager):
    router=APIRouter(prefix='/api')
    @router.get('/dashboard-links')
    def links(u=Depends(user)):
        try:
            defaults=(Path(__file__).resolve().parents[1]/'config/dashboard_links.json').read_text()
            entries=json.loads(os.getenv('DASHBOARD_LINKS',defaults))
        except json.JSONDecodeError:raise HTTPException(503,'Dashboard link configuration is invalid')
        if not isinstance(entries,list):raise HTTPException(503,'Dashboard link configuration is invalid')
        valid=[]
        for entry in entries:
            if not isinstance(entry,dict):continue
            url=entry.get('url','');roles=entry.get('roles',[])
            if not isinstance(url,str) or not isinstance(roles,list):continue
            parsed=urlsplit(url)
            if parsed.scheme=='https' and parsed.hostname and not parsed.username and u['role'] in roles:
                valid.append({'name':str(entry.get('name','Dashboard')),'url':url})
        return valid
    files={'pdf':('weekly_report.pdf','application/pdf'),'xlsx':('weekly_report.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
    @router.get('/reports')
    def list_reports(u=Depends(manager)):
        result=[]
        for kind,(name,mime) in files.items():
            path=Path('reports')/name
            if path.is_file():result.append({'kind':kind,'name':name,'generated_at':datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),'url':f'/api/reports/{kind}'})
        return result
    @router.get('/reports/{kind}')
    def report(kind:str,u=Depends(manager)):
        if kind not in files:raise HTTPException(404,'Unknown report format')
        name,mime=files[kind];path=Path('reports')/name
        if not path.is_file():raise HTTPException(404,'Generate the report with python -m pipeline.run first')
        return FileResponse(path,media_type=mime,filename=name)
    return router
