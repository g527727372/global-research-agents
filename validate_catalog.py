"""Validate publication truthfulness and artifact consistency of the research preview."""
import json
from pathlib import Path
from urllib.parse import urlparse

root = Path(__file__).resolve().parent / 'dist'
c = json.loads((root / 'catalog.json').read_text())
ids = [t['id'] for t in c['tasks']]
assert len(ids) == len(set(ids))
assert sum(d['count'] for d in c['domains']) == len(ids)
assert all(t['status'] == 'candidate' and t['claimable'] is False for t in c['tasks'])
assert set(c['first_batch']) <= set(ids)
assert len({s['url'] for s in c['sources']}) == len(c['sources'])
for t in c['tasks']:
    assert t['verification_level'] in 'ABC'
    for k in ['input', 'output', 'unit', 'verification', 'hardware', 'cost', 'limitations']:
        assert isinstance(t[k], str) and t[k].strip(), (t['id'], k)
    assert t['sources']
    for s in t['sources']:
        assert urlparse(s['url']).scheme == 'https'
        assert urlparse(s['url']).hostname
    spec = json.loads((root / 'tasks' / (t['id'] + '.json')).read_text())
    assert spec['id'] == t['id'] and spec['claimable'] is False
    assert spec['validator_command'] is None and spec['submission_endpoint'] is None
    assert spec['license'] is None  # not silently treating upstream data as relicensed
for p in c['platforms']:
    for k in ['name', 'domain', 'instructions_url', 'goal', 'workflow', 'agent_support', 'status']:
        assert p.get(k), (p['id'], k)
    assert urlparse(p['instructions_url']).scheme == 'https'
for f in ['index.html', 'app.js', 'styles.css', 'research.html', 'catalog.csv', 'join.txt', 'llms.txt', 'task-template.json']:
    assert (root / f).stat().st_size > 50
print(json.dumps({'passed':True, 'tasks':len(ids), 'domains':len(c['domains']), 'task_source_urls':len(c['sources']), 'external_examples':len(c['platforms']), 'candidate_records_validated':len(ids)}, ensure_ascii=False))
