"""Replay bounded probes. Observing a defect is evidence, not an upstream repair."""
import os,subprocess,json,pathlib,time,resource,argparse,concurrent.futures,sys
D=pathlib.Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--python',default=sys.executable);p.add_argument('--case',action='append');p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
a.output.mkdir(exist_ok=False,parents=True)
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
names=a.case or ['scipy-26737','scipy-26854','scipy-26839','scipy-26860','lomb-1000-300','lomb-2000-600','qc-1069','qc-1070','qc-1071','astropy-20965','astropy-20897','astropy-20919-finite','astropy-20919-nan','xarray-11946','xarray-11777','pvlib-2935','pvlib-1409','geoarrow-73','geoarrow-65','skimage-8433','watershed-128','colmap-5077','lerobot-5553']
def limit():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3));resource.setrlimit(resource.RLIMIT_CPU,(25,25))
def run(n):
 t=time.monotonic()
 try:
  r=subprocess.run([a.python,str(D/'probe.py'),n,str(D/'source')],env=env,capture_output=True,text=True,timeout=35,preexec_fn=limit)
  d={'case':n,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'seconds':time.monotonic()-t}
 except subprocess.TimeoutExpired as e:d={'case':n,'timeout_seconds':35,'stdout':str(e.stdout),'stderr':str(e.stderr)}
 (a.output/(n+'.result.json')).write_text(json.dumps(d,indent=2));return {'case':n,'exit_code':d.get('exit_code'),'timeout':d.get('timeout_seconds')}
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 for result in pool.map(run,names):print(json.dumps(result),flush=True)
