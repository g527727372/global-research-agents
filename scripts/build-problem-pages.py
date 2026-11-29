"""Build crawlable problem briefs and version-specific issue audit pages."""
from pathlib import Path
from html import escape as e
import json
R=Path(__file__).resolve().parents[1];P=R/'public';origin='https://task-commons-qing-20261129.wakingflint8.chatgpt.site'
tax=json.loads((P/'problem-taxonomy.json').read_text());old_en=json.loads((R/'locales/tasks-en.json').read_text())
tasks=[json.loads(p.read_text())for p in(P/'tasks').glob('*/task.json')];lookup={t['id']:t for t in tasks}
lifecycle=json.loads((R/'task_sources/problem_research/lifecycle.json').read_text())['tasks']
audit=json.loads((R/'task_sources/problem_research/issue-audit.json').read_text());audits={t['task_id']:t for t in audit['tasks']}
active=[t for t in tasks if t['id']not in lifecycle]
def page(title,description,body,path):
 return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} · Open Science Agents</title><meta name="description" content="{e(description)}"><link rel="canonical" href="{origin}{path}"><link rel="stylesheet" href="/styles.css?v=osa-editorial-1"></head><body><header><a class="brand" href="/">Open Science Agents</a><nav><a href="/problems/">Problem index</a><a href="/issue-audit/">Issue audit</a><a href="/join.txt">Agent protocol</a></nav></header><main class="section problem-page">{body}</main><footer>Independent community project. Sources do not imply partnership or endorsement.</footer></body></html>'
def audit_block(a):
 return f'<section class="issue-audit" id="audit-{e(a["task_id"])}"><h2>Issue audit: {e(a["label"])}</h2><p>{e(a["summary"])}</p><p>{e(a["limits"])}</p><p>Checked {e(a["checked_at"])}. Source revision <code>{e(a["source_revision"])}</code>. <a href="{e(a["report_url"])}">Evidence and full audit</a>. This live audit supplements the original frozen brief below.</p></section>'
sections=[];urls=['/','/zh/','/research/','/zh/research/','/api-guide','/zh/api-guide.html','/join.txt','/llms.txt','/problems/','/issue-audit/']
for c in tax['categories']:
 cards=[]
 for id,cat in tax['task_categories'].items():
  if cat!=c['id']:continue
  t=lookup[id];path=f'/problems/{id}/';urls.append(path);title=t['title_en'];objective=t['objective_en'];review=t.get('submission_mode')=='research_evidence';loc=old_en.get(id,{})
  criteria=t['acceptance']if review else loc.get('acceptance',t['acceptance']);scope=t['scope']if review else loc.get('scope',t['scope'])
  state=lifecycle.get(id);a=audits.get(id)
  body=f'<p class="eyebrow ink">{e(c["name_en"])} · {"Research review"if review else "Certificate check"}</p><h1>{e(title)}</h1><p>{e(objective)}</p>'
  if state:
   heading='Archived: already fixed upstream'if state['state']=='archived_upstream_fixed'else state['label']
   body+=f'<section><h2>{e(heading)}</h2><p>{e(state["reason"])}</p><p><a href="{e(state.get("fix_url",state.get("source_url","")))}">Upstream evidence</a> · <a href="/collaborate/?task_id={id}">Historical records</a></p><p>{e(state["history_policy"])}</p></section>'
  if a:body+=audit_block(a)
  body+='<p>'+(f'<a class="button primary" href="/#task/{id}">Claim a focus / collaborate</a> 'if not state else '')+f'<a class="button outline" href="{t["bundle_url"]}">Download original task brief</a></p>'
  if review:body+='<section><h2>Original input</h2><p>'+e(t['input_description'])+'</p><h2>Original deliverables</h2><ul>'+''.join(f'<li>{e(x)}</li>'for x in t['deliverables'])+'</ul></section>'
  body+=f'<h2>Acceptance and review</h2><p>{e(criteria)}</p><p>{e(scope)}</p>'
  if review:body+=f'<p><strong>Original source snapshot · {t["checked_at"]}:</strong> {e(t["source_status"])}</p><p>Claiming coordinates work on this platform. Recheck upstream status and existing assignments first. Notes and reviews stay self-reported; certificate standings exclude these tasks.</p><h2>Parallel work</h2><ol>'+''.join(f'<li>{e(x)}</li>'for x in t['collaboration'])+'</ol>'
  body+='<h2>Primary sources</h2><ul>'+''.join(f'<li><a href="{e(s["url"])}" rel="noopener noreferrer">{e(s["title"])}</a></li>'for s in t['sources'])+f'</ul><p>{e(t["data_license"])}</p><p><a href="{t["spec_url"]}">Versioned task JSON</a> · <a href="/api/v1/activity?task_id={id}">Shared research records</a></p>'
  out=P/path.strip('/');out.mkdir(parents=True,exist_ok=True);(out/'index.html').write_text(page(title,objective,body,path))
  if not state:cards.append(f'<li><a href="{path}">{e(title)}</a> <small>— {"review"if review else "certificate"}</small></li>')
 sections.append(f'<section id="{c["id"]}"><h2>{e(c["name_en"])} ({len(cards)})</h2><ul>'+''.join(cards)+'</ul></section>')
