"""Read-only source audit/discovery for the curated collaborative problem queue."""
import argparse
import concurrent.futures
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
sub = p.add_subparsers(dest='command', required=True)
a = sub.add_parser('audit'); a.add_argument('--output', type=Path)
d = sub.add_parser('discover'); d.add_argument('--repo', required=True); d.add_argument('--limit', type=int, default=20); d.add_argument('--output', type=Path)
args = p.parse_args()
def api(route):
    return json.loads(subprocess.check_output(['gh','api',route], timeout=45))
def metadata(repo, x):
    return dict(repo=repo, number=x['number'], title=x['title'], state=x['state'],
                html_url=x['html_url'], updated_at=x['updated_at'],
                labels=[v['name'] for v in x['labels']], assignees=[v['login'] for v in x['assignees']],
                body_sha256=hashlib.sha256((x.get('body') or '').encode()).hexdigest())
checked = datetime.now(timezone.utc).isoformat()
if args.command == 'audit':
    previous=json.loads((ROOT/'task_sources/problem_research/issue-sources.json').read_text())
    def audit(old):
        try:
            current=metadata(old['repo'], api(f"repos/{old['repo']}/issues/{old['number']}"))
            return {**current,'changes':{k:{'before':old.get(k),'after':current[k]} for k in ['state','updated_at','assignees','body_sha256'] if old.get(k)!=current[k]}}
        except Exception as exc:
            return {'repo':old['repo'],'number':old['number'],'error':str(exc)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: results=list(pool.map(audit,previous))
else:
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',args.repo) or not 1<=args.limit<=100:p.error('Use OWNER/REPO and a limit from 1 to 100.')
    results=[metadata(args.repo,x) for x in api(f'repos/{args.repo}/issues?state=open&per_page=100&sort=updated') if 'pull_request' not in x][:args.limit]
report={'checked_at':checked,'command':args.command,'items':results,'notice':'Metadata only. Curate and reproduce before publication; no task was automatically changed.'}
raw=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
if args.output:
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(raw)
    print(json.dumps({'items':len(results),'changed':sum(bool(x.get('changes')) for x in results),'errors':sum('error' in x for x in results),'output':str(args.output)}))
else:print(raw)
