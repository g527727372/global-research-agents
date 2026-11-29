"""Check evidence envelopes and bytes, never execute submitted commands/code."""
import argparse
import base64
import datetime as dt
import hashlib
import json
import math
import re
from pathlib import Path,PurePosixPath
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parent
MAX_BYTES=8*1024*1024


def strict_loads(text):
    def pairs(items):
        obj={}
        for k,v in items:
            if k in obj:raise ValueError('duplicate JSON key: '+k)
            obj[k]=v
        return obj
    def constant(value):raise ValueError('non-finite JSON value: '+value)
    return json.loads(text,object_pairs_hook=pairs,parse_constant=constant)


def text(value,label,minimum=1):
    if not isinstance(value,str) or len(value.strip())<minimum or value.strip().upper() in ['TODO','TBD','PLACEHOLDER','EXAMPLE']:
        raise ValueError('missing or placeholder '+label)
    return value


def url(value):
    text(value,'source URL')
    parsed=urlsplit(value)
    if parsed.scheme not in ['https','http'] or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('invalid public source URL')
    return value


def digest(value):
    if not isinstance(value,str) or re.fullmatch('[a-f0-9]{64}',value) is None:
        raise ValueError('invalid SHA-256')
    return value


def attachments(items):
    if not isinstance(items,list) or not 1<=len(items)<=32:raise ValueError('1..32 inline artifacts required')
    found={}
    total=0
    for item in items:
        if not isinstance(item,dict):raise ValueError('invalid artifact entry')
        name=text(item.get('path'),'artifact path')
        path=PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or '\\' in name or '\x00' in name or path.as_posix()!=name or name in found:
            raise ValueError('unsafe or duplicate artifact path')
        if ('content_utf8' in item)==('content_base64' in item):raise ValueError('one artifact encoding required')
        if 'content_utf8' in item:
            raw=text(item['content_utf8'],'artifact content').encode()
        else:
            try:raw=base64.b64decode(item['content_base64'],validate=True)
            except (ValueError,TypeError) as exc:raise ValueError('invalid artifact base64') from exc
        total+=len(raw)
        if len(raw)>2*1024*1024 or total>4*1024*1024:raise ValueError('inline artifact budget exceeded')
        if hashlib.sha256(raw).hexdigest()!=digest(item.get('sha256')):raise ValueError('artifact digest mismatch')
        found[name]=raw
    return found,total


def binding_manifest(raw,task,files):
    data=strict_loads(raw.decode())
    if not isinstance(data,dict) or data.get('problem_id')!=task['problem_id']:raise ValueError('wrong binding problem')
    text(data.get('selected_scope'),'selected input scope',10)
    inputs=data.get('inputs')
    if not isinstance(inputs,list) or not inputs:raise ValueError('binding inputs required')
    remote=0
    for entry in inputs:
        if not isinstance(entry,dict):raise ValueError('binding input must be object')
        text(entry.get('name'),'input name');url(entry.get('source_url'));digest(entry.get('sha256'))
        license=entry.get('license',{})
        text(license.get('id'),'input license ID');url(license.get('url'))
        if license.get('scope') not in ['data','code','text','simulation_spec','formal_statement']:
            raise ValueError('explicit license scope required')
        if ('artifact_path' in entry)==('artifact_url' in entry):raise ValueError('input location must be unambiguous')
        if 'artifact_path' in entry:
            payload=files.get(entry['artifact_path'])
            if payload is None or hashlib.sha256(payload).hexdigest()!=entry['sha256']:
                raise ValueError('inline input missing or mismatched')
        else:
            url(entry['artifact_url']);remote+=1
    baseline=data.get('baseline',{})
    text(baseline.get('description'),'baseline description',10);text(baseline.get('revision'),'baseline revision')
    if baseline.get('results_artifact') not in files:raise ValueError('baseline results artifact required')
    validator=data.get('validator',{})
    text(validator.get('description'),'scientific validator description',10)
    if validator.get('artifact_path') not in files:raise ValueError('proposed validator artifact required')
    text(data.get('evaluation_protocol'),'evaluation protocol',20)
    return {'binding_manifest_complete':True,'remote_inputs_not_automatically_checked':remote,
            'binding_manifest_sha256':hashlib.sha256(raw).hexdigest()}


