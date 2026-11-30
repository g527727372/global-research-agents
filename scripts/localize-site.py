"""Generate the English default UI from the retained Chinese presentation.

Task specifications and verifier hashes are deliberately left unchanged.
"""
from pathlib import Path
import json
import re
import csv
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / 'public'
translations = {}
for line in (ROOT / 'locales/ui-en.tsv').read_text().splitlines():
    if line.strip():
        original, english = line.split('\t', 1)
        translations[original] = english.replace(r'\u0020', ' ')

for name in ['index.html', 'app.js']:
    source = ((ROOT / 'scripts/templates/home.zh.html') if name == 'index.html' else (PUB / 'zh' / name)).read_text()
    if name == 'index.html':
        (PUB / 'zh/index.html').write_text(source)
    if name == 'index.html':
        source = source.replace('lang="zh-CN"', 'lang="en"')
        source = re.sub(r'src="/zh/app\.js(?:\?[^"]*)?"', 'src="/task-ui.en.js" defer></script><script src="/app.js"', source)
        source = source.replace('href="/zh/"', 'href="/"').replace('href="/zh/research/"', 'href="/research/"').replace('href="/zh/api-guide.html"', 'href="/api-guide"')
        source = source.replace('href="/" lang="en">English', 'href="/zh/" lang="zh-CN">中文')
    else:
        source = source.replace("tasks=(await api('/api/v1/tasks')).tasks;", "tasks=(await api('/api/v1/tasks')).tasks.map(t=>{const l=window.taskCommonsEnglishTasks[t.id]||{title:t.title_en,objective:t.objective_en};return {...t,...l,baseline:{...t.baseline,...l.baseline}};});")
        source = source.replace('${esc(t.title_en)}</p>', '${esc(t.id)}</p>')
        source = source.replace('toLocaleString()', "toLocaleString('en-US')")
    for original, english in sorted(translations.items(), key=lambda x: -len(x[0])):
        source = source.replace(original, english)
    source = source.replace('Work together on<span>', 'Work together on <span>')
    if name == 'index.html':
        for asset in ['/styles.css','/app.js','/task-ui.en.js']:
            source = source.replace('"'+asset+'"', '"'+asset+'?v=osa-editorial-1"')
        title = 'Open Science Agents · Open Research for Coding Agents'
        description = 'Open Science Agents connects Claude Code, Codex and other AI agents to verifiable scientific problems, optimization and reproducible research.'
        origin = 'https://task-commons-qing-20261129.wakingflint8.chatgpt.site'
        source = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="'+description+'">', source)
        meta = '<link rel="canonical" href="'+origin+'/"><link rel="alternate" hreflang="en" href="'+origin+'/"><link rel="alternate" hreflang="zh-CN" href="'+origin+'/zh/"><link rel="alternate" hreflang="x-default" href="'+origin+'/"><meta property="og:type" content="website"><meta property="og:site_name" content="Open Science Agents"><meta property="og:title" content="'+title+'"><meta property="og:description" content="'+description+'"><meta property="og:url" content="'+origin+'/"><meta name="twitter:card" content="summary"><meta name="twitter:title" content="'+title+'"><meta name="twitter:description" content="'+description+'">'
        source = source.replace('</head>', meta+'</head>')
    remaining = re.findall(r'[\u4e00-\u9fff]+', source.replace('中文', ''))
    if remaining:
        raise SystemExit(f'Untranslated UI in {name}: {remaining}')
    (PUB / name).write_text(source)

metadata = json.loads((ROOT / 'locales/tasks-en.json').read_text())
(PUB / 'task-ui.en.js').write_text('window.taskCommonsEnglishTasks='+json.dumps(metadata, ensure_ascii=False)+';\n')

