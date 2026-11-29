"""Separate-process high-precision replay; same operator, not independent peer review."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import time
import mpmath as mp
import numpy as np
from scipy import stats
from reproduce import CASES, scaled_power_mean

mp.mp.dps=120
def reference(xs,p,weights=None):
    a=[mp.mpf(str(x)) for x in xs];p=mp.mpf(str(p));w=[mp.mpf(str(x)) for x in weights] if weights is not None else [mp.mpf(1)]*len(a)
    selected=[(x,v) for x,v in zip(a,w) if v>0]
    if p<=0 and any(x==0 for x,v in selected):return mp.mpf(0)
    if p==0:return mp.exp(mp.fsum(v*mp.log(x) for x,v in selected)/mp.fsum(w))
    return (mp.fsum(v*mp.power(x,p) for x,v in selected)/mp.fsum(w))**(1/p)
def relative(actual,expected):
    return float(abs((mp.mpf(str(actual))-expected)/expected)) if expected else float(abs(actual))
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--proposer',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    start=time.perf_counter();proposal=json.loads(args.proposer.read_text());checks=[]
    for c,row in zip(CASES,proposal['rows']):
        ref=reference(c['x'],c['p']);replayed=scaled_power_mean(c['x'],c['p']);error=relative(replayed,ref)
        checks.append({'id':c['id'],'reference':mp.nstr(ref,45),'prototype_relative_error':error,'within_1e-11':error<=1e-11,'replayed_matches_proposer':str(float(row['prototype']))==str(replayed)})
    rng=random.Random(20261129);grid=[]
    for index in range(20):
        xs=[10**rng.uniform(-200,200) for _ in range(5)]
        for p in [-600.,-150.,-2.,-1.,-.5,.5,1.,2.,150.,600.]:
            ref=reference(xs,p);err=relative(scaled_power_mean(xs,p),ref)
            grid.append({'case':index,'p':p,'relative_error':err,'within_1e-11':err<=1e-11})
    # An explicit numerical counterexample to treating the four examples as full acceptance.
    near_x=[1.,2.,4.];near_p=1e-12;near_ref=reference(near_x,near_p);near_val=scaled_power_mean(near_x,near_p);near_error=relative(near_val,near_ref)
    gaps=[]
    for label,fn in [('zero input with negative p',lambda:scaled_power_mean([0.,1.,2.],-2.)),('weights argument',lambda:scaled_power_mean([1.,2.,4.],2.,weights=[1.,2.,3.])),('axis argument',lambda:scaled_power_mean([[1.,2.],[4.,8.]],2.,axis=1)),('p=0 geometric mean',lambda:scaled_power_mean([1.,2.,4.],0.))]:
        try:fn();gaps.append({'requirement':label,'unsupported':False})
        except (TypeError,ValueError) as e:gaps.append({'requirement':label,'unsupported':True,'reason':str(e)})
    # The upstream implementation supports weights/axis; record controls separately.
    with np.errstate(over='ignore',invalid='ignore'):
        controls={'weighted_quadratic':float(stats.pmean([1.,2.,4.],2,weights=[1.,2.,3.])),'axis_quadratic':stats.pmean([[1.,2.],[4.,8.]],2,axis=1).tolist()}
    report={'task_id':'scipy-issue-26854','reference':'mpmath direct definition, 120 decimal digits; different method from float64 extrema scaling','mpmath':mp.__version__,'seed':20261129,'primary_cases':checks,'random_grid':{'cases':len(grid),'passed':sum(v['within_1e-11'] for v in grid),'maximum_relative_error':max(v['relative_error'] for v in grid)},'near_zero_counterexample':{'x':near_x,'p':near_p,'reference':mp.nstr(near_ref,45),'prototype':near_val,'relative_error':near_error,'within_1e-11':near_error<=1e-11},'unsupported_acceptance_requirements':gaps,'upstream_api_controls':controls,'proposer_artifact_sha256':hashlib.sha256(args.proposer.read_bytes()).hexdigest(),'wall_seconds':time.perf_counter()-start,'verdict':'partial_reproduction_only; prototype_not_ready; keep_task_open','review_independence':'Separate process/reference implementation, same Codex operator. This is workflow validation, not an independent external review.'}
    args.out.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:report[k] for k in ['random_grid','near_zero_counterexample','verdict','wall_seconds']}))
if __name__=='__main__':main()
