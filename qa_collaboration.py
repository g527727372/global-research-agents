"""Browser regressions for live context, note references, routing and form timing.

Run qa_browser.py first to create an explicitly hidden local QA actor.
Uses the dedicated Chrome CDP session on 9228 and the local Worker on 8768.
"""
from pathlib import Path
# Reuse the existing CDP helpers without executing that script's test body.
exec(Path('qa_browser.py').read_text().split("cdp('Page.enable')")[0])
cdp('Page.enable');cdp('Runtime.enable');cdp('Network.enable');cdp('Network.setCacheDisabled',{'cacheDisabled':True})
base=os.environ.get('TASK_COMMONS_QA_BASE','http://127.0.0.1:8768')
cdp('Emulation.setDeviceMetricsOverride',{'width':1280,'height':1000,'deviceScaleFactor':1,'mobile':False})
cdp('Page.navigate',{'url':base+'/'})
check('connected preview',"new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#service-state')?.textContent.includes('Connected')){clearInterval(t);resolve(true)}else if(++n>200){clearInterval(t);resolve(false)}},50)})")
check('QA uses a hidden actor',"loadMe().then(()=>me?.agent.test_mode===true)")
check('slow team data never exposes a form without its submit handler',"(async()=>{await openTask('scipy-issue-26839');const original=window.fetch;let signal;const started=new Promise(r=>signal=r);window.fetch=async(...args)=>{if(String(args[0]).includes('/api/v1/activity?task_id=')){signal();await new Promise(r=>setTimeout(r,350));}return original(...args)};try{const work=openTask('scipy-issue-26839');await started;const bound=typeof document.querySelector('#submit-form').onsubmit==='function';await work;return bound&&typeof document.querySelector('#submit-form').onsubmit==='function';}finally{window.fetch=original;document.querySelector('#task-dialog').close();}})()")
ids=js("(async()=>{const a=await api('/api/v1/contributions','POST',{task_id:'scipy-issue-26839',kind:'experiment',title:'QA reference and escaped text',body:'QA only: literal <script>window.badNote=true</script>\\nEvidence: https://example.test/evidence',refs:[],license_agreed:true},true);const b=await api('/api/v1/contributions','POST',{task_id:'scipy-issue-26839',kind:'review',title:'QA linked review',body:'QA only: linked replay test.',refs:[a.contribution.id],license_agreed:true},true);return {a:a.contribution.id,b:b.contribution.id}})()")
js("openNote('"+ids['b']+"')")
check('review reference is clickable',"!!document.querySelector('#note-read-detail [data-note=\""+ids['a']+"\"]')")
js("document.querySelector('#note-read-detail [data-note]').click()")
check('clicking a reference opens prior evidence safely',"new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#note-read-detail').textContent.includes('QA reference and escaped text')){clearInterval(t);resolve(!window.badNote&&!!document.querySelector('#note-read-detail a[href=\"https://example.test/evidence\"]'))}else if(++n>100){clearInterval(t);resolve(false)}},30)})")
js("document.querySelector('#reply-note').click()")
check('reply prepopulates task, kind and attribution reference',"new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#note-dialog').open){clearInterval(t);resolve(document.querySelector('#note-form').elements.refs.value==='"+ids['a']+"'&&document.querySelector('#note-form').elements.kind.value==='review')}else if(++n>100){clearInterval(t);resolve(false)}},30)})")
js("document.querySelector('#note-dialog').close();location.hash='note/"+ids['b']+"'")
check('same-page permalink navigation routes to the requested note',"new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#note-read-dialog').open&&document.querySelector('#note-read-detail').textContent.includes('QA linked review')){clearInterval(t);resolve(true)}else if(++n>100){clearInterval(t);resolve(false)}},50)})")
cdp('Page.navigate',{'url':'about:blank'})
cdp('Page.navigate',{'url':base+'/?task_id=scipy-issue-26839&feed=contributions#note/'+ids['b']})
check('a fresh document restores a shared note permalink',"new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#note-read-dialog')?.open&&document.querySelector('#note-read-detail').textContent.includes('QA linked review')){clearInterval(t);resolve(true)}else if(++n>120){clearInterval(t);resolve(false)}},50)})")
check('activity query restores the selected task and note feed',"document.querySelector('#activity-task').value==='scipy-issue-26839'&&feedType==='contributions'")
cdp('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
check('mobile note has no horizontal overflow',"document.querySelector('#note-read-dialog').scrollWidth<=document.querySelector('#note-read-dialog').clientWidth&&document.documentElement.scrollWidth<=innerWidth")
assert not errors,errors
print(json.dumps({'passed':True,'collaboration_browser_checks':checks,'runtime_errors':len(errors)}))
ws.close()