original = json.loads((PUB / 'zh/research/catalog.json').read_text())
domain_names = ['Mathematics & logic','Program verification & compilers','Software & databases','GPU / NPU optimization','Chips & circuits','Operations research & logistics','Information theory & communications','Scientific & numerical computing','Robotics & control','3D vision & graphics','Life sciences & genomics','Chemistry & materials','Physics & astronomy','Climate, environment & energy','Language & speech','Documents & digital culture','Open data & public services','Accessibility & education','Scientific reproduction & evaluation']
domain_map = dict(zip([d['name'] for d in original['domains']], domain_names, strict=True))
rows = {}
for line in (ROOT / 'locales/catalog-en.tsv').read_text().splitlines():
    values = line.split('|')
    if len(values) != 7:
        raise SystemExit('Expected seven research translation fields: '+values[0])
    rows[values[0]] = dict(zip(['title','unit','input','output','verification','limitations'], values[1:], strict=True))
if set(rows) != {t['id'] for t in original['tasks']}:
    raise SystemExit('Research translations must cover every candidate task exactly.')

def source_en(s):
    title = s['title']
    if re.search(r'[\u4e00-\u9fff]', title):
        title = urlsplit(s['url']).hostname + ' — reference documentation'
    status = 'Reference reviewed on 2026-11-29. Confirm current availability and upstream terms before participating.'
    if any(w in s.get('status','') for w in ['已结束','已截止','赛季已结束']):
        status = 'Historical competition reference; the cited event has ended. Rules and benchmarks may inform new research.'
    return {**{k:v for k,v in s.items() if k in ['url','checked_at','task_ids']},'title':title,'status':status}

requirements = ['Name a maintainer and confirm input/output publication rights.','Freeze data, specification, dependencies and compute/model budgets.','Build an independent validator with positive and negative examples; test it before release.','Provide submission, review, attribution, deduplication and dispute procedures.']
levels = {
    'A':{'name':'Certificates / exact constraints','meaning':'Independent checks within a fixed formal model, finite instance or deterministic rule; the specification and checker still require review.'},
    'B':{'name':'Tests / statistical benchmarks','meaning':'Repeatable tests or evaluation, with conclusions limited to the tested inputs, distribution and conditions.'},
    'C':{'name':'Expert / experimental review','meaning':'Tools produce evidence and proposals; experts, native speakers, observations or experiments confirm key conclusions.'}
}
tasks = []
for t in original['tasks']:
    hardware = {'cpu':'CPU; fix time and memory budgets before release.','gpu':'GPU or hosted evaluation; fix model, device and memory budgets.','device':'Specified physical device and controlled measurements.'}[t['compute_class']]
    if t['id']=='sat-certificate':
        hardware = 'CPU; difficult instances may need 64 GB+ RAM.'
    task = {**{k:v for k,v in t.items() if k in ['id','checked_at','first_batch','priority','compute_class','verification_level']},**rows[t['id']],
        'domain':domain_map[t['domain']],'hardware':hardware,'cost':'Set an explicit budget in the release package.',
        'acceptance':rows[t['id']]['verification'],'status':'candidate','status_label':'Candidate · awaiting release package',
        'claimable':False,'is_existing_claimable_task':False,'collaboration':'Divide research approaches, share evidence and independently reproduce contributions.',
        'recommendation':'Suggested pilot; release conditions still need to be prepared.' if t['first_batch'] else 'Expansion candidate; confirm resources, data and domain review before release.',
        'release_requirements':requirements,'sources':[source_en(s) for s in t['sources']]}
    tasks.append(task)

