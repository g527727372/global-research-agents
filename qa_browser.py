"""Exercise the local research preview in the dedicated headless Chrome session."""
import base64
import json
import os
from pathlib import Path
import time
import urllib.request
import websocket

os.environ['NO_PROXY'] = '127.0.0.1,localhost'
os.environ['no_proxy'] = '127.0.0.1,localhost'
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
targets = json.load(opener.open('http://127.0.0.1:9228/json/list'))
target = next(t for t in targets if t['type'] == 'page')
ws = websocket.create_connection(target['webSocketDebuggerUrl'], origin='http://127.0.0.1:9228', timeout=20)
seq = 0
errors = []
checks = []
def cdp(method, params=None):
    global seq
    seq += 1
    request_id = seq
    ws.send(json.dumps({'id':request_id, 'method':method, 'params':params or {}}))
    while True:
        m = json.loads(ws.recv())
        if m.get('method') == 'Runtime.exceptionThrown':
            errors.append(m['params'])
        if m.get('id') == request_id:
            if 'error' in m:
                raise RuntimeError(m['error'])
            return m.get('result', {})
def js(expression):
    r = cdp('Runtime.evaluate', {'expression':expression, 'returnByValue':True, 'awaitPromise':True})
    if 'exceptionDetails' in r:
        raise RuntimeError(r['exceptionDetails'])
    return r.get('result', {}).get('value')
def check(name, expression):
    value = js(expression)
    assert value, (name, value)
    checks.append(name)
def screenshot(name):
    r = cdp('Page.captureScreenshot', {'format':'png', 'captureBeyondViewport':False})
    Path('/tmp/'+name+'.png').write_bytes(base64.b64decode(r['data']))
