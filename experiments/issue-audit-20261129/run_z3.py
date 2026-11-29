"""Bounded SMT checks and LIA seed controls, using caller-selected executables."""
import pathlib,subprocess,time,json,resource,argparse
D=pathlib.Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--z3',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
def limit():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
def run(args):
 t=time.monotonic();r=subprocess.run([str(a.z3.resolve()),*args],capture_output=True,text=True,timeout=12,preexec_fn=limit)
 return {'args':args,'exit_code':r.returncode,'seconds':time.monotonic()-t,'stdout':r.stdout,'stderr':r.stderr}
results=[run(['-T:8',str(p)])for p in sorted(D.glob('z3-*.smt2'))]
seeds=[]
for dio in [True,False]:
 for seed in range(30):seeds.append({'seed':seed,'dio':dio,**run(['-T:2',*([]if dio else ['lp.dio=false']),f'smt.random_seed={seed}',str(D/'z3-11843-0.smt2')])})
a.output.write_text(json.dumps({'version':subprocess.check_output([str(a.z3.resolve()),'-version'],text=True),'runs':results,'seeds':seeds},indent=2)+'\n')
print(json.dumps({'cases':len(results),'seed_cases':len(seeds),'seed_sat':sum(x['stdout']=='sat\n'for x in seeds)}))
