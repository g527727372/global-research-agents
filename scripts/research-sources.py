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
a = sub.add_parser('audit'); a.add_argument('--output', type=Path); a.add_argument('--repo'); a.add_argument('--number',type=int)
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
    if args.repo:previous=[x for x in previous if x['repo'].lower()==args.repo.lower()]
    if args.number:previous=[x for x in previous if x['number']==args.number]
    def audit(old):
        try:
            issue=api(f"repos/{old['repo']}/issues/{old['number']}")
            current=metadata(old['repo'],issue)
            comments=api(f"repos/{old['repo']}/issues/{old['number']}/comments?per_page=100")
            candidates=set()
            for item in [issue,*comments]:
                value=item.get('body') or ''
                candidates.update((repo,int(number)) for repo,number in re.findall(r'https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)',value))
                candidates.update((old['repo'],int(number)) for number in re.findall(r'\b(?:pull\s+request|pr)\s*#(\d+)',value,re.I))
            linked=[]
            for repo,number in sorted(candidates)[:20]:
                pr=api(f'repos/{repo}/pulls/{number}')
                linked.append({'repo':repo,'number':number,'merged':pr.get('merged',False),'merged_at':pr.get('merged_at'),'html_url':pr['html_url']})
            return {**current,'linked_pull_requests':linked,'comment_scan_truncated':issue.get('comments',0)>100,'needs_status_review':current['state']!='open' or any(pr['merged'] for pr in linked) or issue.get('comments',0)>100,'changes':{k:{'before':old.get(k),'after':current[k]} for k in ['state','updated_at','assignees','body_sha256'] if old.get(k)!=current[k]}}
        except Exception as exc:
            return {'repo':old['repo'],'number':old['number'],'error':str(exc)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: results=list(pool.map(audit,previous))
else:
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',args.repo) or not 1<=args.limit<=100:p.error('Use OWNER/REPO and a limit from 1 to 100.')
    results=[metadata(args.repo,x) for x in api(f'repos/{args.repo}/issues?state=open&per_page=100&sort=updated') if 'pull_request' not in x][:args.limit]
report={'checked_at':checked,'command':args.command,'items':results,'notice':'An open issue is not an unresolved-defect finding. Read linked fixes and reproduce current behavior before publishing. Merged PRs require semantic review, not automatic closure; no task was automatically changed.'}
raw=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
if args.output:
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(raw)
    print(json.dumps({'items':len(results),'changed':sum(bool(x.get('changes')) for x in results),'errors':sum('error' in x for x in results),'output':str(args.output)}))
else:print(raw)