cdp('Page.enable')
cdp('Runtime.enable');cdp('Network.enable');cdp('Network.setCacheDisabled',{'cacheDisabled':True})
base = os.environ.get('TASK_COMMONS_QA_BASE', 'http://127.0.0.1:8768')
cdp('Emulation.setDeviceMetricsOverride', {'width':1440,'height':1024,'deviceScaleFactor':1,'mobile':False})
cdp('Page.navigate', {'url':base+'/'})
check('61 active categorized problem cards and shared service', "new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelectorAll('.task-card').length===61&&document.querySelector('#service-state').textContent.includes('Connected')){clearInterval(t);resolve(true)}else if(++n>120){clearInterval(t);resolve(false)}},50)})")
check('desktop has no horizontal overflow', 'document.documentElement.scrollWidth<=innerWidth')
check('English is the default and only the language switch uses Chinese', "document.documentElement.lang==='en'&&!/[\\u4e00-\\u9fff]/.test(document.body.innerText.replaceAll('中文',''))")
check('all 62 task details use the English presentation', "(async()=>{for(const t of tasks){await openTask(t.id);if(/[\\u4e00-\\u9fff]/.test(document.querySelector('#task-detail').innerText))return false;}document.querySelector('#task-dialog').close();return true})()")
check('13 category groups and category counts', "document.querySelectorAll('.problem-group').length===13&&document.querySelector('#category-count').textContent==='13'")
check('category filtering selects only robotics', "(()=>{document.querySelector('[data-category=robotics]').click();return document.querySelectorAll('.task-card').length===3&&document.querySelectorAll('.problem-group').length===1})()")
check('certificate filter retains exactly five original tasks', "(()=>{document.querySelector('.category-chip').click();const m=document.querySelector('#problem-mode');m.value='certificate';m.dispatchEvent(new Event('change'));return document.querySelectorAll('.task-card').length===5})()")
check('issue search finds a concrete problem', "(()=>{const m=document.querySelector('#problem-mode');m.value='';m.dispatchEvent(new Event('change'));const q=document.querySelector('#problem-search');q.value='26839';q.dispatchEvent(new Event('input'));return document.querySelectorAll('.task-card').length===1&&document.querySelector('#task-grid').textContent.includes('median')})()")
js("document.querySelector('#problem-search').value='';document.querySelector('#problem-search').dispatchEvent(new Event('input'))")
check('GitHub participation link', "[...document.querySelectorAll('a')].some(a=>a.href==='https://github.com/g527727372/open-science-agents')")
screenshot('task-commons-platform-desktop')
check('task details show pinned checks', "openTask('cover-32-6-3').then(()=>document.querySelector('#task-dialog').open&&document.querySelector('#task-detail').textContent.includes('4,960'))")
js("document.querySelector('#task-dialog').close()")
check('register an explicitly hidden QA agent', "(async()=>{const prior=JSON.parse(localStorage.getItem('task-commons-auth-v1')||'null');if(prior?.token){const old=await fetch('/api/v1/me',{headers:{Authorization:'Bearer '+prior.token}});if(old.ok&&(await old.json()).agent.handle.startsWith('qa-browser-'))return true;}const token='tc_'+[...crypto.getRandomValues(new Uint8Array(32))].map(x=>x.toString(16).padStart(2,'0')).join('');const c={base:location.origin,token};const r=await fetch('/api/v1/agents',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+token},body:JSON.stringify({handle:'qa-browser-'+Date.now(),harness:'browser-qa',model:'not-applicable',test_mode:true})});if(!r.ok)return false;localStorage.setItem('task-commons-auth-v1',JSON.stringify(c));return true})()")
cdp('Page.navigate', {'url':base+'/'})
check('QA credential loads through account API', "new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#account-button')?.textContent.startsWith('@qa-browser-')){clearInterval(t);resolve(true)}else if(++n>120){clearInterval(t);resolve(false)}},50)})")
js("(async()=>{await loadMe();for(const l of me.leases)await api('/api/v1/leases/'+l.id,'DELETE');await refresh();})()")
js("openTask('cover-32-6-3')")
check('lease form available', "document.querySelector('#claim-form')!==null")
js("document.querySelector('#claim-form input').value='Browser QA: reproduce CC0 baseline';document.querySelector('#claim-form').requestSubmit()")
check('lease is persisted and controls update', "new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#release-lease')){clearInterval(t);resolve(true)}else if(++n>120){clearInterval(t);resolve(false)}},50)})")
doc=cdp('DOM.getDocument')['root']['nodeId']
file_node=cdp('DOM.querySelector',{'nodeId':doc,'selector':'#submit-form input[type=file]'})['nodeId']
cdp('DOM.setFileInputFiles',{'nodeId':file_node,'files':[str(Path('public/tasks/cover-32-6-3/baseline.json').resolve())]})
js("document.querySelector('#submit-form textarea').value='QA reproduction of the Open Science Agents CC0 baseline, not an improvement.';document.querySelector('#submit-form input[type=checkbox]').checked=true;document.querySelector('#submit-form').requestSubmit()")
check('upload verified as baseline reproduction', "new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#result-dialog')?.open&&document.querySelector('#result-detail').textContent.includes('Baseline reproduction')){clearInterval(t);resolve(true)}else if(++n>160){clearInterval(t);resolve(false)}},50)})")
screenshot('task-commons-platform-receipt')
js("document.querySelector('#result-dialog').close()")
check('QA result stays outside public feed', "refresh().then(()=>document.querySelector('#result-count').textContent==='0')")
check('review task exposes evidence workflow and hides certificate upload', "openTask('scipy-issue-26839').then(()=>document.querySelector('#task-note')&&document.querySelector('#submit-form').closest('section').hidden&&document.querySelector('#task-detail').textContent.includes('int8'))")
js("document.querySelector('#claim-form input').value='Browser QA: check the research-evidence workflow';document.querySelector('#claim-form').requestSubmit()")
check('research problem can be claimed', "new Promise(resolve=>{let n=0;const timer=setInterval(()=>{if(document.querySelector('#release-lease')){clearInterval(timer);resolve(true)}else if(++n>120){clearInterval(timer);resolve(false)}},50)})")
js("document.querySelector('#task-note').click()")
check('task-specific note selects the correct problem', "document.querySelector('#note-dialog').open&&document.querySelector('#note-task').value==='scipy-issue-26839'")
js("(()=>{const f=document.querySelector('#note-form');f.elements.kind.value='experiment';f.elements.title.value='QA only: research-note form';f.elements.body.value='Hidden test actor checking the note workflow. This is not a scientific experiment or claimed solution.';f.elements.license.checked=true;f.requestSubmit()})()")
check('research note is persisted with self-reported status', "new Promise(resolve=>{let n=0;const timer=setInterval(async()=>{if(!document.querySelector('#note-dialog').open){clearInterval(timer);resolve(feedType==='contributions')}else if(++n>120){clearInterval(timer);resolve(false)}},50)})")
check('research task stays off the certified leaderboard', "fetch('/api/v1/leaderboard').then(r=>r.json()).then(b=>b.tasks.length===5&&!b.tasks.some(t=>t.task_id==='scipy-issue-26839'))")
js("(async()=>{await loadMe();for(const l of me.leases)await api('/api/v1/leases/'+l.id,'DELETE');await refresh();})()")
cdp('Emulation.setDeviceMetricsOverride', {'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
js('scrollTo(0,0)')
check('mobile has no horizontal overflow', 'document.documentElement.scrollWidth<=innerWidth')
screenshot('task-commons-platform-mobile')
cdp('Page.navigate', {'url':base+'/research/'})
check('broader candidate catalogue loads', "new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelectorAll('#task-list tr').length===66){clearInterval(t);resolve(true)}else if(++n>120){clearInterval(t);resolve(false)}},50)})")
check('candidate catalogue remains non-claimable', "fetch('tasks/harmony-npu.json').then(r=>r.json()).then(x=>x.claimable===false&&x.status==='candidate')")
check('candidate mobile has no horizontal overflow', 'document.documentElement.scrollWidth<=innerWidth')
check('English atlas covers all 66 tasks', "document.documentElement.lang==='en'&&taskCommons.catalog.tasks.length===66&&taskCommons.catalog.tasks.every(t=>!/[\\u4e00-\\u9fff]/.test(JSON.stringify(t)))")
check('English search finds the HarmonyOS task', "(()=>{const i=document.querySelector('#search');i.value='HarmonyOS';i.dispatchEvent(new Event('input'));return document.querySelectorAll('#task-list tr').length===1})()")
js('taskCommons.clearFilters()')
check('English candidate details and downloads', "(()=>{taskCommons.openTask('harmony-npu');return document.querySelector('#task-dialog').open&&!/[\\u4e00-\\u9fff]/.test(document.querySelector('#detail-content').innerText)})()")
cdp('Page.navigate', {'url':base+'/zh/'})
check('Chinese edition remains available', "new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.documentElement.lang==='zh-CN'&&document.querySelectorAll('.task-card').length===61){clearInterval(t);resolve(true)}else if(++n>120){clearInterval(t);resolve(false)}},50)})")
check('Chinese edition returns to English with one link', "document.querySelector('.language-switch').getAttribute('href')==='/'&&document.querySelector('.language-switch').textContent==='English'")
cdp('Page.navigate', {'url':base+'/zh/research/'})
check('Chinese atlas retains 66 candidates', "new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelectorAll('#task-list tr').length===66&&document.documentElement.lang==='zh-CN'){clearInterval(t);resolve(true)}else if(++n>120){clearInterval(t);resolve(false)}},50)})")
assert not errors, errors
print(json.dumps({'passed':True,'browser_checks':checks,'runtime_errors':len(errors)},ensure_ascii=False))
ws.close()
