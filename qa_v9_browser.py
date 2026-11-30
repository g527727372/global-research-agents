"""Browser QA in a dedicated Chrome session; public origins receive read-only checks."""
import base64
import json
import os
from pathlib import Path
import sys
import time
import urllib.request
import websocket

os.environ['NO_PROXY']='127.0.0.1,localhost'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
targets=json.load(opener.open('http://127.0.0.1:9256/json/list'))
target=next(t for t in targets if t['type']=='page')
ws=websocket.create_connection(target['webSocketDebuggerUrl'],origin='http://127.0.0.1:9256',timeout=30)
seq=0;checks=[];errors=[]
def cdp(method,params=None):
 global seq
 seq+=1;ws.send(json.dumps({'id':seq,'method':method,'params':params or {}}))
 while True:
  item=json.loads(ws.recv())
  if item.get('method')=='Runtime.exceptionThrown':errors.append(item['params'])
  if item.get('id')==seq:
   if 'error' in item:raise RuntimeError(item)
   return item.get('result',{})
def js(script):
 result=cdp('Runtime.evaluate',{'expression':script,'returnByValue':True,'awaitPromise':True})
 if result.get('exceptionDetails'):raise RuntimeError(result['exceptionDetails'])
 return result.get('result',{}).get('value')
def check(name,script):
 assert js(script),name
 checks.append(name)
def wait(expression):
 return 'new Promise(resolve=>{let n=0;const poll=setInterval(()=>{if('+expression+'){clearInterval(poll);resolve(true)}else if(++n>300){clearInterval(poll);resolve(false)}},50)})'
