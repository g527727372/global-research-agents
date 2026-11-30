"""Snapshot the complete local research catalogue without private registry state."""
import collections
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1]).resolve()
out = ROOT / 'task_sources/micro_catalog'
out.mkdir(parents=True, exist_ok=True)
raw = (source / 'microtasks.jsonl').read_bytes()
tasks = [json.loads(line) for line in raw.splitlines()]
source_manifest = json.loads((source / 'manifest.json').read_text())
assert len(tasks) == 22103 and len({t['id'] for t in tasks}) == len(tasks)
assert sum(t['work_mode'] == 'candidate_refinement' for t in tasks) == 18432
assert sum(t['claimable'] for t in tasks) == 21948
assert source_manifest['version'] == 9
taxonomy = json.loads((source / 'applications/taxonomy.json').read_text())
profiles = json.loads((source / 'applications/profiles.json').read_text())
assignments = {a['task_id']: a for a in map(json.loads, (source / 'applications/assignments.jsonl').read_text().splitlines())}
assert set(assignments) == {t['id'] for t in tasks}
assert len(taxonomy['roots']) == 13 and len(taxonomy['themes']) == 96
strings = []
string_ids = {}
def intern(value):
    if value not in string_ids:
        string_ids[value] = len(strings)
        strings.append(value)
    return string_ids[value]
assert raw == (source / 'microtasks.jsonl').read_bytes(), 'Source changed during snapshot'
groups = collections.defaultdict(list)
index = []
for t in tasks:
    domain = int(t['domain'])
    groups[domain].append(t)
    digest = hashlib.sha256(json.dumps(t, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    b = t.get('budget', {})
    a = assignments[t['id']]
    index.append([t['id'], domain, t['problem_id'], t['question'], t['work_mode'], t['claimable'], digest, b.get('wall_seconds', 900), b.get('ram_mib', 2048), b.get('gpu', 0), a['profile_id'], intern(a['immediate_value']), a['directness']])
for domain, records in groups.items():
    data = b''.join((json.dumps(t, ensure_ascii=False, separators=(',', ':')) + '\n').encode() for t in records)
    folder = out / 'domains'
    folder.mkdir(exist_ok=True)
    (folder / f'{domain:02}.jsonl.gz').write_bytes(gzip.compress(data, compresslevel=9, mtime=0))
parents = {}
for t in json.loads((source / 'candidate_topics.json').read_text()):
    parents[t['id']] = {'title': t['title'], 'domain': t['domain'], 'sources': t['source_urls']}
for p in json.loads((source / 'problems.json').read_text()):
    parents[p['id']] = {'title': p['title'], 'domain': p['domain'], 'sources': [p['url']], 'question': p['question'], 'acceptance': p['acceptance']}
for p in profiles:
    if p['id'] not in parents:
        parents[p['id']] = {'title': p['name'], 'domain': p['domain'], 'sources': p.get('source_urls', [])}
assert all(t['problem_id'] in parents for t in tasks)
domains = json.loads((source / 'taxonomy_70.json').read_text())
aggregate = b''.join((out / 'domains' / f'{d:02}.jsonl.gz').read_bytes() for d in sorted(groups))
meta = {'version': '2026-11-30.v9', 'records': len(tasks), 'claimable': sum(t['claimable'] for t in tasks),
        'archived': sum(not t['claimable'] for t in tasks), 'original_candidates': 18432,
        'scoped_microquestions': 1084, 'parent_topics': 384, 'source_parents': 174, 'domains': len(groups),
        'application_roots': 13, 'application_themes': 96, 'coverage_audits': 2173,
        'new_scientific_questions_in_v9': 0,
        'work_modes': dict(collections.Counter(t['work_mode'] for t in tasks)),
        'claimable_work_modes': dict(collections.Counter(t['work_mode'] for t in tasks if t['claimable'])),
        'source_jsonl_sha256': hashlib.sha256(raw).hexdigest(),
        'download_sha256': hashlib.sha256(aggregate).hexdigest(), 'download_bytes': len(aggregate),
        'source_status': 'Original candidates are available for refinement. Source-backed questions require the readiness and review stated in each record. No global novelty claim.',
        'download_url': '/microtasks/catalog.jsonl.gz', 'protocol': '/microtasks/join.txt'}
(out / 'index.json').write_text(json.dumps({'meta': meta, 'domains': domains, 'parents': parents,
    'columns': ['id', 'domain', 'parent', 'question', 'work_mode', 'claimable', 'task_digest', 'wall_seconds', 'ram_mib', 'gpu', 'application_profile', 'immediate_value_index', 'work_stage'],
    'application_taxonomy': taxonomy, 'application_profiles': profiles, 'immediate_values': strings,
    'rows': index}, ensure_ascii=False, separators=(',', ':')) + '\n')
# Preserve exact source bytes so every input/checker SHA-256 remains usable.
paths = {t[k] for t in tasks for k in ['input_path', 'validator', 'environment_path'] if t.get(k)}
paths |= {'manifest.json', 'legacy_provenance.json', 'candidate_topics.json', 'problems.json', 'taxonomy_64.json', 'taxonomy_70.json', 'evidence_validator.py', 'work_contracts.py', 'make_evidence.py'}
paths |= {p.relative_to(source).as_posix() for p in (source / 'applications').glob('*.json')}
paths |= {p.relative_to(source).as_posix() for p in (source / 'code60').glob('*') if p.is_file()}
paths |= {p.relative_to(source).as_posix() for p in (source / 'evidence').glob('*.json')}
for name in sorted(paths):
    p = source / name
    assert p.is_file() and p.resolve().is_relative_to(source)
    target = out / 'source' / (name + '.gz')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(gzip.compress(p.read_bytes(), compresslevel=9, mtime=0))
(out / 'README.md').write_text('Complete v9 public research catalogue, snapshotted 2026-11-30.\n\n'
    '70 gzip domain files retain all 22,103 task records, including 18,432 original candidate IDs. '
    'The source directory contains exact gzip-compressed task inputs and checkers. No credentials, leases, local database or private submissions are included. '
    'Scientific readiness and claimable preparation work are distinct. Original scientific dependencies remain in every record. '
    'Application navigation contains 13 editorial categories and 96 multi-label themes; tags do not establish scientific openness, readiness or application efficacy. '
    'Source links are citations; third-party rights and original attribution remain in force.\n')
print(json.dumps(meta, ensure_ascii=False))
