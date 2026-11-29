"""Make every live task claimable, with explicit limits on what is verified."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def enable_work(tasks,problems,sources):
    parents={p['id']:p for p in problems}
    contexts=ROOT/'work_contexts'
    contexts.mkdir(exist_ok=True)
    for task in tasks:
        archived=task['status'] in ['complete_with_limits','closed_by_general_certificate']
        task.update(claim_dependencies=[],scientific_dependencies=list(task['depends_on']),
                    scientific_inputs_frozen=task['problem_id']=='F001',
                    claim_semantics='A lease authorizes bounded work; it does not certify scientific readiness or novelty.')
        if archived:
            task.update(work_mode='archived',claimable=False)
            continue
        if task['id'].startswith('C60-'):
            task.update(work_mode='bounded_constructive_search' if task['id'].startswith('C60-R7-') else 'exact_finite_search',
                        status='ready',claimable=True,claim_dependencies=['F001-BIND'])
            if task['id'].startswith('C60-R7-'):
                task.update(blockers=[],acceptance='距离至少21的构造通过精确检查才接受；600秒尝试失败仅记进展，不是该族不存在证明。')
            continue
        parent=parents[task['problem_id']]
        mode='input_binding' if task['role']=='input_binding' else 'research_investigation'
        scientific_blockers=task['blockers']
        task.update(work_mode=mode,status='ready',claimable=True,blockers=[],
                    scientific_blockers=scientific_blockers,scientific_inputs_frozen=False,
                    input_kind='frozen_research_context_not_scientific_dataset',
                    original_scientific_acceptance=task['acceptance'],
                    acceptance='验证任务上下文、来源引用、附件摘要和提交结构后进入独立复核；不会自动宣告科研问题已解决。',
                    allowed_submission_kinds=['input_binding','readiness_assessment','blocked','attempt'] if mode=='input_binding'
                    else ['readiness_assessment','reproduction','result_claim','blocked','attempt'],
                    initial_milestone='复查原始来源与已有结果，确认一个符合本题范围的输入；不可得时提交访问证据和明确阻塞。',
                    negative_result_policy='结构合格的失败/阻塞报告可以进入复核；不视为科学不存在性证明。',
                    hidden_test_policy='No hidden scientific test. Automated checks cover contract and attached bytes; scientific claims require independent review.',
                    attribution_policy='Identify contributors and cite original sources; preserve third-party data and code licenses.',
                    submission_format='research-evidence-v1; see evidence_validator.py and evidence_templates/',
                    verification_level='B_evidence_contract_then_independent_review')
        context={'format':'research-work-context-v1','task_id':task['id'],'problem_id':task['problem_id'],
                 'domain':task['domain'],'parent_title':parent['title'],'question':task['question'],
                 'bounded_scope':task['bounded_scope'],'scientific_acceptance':task['original_scientific_acceptance'],
                 'scientific_dependencies':task['scientific_dependencies'],'scientific_blockers':scientific_blockers,
                 'source_evidence':sources[task['problem_id']], 'source_urls':task['source_urls'],
                 'pinned_code_commit':parent.get('pinned_code_commit'),
                 'allowed_submission_kinds':task['allowed_submission_kinds'],
                 'budget':task['budget'],'scientific_inputs_frozen':False,
                 'global_novelty':'not_established',
                 'deliverables':['One scoped finding or documented blocker, with source locators.',
                                 'At least one actual inline artifact with SHA-256, e.g. access log, input manifest, analysis code or results.',
                                 'Commands/environment and actual resource declaration; list limitations.',
                                 'Input-binding proposals additionally include inputs, data/code licenses, baseline, validator and evaluation protocol.'],
                 'review_boundary':'A checked envelope is not a checked experiment, proof or new discovery.'}
        path=contexts/(task['id']+'.json')
        path.write_text(json.dumps(context,ensure_ascii=False,indent=2)+'\n')
        task.update(input_path=path.relative_to(ROOT).as_posix(),input_sha256=sha(path),
                    context_sha256=sha(path),
                    validator='evidence_validator.py',validator_sha256=sha(ROOT/'evidence_validator.py'),
                    validator_argv=['python3','evidence_validator.py',task['id'],'{artifact}'],
                    environment_path='environment.json',environment_sha256=sha(ROOT/'environment.json'))
    return tasks