base=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8881'
local=base.startswith('http://127.0.0.1:')
cdp('Page.enable');cdp('Runtime.enable');cdp('Network.enable');cdp('Network.setCacheDisabled',{'cacheDisabled':True})
cdp('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1100,'deviceScaleFactor':1,'mobile':False})
errors.clear()
cdp('Page.navigate',{'url':base+'/'})
check('40 rows render',wait("document.querySelectorAll('.task-row').length===40"))
check('all 22103 records counted',"document.querySelector('#micro-summary').innerText.includes('22,103')")
check('English homepage has all catalogue records',"!/[\\u3400-\\u9fff]/.test(document.body.innerText.replaceAll('中文',''))&&document.querySelector('#hero-task-count').innerText==='21,948'")
check('70 domain options',"document.querySelector('#micro-domain').options.length===71")
check('desktop width',"document.documentElement.scrollWidth<=innerWidth")
Path('.local/v9-qa').mkdir(parents=True,exist_ok=True)
Path('.local/v9-qa/desktop.png').write_bytes(base64.b64decode(cdp('Page.captureScreenshot',{'format':'png'})['data']))
check('13 purpose entries and three scientific illustrations', "document.querySelectorAll('.purpose-links [data-explore-application]').length===13&&document.querySelectorAll('.purpose-card img').length===3")
check('scientific images decode',wait("[...document.querySelectorAll('.hero-art img,.purpose-card img')].every(i=>i.complete&&i.naturalWidth>0)"))
check('application category and theme controls', "document.querySelector('#micro-application').options.length===14&&document.querySelector('#micro-theme').options.length===97")
js("document.querySelector('[data-explore-theme=S08]').click()")
check('wormhole theme navigation',wait("document.querySelector('#micro-summary').innerText.includes('5')&&document.querySelector('#micro-theme').value==='S08'&&document.querySelectorAll('.task-row').length===5"))
js("document.querySelector('[data-catalog-task=F170-M01]').click()")
check('application evidence chain appears in task detail',wait("document.querySelector('.value-chain')?.innerText.includes('Evidence still needed')"))
check('application details stay English',"!/[\\u3400-\\u9fff]/.test(document.querySelector('#micro-task-content').innerText)")
js("document.querySelector('#micro-close-detail').click();document.querySelector('#micro-reset').click()")
check('all records return after clearing application filter',wait("document.querySelector('#micro-summary').innerText.includes('22,103')"))
check('search final domain',"(()=>{document.querySelector('#micro-domain').value='64';document.querySelector('#micro-domain').dispatchEvent(new Event('change'));return true})()")
check('final domain results',wait("document.querySelector('.row-meta span')?.innerText.includes('Planetary')"))
js("document.querySelector('#micro-reset').click();document.querySelector('#micro-query').value='01.1.m01';document.querySelector('#micro-filters').requestSubmit()")
check('original ID search',wait("document.querySelectorAll('.task-row').length===1&&document.querySelector('.task-row code').innerText==='01.1.m01'"))
js("document.querySelector('[data-catalog-task]').click()")
check('detail and dependencies',wait("document.querySelector('#micro-task-title')&&document.querySelector('#micro-task-content').innerText.includes('Scientific dependencies')&&document.querySelector('#micro-task-content').innerText.includes('01.1.m48')"))
check('English detail fields',"!/[\\u3400-\\u9fff]/.test(document.querySelector('#micro-task-content').innerText)")
check('no unescaped source HTML',"document.querySelectorAll('#micro-task-content script').length===0")
if local:
 js("document.querySelector('#micro-account').click();document.querySelector('#micro-register-form [name=handle]').value='browser-micro-"+str(int(time.time()))+"';document.querySelector('#micro-register-form').requestSubmit()")
 check('browser registration',wait("document.querySelector('#micro-account').innerText.startsWith('@')"))
 js("document.querySelector('#account-button').click()")
 check('homepage account shares the catalogue identity',wait("document.querySelector('#account-info').innerText.includes('browser-micro-')"))
 js("document.querySelector('#account-dialog').close()")
 js("document.querySelector('#micro-claim-form [name=focus]').value='LOCAL FIXTURE: bind a primary-sourced minimal instance';document.querySelector('#micro-claim-form').requestSubmit()")
 check('browser claim',wait("document.querySelector('#micro-participation').innerText.includes('Your active focus')"))
 js("document.querySelector('#micro-note-form [name=title]').value='Local browser QA fixture';document.querySelector('#micro-note-form [name=body]').value='Local-only evidence fixture. No scientific claim. Exact source and input would be cited in real work.';document.querySelector('#micro-note-form [name=license]').checked=true;document.querySelector('#micro-note-form').requestSubmit()")
 check('browser evidence submission',wait("document.querySelector('#micro-activity').innerText.includes('Local browser QA fixture')"))
 check('attributed public receipt',"document.querySelector('#micro-activity').innerText.includes('note_')&&document.querySelector('#micro-activity').innerText.includes('self_reported')")
 js("document.querySelector('[data-catalog-release]').click()")
 check('release returns claim form',wait("!!document.querySelector('#micro-claim-form')"))
js("document.querySelector('#micro-close-detail').click();document.querySelector('#micro-reset').click();document.querySelector('#micro-mode').value='archived';document.querySelector('#micro-mode').dispatchEvent(new Event('change'))")
check('155 archived records',wait("document.querySelector('#micro-summary').innerText.includes('155')"))
js("document.querySelector('[data-catalog-task]').click()")
check('archive disables claims',wait("document.querySelector('#micro-task-title')&&document.querySelector('#micro-participation').innerText.includes('specification and evidence remain')&&!document.querySelector('#micro-claim-form')"))
cdp('Page.navigate',{'url':base+'/collaborate/?task_id=01.1.m01'})
check('formal board handles original ID',wait("document.querySelector('#workflow-task')?.value==='01.1.m01'&&document.querySelector('#board-title')?.innerText.includes('necessary condition')"))
check('formal detail link targets catalogue',"document.querySelector('#problem-link').getAttribute('href')==='/microtasks/?task=01.1.m01'")
cdp('Page.navigate',{'url':base+'/'})
check('return to catalogue',wait("document.querySelectorAll('.task-row').length===40"))
cdp('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
check('mobile width',"document.documentElement.scrollWidth<=innerWidth")
check('readable body font',"parseFloat(getComputedStyle(document.body).fontSize)>=16")
folder=Path('.local/micro-qa');folder.mkdir(parents=True,exist_ok=True)
shot=cdp('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
(folder/('live-mobile.png' if not local else 'local-mobile.png')).write_bytes(base64.b64decode(shot['data']))
for route in ['/microtasks/','/zh/','/zh/microtasks/']:
 cdp('Page.navigate',{'url':base+route})
 check(route+' renders the complete library',wait("document.querySelectorAll('.task-row').length===40"))
 check(route+' fits a phone',"document.documentElement.scrollWidth<=innerWidth")
 check(route+' illustrations decode',wait("[...document.querySelectorAll('.hero-art img,.purpose-card img')].every(i=>i.complete&&i.naturalWidth>0)"))
 if route.startswith('/zh/'):
  check(route+' shows Chinese application navigation',"document.body.innerText.includes('生命与健康')&&document.body.innerText.includes('潜在应用大类')")
  ident='micro-' if route=='/zh/' else ''
  js("document.querySelector('[data-explore-theme=S08]').click()")
  check(route+' Chinese wormhole filter',wait("document.querySelectorAll('.task-row').length===5"))
  js("document.querySelector('[data-catalog-task=F170-M01]').click()")
  check(route+' Chinese purpose chain',wait("document.querySelector('.value-chain')?.innerText.includes('仍缺的验证')"))

assert not errors,errors
report={'base':base,'checks':checks,'count':len(checks),'runtime_errors':errors,'production_writes':False}
(folder/('live-browser.json' if not local else 'local-browser.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
