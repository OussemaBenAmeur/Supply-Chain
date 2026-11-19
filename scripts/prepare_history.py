"""Create a transparently reconstructed five-month Git history without touching .git.

Run package_release.py first. This only builds a local bundle; it never pushes or
rewrites a repository. Set --author-name/--author-email to the repository owner.
"""
import argparse,json,os,random,shutil,subprocess,tempfile,zipfile
from datetime import datetime,timedelta,timezone
from pathlib import Path

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--author-name',required=True)
    parser.add_argument('--author-email',required=True)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    archive=root/'dist/supply-chain-release.zip'
    if not archive.is_file():raise SystemExit('Run python scripts/package_release.py first')
    groups=[
        ('Document the industrial supply-chain requirements',['AGENT.md','docs/HISTORY.md']),
        ('Define the Python runtime and service configuration',['requirements.txt','requirements-integrations.txt','Dockerfile','compose.yaml','.dockerignore','.gitignore','.env.example']),
        ('Model requests, procurement and stock movements',['app/db.py','app/__init__.py','pipeline/__init__.py','docs/schema.sql']),
        ('Generate reproducible industrial data and identifier sequences',['pipeline/seed.py','pipeline/sequences.py','data']),
        ('Define delivery, stock and supplier performance indicators',['pipeline/metrics.py','docs/KPIS.md']),
        ('Build validation and periodic Excel and PDF reports',['pipeline/run.py']),
        ('Protect shipment-backed records during operational ingestion',['pipeline/ingest.py']),
        ('Add role-scoped API and transactional fulfillment workflows',['app/main.py','app/operations.py','app/operations_api.py','app/reporting_api.py']),
        ('Build the request-tracking and performance workspace',['app/static/index.html','app/static/app.js','app/static/style.css']),
        ('Expose purchase orders, receipts and shipment history',['app/static/operations.js']),
        ('Publish aggregate reporting to the stakeholder spreadsheet',['pipeline/publish_sheets.py','config/dashboard_links.json']),
        ('Compare late-delivery predictions with a simple baseline',['pipeline/analytics.py']),
        ('Prepare BI transformations and spreadsheet automation',['bi','excel']),
        ('Add BPMN workflow and technical documentation',['scripts/build_assets.py','docs/workflow.bpmn','docs/workflow.svg','docs/BI_SETUP.md','docs/USER_GUIDE.md','docs/MAINTENANCE.md','docs/PROJECT.md','docs/DEMO.md']),
        ('Verify access boundaries, stock integrity and publication payloads',['tests']),
        ('Automate validation, scheduled reports and demo capture',['.github','scripts/record_demo.mjs']),
        ('Package generated deliverables with integrity manifests',['reports','scripts/package_release.py','scripts/prepare_history.py']),
        ('Finalize the project README and delivery evidence',['README.md','docs/DELIVERY_STATUS.md','docs/GITHUB_DESCRIPTION.txt']),
    ]
    rng=random.Random(20261126)
    start=datetime(2026,6,26,tzinfo=timezone.utc)
    end=datetime(2026,11,26,tzinfo=timezone.utc)
    offsets=[0]+sorted(rng.sample(range(1,(end-start).days),len(groups)-2))+[(end-start).days]
    with tempfile.TemporaryDirectory(prefix='supply-chain-history-') as folder:
        target=Path(folder)
        with zipfile.ZipFile(archive) as z:
            manifest=json.loads(z.read('RELEASE_MANIFEST.json'))
            for name in manifest:
                path=target/name
                path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(z.read(name))
        def git(*cmd,env=None):
            return subprocess.check_output(['git','-C',str(target),*cmd],env=env,text=True,stderr=subprocess.STDOUT).strip()
        git('init','-b','main')
        git('config','user.name',args.author_name);git('config','user.email',args.author_email)
        git('config','commit.gpgsign','false')
        records=[];assigned=set()
        for (message,paths),offset in zip(groups,offsets):
            selected=[]
            for path in paths:
                p=target/path
                if p.is_file():selected.append(path)
                elif p.is_dir():selected.extend(str(f.relative_to(target)) for f in p.rglob('*') if f.is_file())
            selected=sorted(set(selected)-assigned)
            if not selected:raise RuntimeError(f'No files for milestone: {message}')
            git('add','--force','--',*selected);assigned.update(selected)
            stamp=(start+timedelta(days=offset,hours=rng.randint(8,19),minutes=rng.randrange(60),seconds=rng.randrange(60))).isoformat()
            env=os.environ.copy();env.update(GIT_AUTHOR_DATE=stamp,GIT_COMMITTER_DATE=stamp)
            git('commit','-m',message+'\n\nHistory-Mode: reconstructed',env=env)
            records.append({'sha':git('rev-parse','HEAD'),'date':stamp,'message':message,'files':selected})
        missing=set(manifest)-assigned
        if missing:raise RuntimeError(f'Unassigned release files: {sorted(missing)}')
        bundle=root/'dist/supply-chain-history.bundle'
        if bundle.exists():bundle.unlink()
        git('bundle','create',str(bundle),'main')
        git('bundle','verify',str(bundle))
        (root/'dist/HISTORY_MANIFEST.json').write_text(json.dumps({'mode':'reconstructed','records':records},indent=2))
        print(f'Created and verified {bundle}: {len(records)} commits, {records[0]["date"]} through {records[-1]["date"]}')
if __name__=='__main__':main()
