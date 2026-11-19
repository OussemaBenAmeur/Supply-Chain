"""Package reviewable source and deliverables, excluding secrets and local databases."""
import hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'dist';OUTPUT.mkdir(exist_ok=True)
folders=['app','pipeline','bi','excel','scripts','tests','docs','data','config','.github']
files=['README.md','AGENT.md','requirements.txt','requirements-integrations.txt','Dockerfile','compose.yaml','.dockerignore','.gitignore','.env.example']
reports=['weekly_report.xlsx','weekly_report.pdf','kpis.json','quality.json','analytics.json']
paths=[ROOT/n for n in files]+[p for folder in folders for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]+[ROOT/'reports'/n for n in reports]
paths=sorted(set(p for p in paths if p.is_file()))
manifest={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
with zipfile.ZipFile(OUTPUT/'supply-chain-release.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in paths:z.write(p,str(p.relative_to(ROOT)))
    z.writestr('RELEASE_MANIFEST.json',json.dumps(manifest,indent=2))
(OUTPUT/'RELEASE_MANIFEST.json').write_text(json.dumps(manifest,indent=2))
print(f'Packaged {len(paths)} files: {OUTPUT / "supply-chain-release.zip"}')
