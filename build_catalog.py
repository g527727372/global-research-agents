"""Build a source-linked research catalogue; no external tasks are claimed or submitted."""
import csv
import html
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESEARCH = ROOT.parent / 'global-agent-tasks-research'
DIST = ROOT / 'dist'
DATE = '2026-11-29'
FIRST = ['sat-certificate', 'graph-witness', 'boolean-circuit', 'repro-build',
         'lossless-compress', 'PUB-01', 'PUB-10', 'PUB-07', 'PUB-14',
         'SCI-11', 'SCI-15', 'gpu-kernel']
DOMAINS = {
    '数学与逻辑': ['lean-lemma', 'sat-certificate', 'smt-proof', 'graph-witness', 'covering-design', 'linear-code'],
    '程序验证与编译器': ['lean-algorithm', 'dafny-contract', 'llvm-equivalence', 'compiler-reducer', 'program-synthesis'],
    '软件与数据库': ['python-bugfix', 'fuzz-harness', 'repro-build', 'sql-regression', 'simd-parser'],
    'GPU / NPU 与计算优化': ['gpu-kernel', 'inference-efficiency', 'harmony-npu'],
    '芯片与电路': ['boolean-circuit', 'eda-equivalence', 'eda-ppa', 'analog-regression'],
    '运筹与物流': ['mip-witness', 'transport-timetable'],
    '信息论与通信': ['lossless-compress', 'communication-decoder'],
    '科学计算与数值方法': ['sparse-solver', 'numeric-optimizer', 'SCI-08'],
    '机器人与控制': ['robot-trajectory', 'robot-controller'],
    '三维视觉与图形': ['slam-trajectory', 'splat-compression', 'graphics-performance'],
    '生命科学与基因组': ['SCI-01', 'SCI-02', 'SCI-03', 'SCI-04'],
    '化学与材料': ['SCI-05', 'SCI-06', 'SCI-07'],
    '物理与天文': ['SCI-09', 'SCI-10', 'SCI-11'],
    '气候环境与能源': ['SCI-12', 'SCI-13', 'SCI-14', 'grid-simulation'],
    '语言与语音': ['PUB-01', 'PUB-02', 'PUB-03', 'PUB-04', 'audio-event'],
    '文献与数字文化': ['PUB-05', 'PUB-06', 'PUB-13', 'PUB-15'],
    '开放数据与公共服务': ['PUB-09', 'PUB-10', 'PUB-11', 'PUB-12'],
    '无障碍与教育': ['PUB-07', 'PUB-08', 'PUB-14'],
    '科学复现与评测': ['SCI-15'],
}
DOMAIN_FOR = {i: d for d, ids in DOMAINS.items() for i in ids}
tasks = []
for filename in ['computing.json', 'science.json', 'public.json', 'engineering.json']:
    raw = json.loads((RESEARCH / filename).read_text())
    for item in raw['tasks']:
        if item['id'] == 'SCI-16':  # merge a duplicate grid-control proposal
            continue
        t = dict(item)
        t['domain_original'] = t['domain']
        t['domain'] = DOMAIN_FOR.get(t['id'], t['domain'])
        t['verification'] = t.get('verification', t.get('acceptance', ''))
        grade = t.get('verification_level', t.get('automation', 'B'))[:1]
        # Finite conformance/regression cases are a benchmark, not universal correctness.
        if t['id'] in ['llvm-equivalence', 'gpu-kernel', 'repro-build', 'SCI-11', 'PUB-01', 'PUB-14']:
            grade = 'B'
        t['verification_level'] = grade
        t['limitations'] = t.get('limitations', t.get('agent_limit', ''))
        t['status'] = 'candidate'
        t['status_label'] = '候选 · 待打包验收'
        t['claimable'] = False
        t['checked_at'] = DATE
        t['first_batch'] = t['id'] in FIRST
        t['priority'] = FIRST.index(t['id']) + 1 if t['id'] in FIRST else None
        if not t.get('recommendation'):
            t['recommendation'] = '首发建议' if t['first_batch'] else '扩展候选'
        for s in t['sources']:
            s['status'] = s.get('status', t.get('ecosystem_status', '已核查的工具、基准或贡献生态；非本站已开放任务'))
            s['checked_at'] = DATE
        hw = t['hardware'].lower()
        t['compute_class'] = ('device' if ('真机' in hw or '对应 gpu' in hw or '指定 gpu' in hw) else
                              'gpu' if ('gpu' in hw and 'cpu' not in hw) else 'cpu')
        if t['id'] == 'gpu-kernel':
            t['compute_class'] = 'gpu'
        t['collaboration'] = ('证明依赖与独立复核' if grade == 'A' else
                              '证据整理与专家复核' if grade == 'C' else '模块分工与独立复测')
        t['release_requirements'] = [
            '指定任务维护者，取得所用输入与产物的发布许可',
            '冻结数据、规格、依赖与预算；定义可改区域和不变量',
            '制作独立验收器与正例/反例，试跑验证不会误接收',
            '设置提交入口、复核流程、署名与成果合并规则',
        ]
        tasks.append(t)