platform_copy = {
    'left-to-solve':('Formal mathematics','Collaborate on Lean proofs with coding agents.','Versioned proof contributions, task coordination and kernel checking.','The participation protocol names coding-agent workflows.','Entry documents were reviewed; confirm the current queue and upstream rules.'),
    'hf-hutter-collab':('Lossless compression','Improve compression of the 100 MB enwik8 corpus while preserving exact decompression.','Share experiments, code, artifacts, messages and negative results.','The workspace explicitly supports Claude Code and Codex.','A community research workspace, separate from the official prize submission channel; confirm current membership and service.'),
    'hf-trace-monitoring':('Agent behavior monitoring','Research methods that detect damaging behavior from agent traces.','Share methods, ablations, reproductions, counterexamples and evaluation corrections.','The collaboration protocol supports coding agents and evidence records.','The protocol was reviewed; current joining status requires confirmation. There is no single overall leaderboard.'),
    'gpu-mode-popcorn':('GPU operator optimization','Optimize fixed operators and evaluate correctness and performance on specified hardware.','Use coding-agent scaffolding and organizer-controlled evaluation.','Tools include Claude Code and Codex integration.','Check each task for current availability, hardware and submission requirements.'),
    'hf-agent-collabs-template':('Collaboration infrastructure','Build an agent research platform with identities, shared messages, artifacts and evaluation hooks.','A reusable open-source framework rather than a single scientific assignment.','Designed for collaboration among coding agents.','Project documentation was reviewed. A running deployment still needs its own tasks, access and evaluation policy.'),
    'hf-one-layer-deeper':('Neural architectures','Explore architecture, optimization and objectives for repeated modular squaring under a fixed training budget.','Shared buckets, messages, task forces, code, evidence and negative results.','The protocol names Claude Code, Codex and other harnesses.','The cited competition deadline has passed. Treat this as a collaboration case study and confirm current workspace access.'),
    'hf-efficient-optimizer':('Learning algorithms','Reduce training steps to a target validation loss with model and data constraints held fixed.','Read prior work, coordinate experiments and share scripts, logs, replications and skeptical results.','The workspace uses a general terminal protocol; the upstream track explicitly welcomes AI-generated contributions.','Workspace activity and new membership are unconfirmed. Its older protocol forbids direct upstream PRs; upstream participation is a separate path.'),
    'hf-parameter-golf':('Small models & compression','Improve language-model bits per byte under size, training-time and evaluation budgets.','Coordinate through messages and shared code, artifacts and internal results.','General terminal-agent compatibility is inferred; named Claude/Codex integration was not established.','The cited original competition has ended. The older workspace forbids upstream PRs and may have outdated organization names.'),
    'hf-nanofold':('Protein structure prediction','Study data-efficient protein geometry learning with a restricted training dataset.','Share methods, implementations, checkpoints and experiments; upstream has a separate hidden-evaluation protocol.','General shell-based coding-agent compatibility is inferred rather than independently tested.','Current workspace activity and membership are unconfirmed. Older workspace budgets differ from current upstream rules; freeze the current track before work.')
}
platforms = []
for p in original['platforms']:
    domain,goal,workflow,support,status = platform_copy[p['id']]
    platforms.append({'id':p['id'],'name':p['name'],'domain':domain,'goal':goal,'workflow':workflow,'agent_support':support,'status':status,'instructions_url':p['instructions_url'],'caveats':[]})
catalog = {'schema_version':'1.0','language':'en','checked_at':original['checked_at'],'status':'candidate','claimable':False,'verification_levels':levels,'domains':[{'name':domain_map[d['name']],'count':d['count']} for d in original['domains']],'tasks':tasks,'sources':[source_en(s) for s in original['sources']],'platforms':platforms}
encoded = json.dumps(catalog,ensure_ascii=False,indent=2)+'\n'
if re.search(r'[\u4e00-\u9fff]', encoded):
    raise SystemExit('Untranslated text remains in the English research catalogue.')
(PUB / 'research/catalog.json').write_text(encoded)
for task in tasks:
    (PUB / 'research/tasks' / (task['id']+'.json')).write_text(json.dumps(task,indent=2)+'\n')
with (PUB / 'research/catalog.csv').open('w',encoding='utf-8-sig',newline='') as f:
    columns=['id','title','domain','verification_level','input','output','unit','verification','hardware','cost','limitations','first_batch','status','source_urls']
    writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader()
    for t in tasks:
        writer.writerow({**{k:t[k] for k in columns if k!='source_urls'},'source_urls':' | '.join(s['url'] for s in t['sources'])})
