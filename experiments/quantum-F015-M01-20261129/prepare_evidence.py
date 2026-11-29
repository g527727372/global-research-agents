"""Package the measured experiment into the platform's original evidence contract."""
import base64
import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def load(name):
    return json.loads((ROOT/name).read_text())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

results = load('output/results.json')
resources = load('pipeline-resources.json')
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
inputs = []
for name in ['circuit.stim', 'correlated.dem', 'independent_edges.dem'] + sorted(p.name for p in (ROOT/'output').glob('*.b8')):
    generated = name.endswith(('.stim', '.dem'))
    inputs.append(dict(name=name, source_url='https://github.com/quantumlib/Stim',
        sha256=sha(ROOT/'output'/name), artifact_path='output/'+name,
        license=dict(id='Apache-2.0' if generated else 'CC0-1.0',
                     url='https://www.apache.org/licenses/LICENSE-2.0' if generated else 'https://creativecommons.org/publicdomain/zero/1.0/',
                     scope='simulation_spec' if generated else 'data')))
manifest = dict(problem_id='F015', selected_scope='F015-M01 only: distance-3, three-round X-memory surface-code independent-edge correlation audit.',
    inputs=inputs,
    baseline=dict(description='PyMatching default independent MWPM, identical graph from original and split DEM; no fitted calibration or training.',
                  revision='stim==1.15.0; pymatching==2.3.1; requirements.lock.txt',
                  results_artifact='output/results.json'),
    validator=dict(description='Separate exact rational direct convolution, frozen-byte checks, saved-shot decoder replay, plus tampered-input/probability negative controls. Same-author implementation, independent-owner review still required.',
                   artifact_path='verify_result.py'),
    evaluation_protocol='All three frozen 20000-shot streams are test-only, seeds 20261129/30/31; no calibration, tuning or learning. Detector order and logical observable 0 follow circuit.stim. Each failure is any predicted logical bit differing from the measured logical bit. Report combined nominal binomial Wilson 95% interval. No threshold or decoder-improvement claim; future M02 needs separately frozen calibration data.',
    parameters=results['config'], versions=load('output/environment.json')['packages'],
    file_format='Stim b8: per shot ceil(num_bits/8) bytes, least significant bit first, detector/observable index order.',
    novelty='Known approximation reproduced; modern PyMatching already offers opt-in correlated matching.',
    readiness='Scoped M01 binding proposal supplied for review; not adoption of F015-BIND or readiness for all child tasks.')
(ROOT/'input_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
files = ['README.md','NOTICE.md','run_experiment.py','verify_result.py','check_controls.py',
         'requirements.lock.txt','input_manifest.json','source-access.json','experiment.log',
         'verification.json','negative-controls.json','replay-comparison.json','pipeline-resources.json',
         'output/results.json','output/environment.json','output/correlated_terms.json']
files += ['output/'+entry['name'] for entry in inputs]
assert len(files) <= 32
artifacts = []
for name in files:
    raw = (ROOT/name).read_bytes()
    item = dict(path=name, sha256=hashlib.sha256(raw).hexdigest())
    if name.endswith('.b8'):
        item['content_base64'] = base64.b64encode(raw).decode()
    else:
        item['content_utf8'] = raw.decode()
    artifacts.append(item)
sources = [dict(url=url, locator=locator, checked_at=now) for url,locator in [
    ('https://github.com/quantumlib/Stim','README: stabilizer circuit and detector error model support'),
    ('https://github.com/quantumlib/Stim/blob/v1.15.0/doc/file_format_dem_detector_error_model.md','error instruction and separator target semantics; correlated Y-error decomposition'),
    ('https://github.com/oscarhiggott/PyMatching/blob/v2.3.1/src/pymatching/matching.py','Matching.from_detector_error_model: default enable_correlations=False and opt-in correlation support'),
    ('https://doi.org/10.22331/q-2021-07-06-497','Gidney 2021 Stim paper, attribution; no new performance claim derived here')]]
findings = [dict(statement='Frozen distance-3, three-round X-memory circuit has 291 error instructions, of which 213 contain correlated components; independent split has 568 instructions. Default matching graphs are exactly equal.',
                 source_indices=[0,1,2], artifact_paths=['output/results.json','output/correlated_terms.json','verification.json']),
            dict(statement='For a frozen two-component mechanism, joint activation is p instead of p^2 (factor 2142.510066960502). Full-model D5/D6 pair total variation is 0.005262612765712429 with both detector marginals preserved exactly. Separate rational implementations agree.',
                 source_indices=[1,2], artifact_paths=['output/results.json','verify_result.py','verification.json']),
            dict(statement='Default reference MWPM has 49 failures in 60000 frozen test shots; nominal Wilson 95% interval [0.0006178393526353001,0.0010794096291750672]. Saved-shot replay, 34 verification checks, two rejected tampering controls and a fresh deterministic replay pass.',
                 source_indices=[0,2], artifact_paths=['output/results.json','negative-controls.json','replay-comparison.json'])]
for task_id,kind,target in [('F015-M01','reproduction','evidence.json'),('F015-BIND','input_binding','binding-evidence.json')]:
    task = load(task_id+'-task.json')['task']['original_record']
    envelope = dict(format='research-evidence-v1', task_id=task_id, context_sha256=task['context_sha256'],
        submission_kind=kind, scope_statement=manifest['selected_scope']+' Input binding is scoped to this audit and not claimed adopted.',
        sources=sources, artifacts=artifacts, findings=findings,
        reproducibility=dict(commands=[
            'python3 -m venv .venv', 'PYTHONPATH= .venv/bin/pip install -r requirements.lock.txt',
            'PYTHONPATH= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python run_experiment.py output-replay',
            'PYTHONPATH= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python verify_result.py output',
            'PYTHONPATH= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python check_controls.py'],
            environment='Python 3.10.12, Linux x86_64; pinned requirements.lock.txt. One CPU thread, no GPU or paid compute; software installation/network bootstrap is separate from the measured pipeline budget.', executed=True),
        resources={k:resources[k] for k in ['wall_seconds','cpu_cores','ram_mib','gpu']},
        limitations=results['limitations']+['Binding is a scoped proposal, not maintainer adoption or full readiness of all F015 microtasks.'],
        scientific_question_solved=False)
    (ROOT/target).write_text(json.dumps(envelope, indent=2)+'\n')
print(json.dumps(dict(artifacts=len(artifacts), envelopes=['evidence.json','binding-evidence.json'])))
