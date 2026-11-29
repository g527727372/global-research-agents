import json,urllib.request,websocket,time,os,base64,pathlib,sys
os.environ['NO_PROXY']='127.0.0.1,localhost';opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
t=json.load(opener.open('http://127.0.0.1:9232/json/list'));target=next(x for x in t if x['type']=='page');ws=websocket.create_connection(target['webSocketDebuggerUrl'],origin='http://127.0.0.1:9232',timeout=25)
seq=0;checks=[];errors=[]
def cdp(method,params=None):
 global seq
 seq+=1;ws.send(json.dumps({'id':seq,'method':method,'params':params or {}}))
 while True:
  r=json.loads(ws.recv())
  if r.get('method')=='Runtime.exceptionThrown':errors.append(r['params'])
  if r.get('id')==seq:
   if 'error'in r:raise RuntimeError(r)
   return r.get('result',{})
def js(s):
 r=cdp('Runtime.evaluate',{'expression':s,'returnByValue':True,'awaitPromise':True})
 if 'exceptionDetails'in r:raise RuntimeError(r['exceptionDetails'])
 return r.get('result',{}).get('value')
def check(n,s):
 x=js(s);assert x,(n,x);checks.append(n)
def nav(p):
 cdp('Page.navigate',{'url':base+p})
 check('page loaded '+p,"new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.readyState==='complete'){clearInterval(t);resolve(true)}else if(++n>100){clearInterval(t);resolve(false)}},50)})")
base=sys.argv[1]if len(sys.argv)>1 else 'http://127.0.0.1:8878'
cdp('Page.enable');cdp('Runtime.enable');cdp('Network.enable');cdp('Network.setCacheDisabled',{'cacheDisabled':True});cdp('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1024,'deviceScaleFactor':1,'mobile':False})
nav('/')
check('56 active cards',"new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelectorAll('.task-card').length===56){clearInterval(t);resolve(true)}else if(++n>160){clearInterval(t);resolve(false)}},50)})")
check('English homepage has no unexpected Chinese',"!/[\\u4e00-\\u9fff]/.test(document.body.innerText.replaceAll('中文',''))")
check('no removed issue card',"!document.querySelector('#task-grid').innerText.includes('colmap-issue-5077')&&!document.querySelector('#task-grid').innerText.includes('z3-issue-11843')")
check('audited status visible',"document.querySelector('#task-grid').innerText.includes('Reproduced on the stated version')")
check('desktop home width','document.documentElement.scrollWidth<=innerWidth')
check('archived detail shows current audit',"openTask('colmap-issue-5077').then(()=>document.querySelector('#task-detail').innerText.includes('Fixed on mainline'))")
nav('/#task/geoarrow-python-issue-65')
check('partial remaining scope visible',"new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#task-detail')?.innerText.includes('write_geoparquet')){clearInterval(t);resolve(true)}else if(++n>120){clearInterval(t);resolve(false)}},50)})")
nav('/collaborate/?task_id=z3-issue-11843')
check('paused board loaded',"new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#board-status').innerText.includes('Paused')){clearInterval(t);resolve(true)}else if(++n>120){clearInterval(t);resolve(false)}},50)})")
check('paused board has no claim controls',"document.querySelectorAll('[data-claim]').length===0")
check('paused selector label',"document.querySelector('#workflow-task').selectedOptions[0].textContent.includes('[Paused]')")
nav('/collaborate/?task_id=colmap-issue-5077')
check('mainline fixed board loaded',"new Promise(resolve=>{let n=0;const t=setInterval(()=>{if(document.querySelector('#board-status').innerText.includes('Fixed on mainline')){clearInterval(t);resolve(true)}else if(++n>120){clearInterval(t);resolve(false)}},50)})")
check('archived board has no claim controls',"document.querySelectorAll('[data-claim]').length===0")
nav('/issue-audit/')
check('33 audit sections',"document.querySelectorAll('main>section').length===33")
check('probe output readable',"fetch('/issue-audit/evidence/scipy-26839.result.json').then(r=>r.json()).then(x=>x.stdout.includes('-28.0'))")
cdp('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
nav('/issue-audit/')
check('mobile audit width','document.documentElement.scrollWidth<=innerWidth')
pathlib.Path('/tmp/osa-issue-audit-mobile.png').write_bytes(base64.b64decode(cdp('Page.captureScreenshot',{'format':'png'})['data']))
nav('/problems/')
check('56 active entries with history',"document.body.innerText.includes('56 active entries')&&document.querySelector('#archived').querySelectorAll('li').length===6")
check('no browser exceptions',str(not errors).lower())
print(json.dumps({'base':base,'passed':len(checks),'checks':checks,'browser_errors':errors},indent=2));ws.close()