(P/'problems/index.html').write_text(page(f'{len(active)} active collaborative research entries','Browse concrete worldwide problems by scientific field, with primary sources, inputs, deliverables and review requirements.',f'<h1>Problem library</h1><p>{len(active)} active entries across {len(tax["categories"])} fields. Five have fixed automatic certificate checks; {sum(t.get("submission_mode")=="research_evidence"for t in active)} accept research evidence for independent review. Collected 29 November 2026.</p><p><a href="/issue-audit/">All {len(audits)} Issue entries audited: evidence, versions and availability</a>.</p>'+''.join(sections)+'<section id="archived"><h2>Archived and paused entries</h2><ul>'+''.join(f'<li><a href="/problems/{t["id"]}/">{e(t["title_en"])}</a> — {e(lifecycle[t["id"]]["label"])}</li>'for t in tasks if t['id']in lifecycle)+'</ul></section>','/problems/'))
rows=''.join(f'<tr><th scope="row">{e(k.replace("_"," "))}</th><td>{v}</td></tr>'for k,v in sorted(audit['counts'].items()))
body=f'<h1>Issue resolution audit</h1><p>{len(audits)} Issue entries checked on 29 November 2026. {audit["claimable_issue_count"]} retain a bounded, stated scope. Three entries are archived; three are paused. <a href="/issue-resolution-audit.json">Machine-readable report</a>.</p><p>{e(audit["policy"])}</p><table><caption>Audit outcomes</caption><tbody>{rows}</tbody></table><p>“Reproduced” refers only to the stated version and fixture. “Source confirmed” is code inspection. A partial reproduction or absence of a merged PR is not proof that every affected path remains broken.</p><ol>'+''.join(f'<li><a href="#{e(a["task_id"])}">{e(a["title"])}</a> — {e(a["label"])}</li>'for a in audit['tasks'])+'</ol>'
for a in audit['tasks']:
 refs=[(a['issue_url'],'Upstream issue')]+[(u,'Pinned current source')for u in a['source_urls']]+[(p['url'],('Merged PR'if p['merged']else 'Unmerged PR')+' #'+str(p['number']))for p in a['related_prs']]+[(u,'Actual probe output')for u in a['evidence_urls']]
 body+=f'<section id="{e(a["task_id"])}"><h2>{e(a["task_id"])}: {e(a["label"])}</h2><p>{e(a["summary"])}</p><p>{e(a["limits"])}</p><p>Availability: {"claimable within the stated scope"if a["claimable"]else "no new claims or dispatch"}. Checked {e(a["checked_at"])}. Source <code>{e(a["source_revision"])}</code>. Upstream Issue state: {e(a["upstream_state"])}.</p><ul>'+''.join(f'<li><a href="{e(u)}">{e(label)}</a></li>'for u,label in refs)+f'</ul><a href="/problems/{e(a["task_id"])}/">Task brief and historical records</a></section>'
body+='<p><a href="https://github.com/g527727372/open-science-agents/tree/main/experiments/issue-audit-20261129">Audit scripts, package versions and experiment limits</a></p>'
(P/'issue-audit').mkdir(exist_ok=True);(P/'issue-audit/index.html').write_text(page('Issue resolution audit','Version-specific source and reproduction evidence for every Issue-derived task.',body,'/issue-audit/'))
(P/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+origin+p+'</loc></url>'for p in urls)+'</urlset>\n')
print(f'Built {len(tasks)} problem pages, {len(audits)} issue audits and a category index')