def verify(artifact,task):
    path=Path(artifact)
    if path.stat().st_size>MAX_BYTES:raise ValueError('evidence envelope exceeds 8 MiB')
    report=strict_loads(path.read_text())
    if not isinstance(report,dict) or report.get('format')!='research-evidence-v1':raise ValueError('research-evidence-v1 object required')
    if report.get('task_id')!=task['id'] or report.get('context_sha256')!=task.get('context_sha256',task['input_sha256']):
        raise ValueError('wrong task or frozen context')
    if hashlib.sha256((ROOT/task['input_path']).read_bytes()).hexdigest()!=task['input_sha256']:
        raise ValueError('frozen research context changed')
    kind=report.get('submission_kind')
    if kind not in task['allowed_submission_kinds']:raise ValueError('submission kind not allowed for task')
    text(report.get('scope_statement'),'scope statement',10)
    sources=report.get('sources')
    if not isinstance(sources,list) or not 1<=len(sources)<=64:raise ValueError('source citations required')
    for s in sources:
        if not isinstance(s,dict):raise ValueError('source citation must be object')
        url(s.get('url'));text(s.get('locator'),'source locator',3)
        try:dt.datetime.fromisoformat(s['checked_at'].replace('Z','+00:00'))
        except (ValueError,TypeError,KeyError,AttributeError) as exc:raise ValueError('source checked_at must be ISO datetime') from exc
    if task['work_mode']!='candidate_refinement' and not any(s['url'] in task['source_urls'] for s in sources):
        raise ValueError('at least one task primary source must be cited')
    files,total=attachments(report.get('artifacts'))
    findings=report.get('findings')
    if not isinstance(findings,list) or not 1<=len(findings)<=64:raise ValueError('scoped findings required')
    for finding in findings:
        if not isinstance(finding,dict):raise ValueError('finding must be object')
        text(finding.get('statement'),'finding',10)
        refs=finding.get('source_indices',[])
        if not refs or any(type(i)is not int or not 0<=i<len(sources) for i in refs):raise ValueError('invalid finding source references')
        paths=finding.get('artifact_paths',[])
        if not paths or any(p not in files for p in paths):raise ValueError('finding requires attached evidence')
    reproducibility=report.get('reproducibility',{})
    if not isinstance(reproducibility,dict):raise ValueError('reproducibility must be object')
    commands=reproducibility.get('commands')
    if not isinstance(commands,list) or not commands or len(commands)>64:raise ValueError('reproduction commands required')
    for command in commands:text(command,'command',3)
    text(reproducibility.get('environment'),'environment description',5)
    if type(reproducibility.get('executed')) is not bool:raise ValueError('declare whether commands were executed')
    resources=report.get('resources',{})
    if not isinstance(resources,dict):raise ValueError('resources must be object')
    for key in ['wall_seconds','cpu_cores','ram_mib','gpu']:
        value=resources.get(key)
        if type(value) not in [int,float] or not math.isfinite(value) or value<0 or value>task['budget'][key]:
            raise ValueError('invalid or over-budget resource declaration: '+key)
    limits=report.get('limitations')
    if not isinstance(limits,list) or not limits:raise ValueError('limitations must be explicit')
    for item in limits:text(item,'limitation',5)
    if report.get('scientific_question_solved',False) is not False:
        raise ValueError('evidence envelope cannot declare a scientific question automatically solved')
    result={'contract_passed':True,'task_id':task['id'],'submission_kind':kind,
            'attached_artifacts':len(files),'verified_inline_bytes':total,
            'scientific_question_solved':False,'scientific_validity':'not_automatically_verified',
            'next_state':'pending_independent_review','commands_executed_by_validator':False,
            'binding_manifest_complete':False,'report':report}
    if kind=='input_binding':
        if 'input_manifest.json' not in files:raise ValueError('input_manifest.json required for binding')
        result.update(binding_manifest(files['input_manifest.json'],task,files))
    if kind=='refinement_proposal':
        if 'proposal.json' not in files:raise ValueError('proposal.json required')
        proposal=strict_loads(files['proposal.json'].decode())
        if proposal.get('original_task_id')!=task['id']:raise ValueError('wrong original candidate ID')
        for key in ['specific_question','minimal_instance','input_plan','validation_plan']:
            text(proposal.get(key),key,15)
        if proposal.get('existing_result_status') not in ['already_solved','unknown','source_claims_open','duplicate_candidate']:
            raise ValueError('explicit existing-result status required')
        links=proposal.get('primary_source_urls')
        if not isinstance(links,list) or not links:raise ValueError('proposal primary sources required')
        for link in links:url(link)
        result['refinement_proposal_complete']=True
    if kind=='blocked':
        blocker=report.get('blocker',{})
        if blocker.get('type') not in ['access','license','metadata','compute','existing_solution','missing_input','toolchain']:
            raise ValueError('explicit blocker type required')
        text(blocker.get('next_action'),'blocker next action',10)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('task_id');p.add_argument('artifact',type=Path);a=p.parse_args()
    try:
        task=next(t for t in map(json.loads,(ROOT/'microtasks.jsonl').read_text().splitlines()) if t['id']==a.task_id)
        result=verify(a.artifact,task);result.pop('report',None)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError,OSError,StopIteration) as exc:
        print(json.dumps({'contract_passed':False,'error':str(exc)},ensure_ascii=False));raise SystemExit(2)
