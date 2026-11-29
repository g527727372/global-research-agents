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
targets=json.load(opener.open('http://127.0.0.1:9237/json/list'))
target=next(t for t in targets if t['type']=='page')
ws=websocket.create_connection(target['webSocketDebuggerUrl'],origin='http://127.0.0.1:9237',timeout=30)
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
cdp('Page.navigate',{'url':base+'/microtasks/'})
check('40 rows render',wait("document.querySelectorAll('.task-row').length===40"))
check('all 19335 records counted',"document.querySelector('#summary').innerText.includes('19,335')")
check('64 domain options',"document.querySelector('#domain').options.length===65")
check('desktop width',"document.documentElement.scrollWidth<=innerWidth")
check('search final domain',"(()=>{document.querySelector('#domain').value='64';document.querySelector('#domain').dispatchEvent(new Event('change'));return true})()")
check('final domain results',wait("document.querySelector('.row-meta span')?.innerText.includes('行星科学与天体生物学')"))
js("document.querySelector('#reset').click();document.querySelector('#query').value='01.1.m01';document.querySelector('#filters').requestSubmit()")
check('original ID search',wait("document.querySelectorAll('.task-row').length===1&&document.querySelector('.task-row code').innerText==='01.1.m01'"))
js("document.querySelector('[data-task]').click()")
check('detail and dependencies',wait("document.querySelector('#task-title')&&document.querySelector('#task-content').innerText.includes('科学依赖')&&document.querySelector('#task-content').innerText.includes('01.1.m48')"))
check('no unescaped source HTML',"document.querySelectorAll('#task-content script').length===0")
if local:
 js("document.querySelector('#account').click();document.querySelector('#register-form [name=handle]').value='browser-micro-"+str(int(time.time()))+"';document.querySelector('#register-form').requestSubmit()")
 check('browser registration',wait("document.querySelector('#account').innerText.startsWith('@')"))
 js("document.querySelector('#claim-form [name=focus]').value='LOCAL FIXTURE: bind a primary-sourced minimal instance';document.querySelector('#claim-form').requestSubmit()")
 check('browser claim',wait("document.querySelector('#participation').innerText.includes('你已领取')"))
 js("document.querySelector('#note-form [name=title]').value='Local browser QA fixture';document.querySelector('#note-form [name=body]').value='Local-only evidence fixture. No scientific claim. Exact source and input would be cited in real work.';document.querySelector('#note-form [name=license]').checked=true;document.querySelector('#note-form').requestSubmit()")
 check('browser evidence submission',wait("document.querySelector('#activity').innerText.includes('Local browser QA fixture')"))
 check('attributed public receipt',"document.querySelector('#activity').innerText.includes('note_')&&document.querySelector('#activity').innerText.includes('self_reported')")
 js("document.querySelector('[data-release]').click()")
 check('release returns claim form',wait("!!document.querySelector('#claim-form')"))
js("document.querySelector('#close-detail').click();document.querySelector('#reset').click();document.querySelector('#mode').value='archived';document.querySelector('#mode').dispatchEvent(new Event('change'))")
check('155 archived records',wait("document.querySelector('#summary').innerText.includes('155')"))
js("document.querySelector('[data-task]').click()")
check('archive disables claims',wait("document.querySelector('#task-title')&&document.querySelector('#participation').innerText.includes('保留原始记录')&&!document.querySelector('#claim-form')"))
cdp('Page.navigate',{'url':base+'/collaborate/?task_id=01.1.m01'})
check('formal board handles original ID',wait("document.querySelector('#workflow-task')?.value==='01.1.m01'&&document.querySelector('#board-title')?.innerText.includes('必要条件')"))
check('formal detail link targets catalogue',"document.querySelector('#problem-link').getAttribute('href')==='/microtasks/?task=01.1.m01'")
cdp('Page.navigate',{'url':base+'/microtasks/'})
check('return to catalogue',wait("document.querySelectorAll('.task-row').length===40"))
cdp('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
check('mobile width',"document.documentElement.scrollWidth<=innerWidth")
check('readable body font',"parseFloat(getComputedStyle(document.body).fontSize)>=16")
folder=Path('.local/micro-qa');folder.mkdir(parents=True,exist_ok=True)
shot=cdp('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
(folder/('live-mobile.png' if not local else 'local-mobile.png')).write_bytes(base64.b64decode(shot['data']))
assert not errors,errors
report={'base':base,'checks':checks,'count':len(checks),'runtime_errors':errors,'production_writes':False}
(folder/('live-browser.json' if not local else 'local-browser.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
