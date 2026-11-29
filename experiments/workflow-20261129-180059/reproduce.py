"""Bounded CPU reproduction, not a production fix or novelty claim.

Original investigation script. Extrema scaling is suggested in SciPy issue
26854 by its reporter; related upstream PRs 26868 and 26877 were already open.
The small prototype intentionally supports positive finite vectors and p != 0
only. A separate replay must test the broader task acceptance requirements.
"""
import hashlib
import inspect
import json
import math
from pathlib import Path
import platform
import resource
import time
import warnings
import numpy as np
import scipy
from scipy import stats

CASES = [
    {'id':'large_positive_exponent','x':[1.,2.,4.],'p':600.},
    {'id':'large_positive_values','x':[100.,200.],'p':150.},
    {'id':'large_input_magnitude','x':[1e200,2e200],'p':2.},
    {'id':'negative_exponent_small_values','x':[1e-3,2e-3],'p':-150.},
    {'id':'ordinary_quadratic_control','x':[1.,2.,4.],'p':2.},
    {'id':'ordinary_harmonic_control','x':[1.,2.,4.],'p':-1.},
]
def scaled_power_mean(x,p):
    """Exploratory scalar/vector prototype; does not implement the SciPy API."""
    x=np.asarray(x,dtype=np.float64)
    if x.ndim!=1 or len(x)==0 or np.any(x<=0) or not np.all(np.isfinite(x)) or not math.isfinite(p) or p==0:
        raise ValueError('Prototype supports nonempty positive finite vectors and finite nonzero p only')
    scale=np.max(x) if p>0 else np.min(x)
    with np.errstate(over='ignore',under='ignore'):
        return float(scale*np.mean(np.power(x/scale,p))**(1/p))
def serial(value):
    n=float(value)
    return format(n,'.17g') if math.isfinite(n) else str(n)
def run():
    started=time.perf_counter();rows=[]
    for c in CASES:
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter('always')
            actual=float(stats.pmean(c['x'],c['p']))
        rows.append({**c,'scipy_pmean':serial(actual),'scipy_finite':math.isfinite(actual),'prototype':serial(scaled_power_mean(c['x'],c['p'])),'warnings':[str(w.message) for w in seen]})
    return {'task_id':'scipy-issue-26854','environment':{'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'platform':platform.platform(),'device':'CPU','dtype':'float64'},'source_sha256':hashlib.sha256(inspect.getsource(stats.pmean).encode()).hexdigest(),'rows':rows,'wall_seconds':time.perf_counter()-started,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'scope':'Reproduces reported overflow/underflow and explores a limited prototype. Not a SciPy patch; not a solution to the full acceptance criteria; not new science.'}
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    args.out.write_text(json.dumps(run(),indent=2,allow_nan=False)+'\n')
    print(json.dumps({'saved':str(args.out)}))