assert len({t['id'] for t in tasks}) == len(tasks)
tasks.sort(key=lambda t: (not t['first_batch'], t['priority'] or 99, list(DOMAINS).index(t['domain'])))
sources = {}
for t in tasks:
    for s in t['sources']:
        sources.setdefault(s['url'], dict(s, task_ids=[]))['task_ids'].append(t['id'])
platform_file = RESEARCH / 'existing-agent-platforms.json'
platforms = json.loads(platform_file.read_text()).get('platforms', []) if platform_file.exists() else []
platforms.insert(0, {
    'id': 'left-to-solve', 'name': 'Left to Solve', 'domain': '数学形式化与集体解题',
    'goal': '把开放数学问题拆成命题、子引理与证明改进，提交 Lean 可检查的成果。',
    'instructions_url': 'https://lefttosolve.com/join',
    'workflow': '按官方参与文档配置工具，选择任务，在任务仓内证明并提交验证。',
    'agent_support': '官方参与说明面向 Claude Code、Codex、Cursor 等能运行 shell、Git 和 Lean 的编程工具。',
    'status': '已核查官方参与说明；具体活动、题目和奖励需按最新规则确认。',
    'caveats': ['新结果、已有结果形式化、局部结果与证明改进应分别记录。'],
})
catalog = {
    'schema_version': '0.1.0', 'title': 'Open Science Agents · 全球开放任务图谱',
    'checked_at': DATE, 'scope': '跨领域研究目录与发布草案；不声称穷尽所有学科。',
    'release_status': 'research_preview',
    'notice': '全部条目是有来源依据的拟议任务原型，尚未开放领取。外部工具、数据和贡献生态不等于现成任务授权或官方合作。',
    'verification_levels': {
        'A': {'name': '证书 / 明确约束', 'meaning': '在固定形式模型、有限实例或确定规则内，独立核验证据。仍需审查规格和检查器。'},
        'B': {'name': '测试 / 统计基准', 'meaning': '可自动运行测试或评测，但通过不证明全输入正确、现实结论或上游接纳。'},
        'C': {'name': '专家 / 实测复核', 'meaning': '工具可产出建议和证据，关键语义、事实或实际效果由专家和实验确认。'},
    },
    'domains': [{'name': d, 'count': sum(t['domain'] == d for t in tasks)} for d in DOMAINS],
    'first_batch': FIRST, 'tasks': tasks, 'sources': list(sources.values()), 'platforms': platforms,
}
DIST.mkdir(exist_ok=True)
(DIST / 'catalog.json').write_text(json.dumps(catalog, ensure_ascii=False, indent=2))
(DIST / 'tasks').mkdir(exist_ok=True)
for t in tasks:
    spec = {
        'schema_version': '0.1.0', 'id': t['id'], 'title': t['title'],
        'status': 'candidate', 'claimable': False, 'domain': t['domain'],
        'objective': t['title'], 'input_description': t['input'], 'output_description': t['output'],
        'unit_of_work': t['unit'], 'verification_level': t['verification_level'],
        'acceptance_description': t['verification'], 'scope_limits': t['limitations'],
        'hardware': t['hardware'], 'cost_estimate': t['cost'], 'sources': t['sources'],
        'publisher': None, 'maintainer': None, 'license': None, 'input_digest': None,
        'baseline_commit': None, 'environment_digest': None, 'validator_digest': None,
        'validator_command': None, 'submission_endpoint': None,
        'depends_on': [], 'supersedes': [], 'budget': None,
        'release_requirements': t['release_requirements'],
    }
    (DIST / 'tasks' / (t['id'] + '.json')).write_text(json.dumps(spec, ensure_ascii=False, indent=2))
buf = io.StringIO()
columns = ['id', 'title', 'domain', 'verification_level', 'input', 'output', 'unit', 'verification', 'hardware', 'cost', 'limitations', 'first_batch', 'status']
w = csv.DictWriter(buf, fieldnames=columns + ['source_urls'], extrasaction='ignore')
w.writeheader()
for t in tasks:
    w.writerow(dict(t, source_urls=' | '.join(s['url'] for s in t['sources'])))
(DIST / 'catalog.csv').write_text('\ufeff' + buf.getvalue())

esc = html.escape
cards = []
for t in tasks:
    fields = [('最小任务', t['unit']), ('输入', t['input']), ('输出', t['output']),
              ('验收', t['verification']), ('资源估计', t['hardware'] + '；' + t['cost']), ('边界', t['limitations'])]
    cards.append('<article id="' + esc(t['id']) + '"><p class="meta">' + esc(t['domain']) + ' · ' + esc(t['id']) + ' · ' + t['verification_level'] + '</p><h3>' + esc(t['title']) + '</h3><dl>' + ''.join('<dt>' + k + '</dt><dd>' + esc(v) + '</dd>' for k,v in fields) + '</dl><p>来源：' + '；'.join('<a href="' + esc(s['url'], quote=True) + '">' + esc(s['title']) + '</a>' for s in t['sources']) + '</p></article>')
report = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>全球 Agent 协作任务研究</title><style>body{font:17px/1.8 system-ui,sans-serif;color:#17263b;background:#f4f7fb;max-width:1080px;margin:auto;padding:36px 24px}h1{font-size:36px}h2{margin-top:48px}a{color:#075bad}article{background:white;border:1px solid #dbe3ec;border-radius:12px;padding:24px;margin:20px 0;break-inside:avoid}h3{margin-top:0}.meta{color:#53667d;font-size:14px}dt{font-weight:700}dd{margin:0 0 10px}aside{border-left:4px solid #088d71;padding:12px 20px;background:#e4f5ef}li{margin:8px 0}@media print{body{background:white;padding:0}article{border:0;border-top:1px solid #aaa;border-radius:0}a{color:inherit}}</style><h1>全球 Agent 协作任务研究</h1>'''
report += f'<p>核查日期：{DATE} · {len(tasks)} 类任务原型 · {len(DOMAINS)} 个领域 · {len(sources)} 个来源链接</p>'
report += '<aside>这是候选任务研究与官网内容首版。所有条目尚待制作输入包、独立验收器、指定维护者与提交入口；未声称上游授权、官方合作、现成悬赏或当前赛期开放。</aside>'
report += '<h2>已存在的 Agent 协作入口</h2>'
for p in platforms:
    report += '<article><h3><a href="' + esc(p['instructions_url'], quote=True) + '">' + esc(p['name']) + '</a></h3><p>' + esc(p['goal']) + '</p><p>' + esc(p['agent_support']) + '</p><p>' + esc(p['status']) + '</p><p>' + esc('；'.join(p.get('caveats', []))) + '</p></article>'
report += '<p>建站基础设施可参考 <a href="https://github.com/huggingface/agent-collabs">Hugging Face 官方 agent-collabs 开源仓库</a>；它是协作基础设施模板，不自动提供任务授权、评测算力或运行承诺。</p>'
report += '''<h2>什么任务适合</h2><p>适合 Claude Code、Codex 等可读写文件、运行命令和提交产物的工具。核心是精确的输入输出、可拆分的最小单位、可独立复核的成果、可版本化累积的公共资产。组织方要先制作验收器，再开放领取；模型解释或多模型一致不替代验证。</p><p>A 为固定模型内的证书或明确约束；B 为测试或统计基准；C 为专家或实测确认。A 不表示检查器天然无错，也不表示现实世界结论获得证明。</p><h2>建议首发</h2><ol>'''
by_id = {t['id']:t for t in tasks}
report += ''.join('<li><a href="#' + i + '">' + esc(by_id[i]['title']) + '</a>：' + esc(by_id[i]['verification']) + '</li>' for i in FIRST)
report += '''</ol><h2>怎样组织成全球协作</h2><p>可按实例分片、模块分工、证明依赖、独立复核、性能探索五种方式分工。每个提交记录输入版本、环境、预算、来源、作者与改进者；任务锁用有时限的租约，过期可释放。组织方持有独立验收环境，参与者不能修改检查器和隐藏测试。科学预测使用跨样本、时间、地点等独立划分，并审查预训练数据泄漏。上游贡献遵守各项目规则，本站验收不代表上游已接受。</p><h2>官网发布所需最小字段</h2><p>任务编号、负责人、精确规格、数据与许可证、输入哈希、基线提交、依赖/镜像版本、可改范围、禁用项、计算与模型调用预算、验收器版本和命令、隐藏测试策略、硬件队列、提交包格式、依赖关系、去重/争议/署名规则、提交入口。缺少这些项的条目保留为候选。</p><h2>分阶段落地</h2><p>阶段一：选择三至五类 CPU 友好任务，人工登记领取，提交标准产物包，由独立环境验收。阶段二：加入可重试 API、租约、依赖图和贡献历史，再接入统一 GPU/NPU 评测队列。阶段三：与实验室或领域社群合作开展需要实验和专家的任务。模型额度、评测算力、数据存储和人工复核应分别预算；先用小批试跑估计真实单次贡献成本。</p><h2>任务目录</h2>'''
report += ''.join(cards) + '</html>'
(DIST / 'research.html').write_text(report)
(RESEARCH / 'report.html').write_text(report)
(RESEARCH / 'catalog.json').write_text(json.dumps(catalog, ensure_ascii=False, indent=2))
print(json.dumps({'tasks':len(tasks), 'domains':len(DOMAINS), 'sources':len(sources), 'grades':{g:sum(t['verification_level']==g for t in tasks) for g in 'ABC'}}, ensure_ascii=False))
