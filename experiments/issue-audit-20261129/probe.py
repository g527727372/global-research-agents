"""Bounded, independent resolution probes; evidence only, not upstream patches."""
import sys,json,io,math,time,importlib.metadata as md,resource,pathlib,ast
import numpy as np
name=sys.argv[1]
def emit(x):print(json.dumps(x,default=lambda x:x.tolist() if hasattr(x,'tolist') else str(x)),flush=True)
if name=='scipy-26737':
 from scipy.stats import exponnorm
 x=np.array([-10.,1.]);emit({'x':x,'K':1e20,'cdf':exponnorm.cdf(x,1e20),'expected_sign':'strictly positive; negative CDF invalid'})
elif name=='scipy-26854':
 from scipy.stats import pmean
 cases=[([1.,2.,4.],600),([100.,200.],150),([1e200,2e200],2),([1e-3,2e-3],-150)]
 emit([{'input':a,'p':p,'actual':pmean(a,p),'scaled_reference':(max(a) if p>0 else min(a))*np.mean((np.array(a)/(max(a) if p>0 else min(a)))**p)**(1/p)} for a,p in cases])
elif name=='scipy-26839':
 from scipy.stats import binned_statistic
 emit({'int8':binned_statistic([0.,1.],np.array([100,100],dtype=np.int8),statistic='median',bins=1).statistic,'float_control':binned_statistic([0.,1.],np.array([100.,100.]),statistic='median',bins=1).statistic,'expected':[100.]})
elif name=='scipy-26860':
 from scipy.optimize import nnls
 emit([{'x':(r:=nnls(np.zeros((0,3)),np.zeros(0)))[0],'rnorm':r[1]} for _ in range(4)])
elif name.startswith('lomb-'):
 import tracemalloc
 from scipy.signal import lombscargle
 n,m=map(int,name.split('-')[1:]);x=np.random.default_rng(7).uniform(0,10*np.pi,n);y=np.cos(x);f=np.linspace(.25,10,m);tracemalloc.start();t=time.monotonic();v=lombscargle(x,y,f);peak=tracemalloc.get_traced_memory()[1];emit({'n':n,'m':m,'traced_peak_bytes':peak,'seconds':time.monotonic()-t,'finite':bool(np.all(np.isfinite(v))),'shape':v.shape})
elif name.startswith('qc-'):
 from qcportal.neb.record_models import NEBKeywords
 from qcportal.torsiondrive.record_models import TorsiondriveKeywords
 from qcportal.gridoptimization.record_models import ScanDimension
 cases={'qc-1069':(NEBKeywords,[{},dict(spring_constant=float('nan')),dict(maximum_force=-1),dict(average_force=float('inf')),dict(maximum_cycle=-1),dict(epsilon=float('nan'))]),'qc-1070':(TorsiondriveKeywords,[dict(dihedrals=[(0,1,2,3)],grid_spacing=[15]),dict(dihedrals=[(0,1,2,3)],grid_spacing=[0]),dict(dihedrals=[(0,1,2,3)],grid_spacing=[-15]),dict(dihedrals=[(0,1,2,2)],grid_spacing=[15])]),'qc-1071':(ScanDimension,[dict(type='distance',indices=[0,1],steps=[1,2],step_type='absolute'),dict(type='distance',indices=[0,1],steps=[],step_type='absolute'),dict(type='distance',indices=[0,0],steps=[1,2],step_type='absolute'),dict(type='distance',indices=[-1,1],steps=[1,2],step_type='absolute')])}
 cls,cs=cases[name];out=[]
 for c in cs:
  try:obj=cls(**c);out.append({'input':c,'accepted':True,'model':obj.model_dump()})
  except Exception as e:out.append({'input':c,'accepted':False,'error':type(e).__name__+': '+str(e)[:300]})
 emit(out)
elif name=='astropy-20965':
 from astropy import units as u
 from astropy.units import imperial as imp
 emit({'lbf_N':imp.lbf.to(u.N),'exact_lbf_N':.45359237*9.80665,'hp_W':imp.hp.to(u.W),'exact_mechanical_hp_W':550*.3048*.45359237*9.80665})
elif name=='astropy-20897':
 from astropy.io.votable import parse
 xml=b'<VOTABLE version="1.4" xmlns="http://www.ivoa.net/xml/VOTable/v1.3"><RESOURCE><TABLE><FIELD name="c" datatype="double" arraysize="*"/><DATA><TABLEDATA><TR><TD>1.5 2.5 3.5</TD></TR></TABLEDATA></DATA></TABLE></RESOURCE></VOTABLE>'
 out={}
 for fmt in ['tabledata','binary','binary2']:
  v=parse(io.BytesIO(xml));v.get_first_table().array['c'][0][1]=np.ma.masked;b=io.BytesIO();v.to_xml(b,tabledata_format=fmt);b.seek(0);a=parse(b).get_first_table().array['c'][0];out[fmt]={'values':a.data,'mask':np.ma.getmaskarray(a)}
 emit(out)
elif name.startswith('astropy-20919'):
 from astropy.io import fits
 from astropy.wcs import WCS
 from astropy.utils.data import get_pkg_data_filename
 f=get_pkg_data_filename('data/tab-time-last-axis.fits',package='astropy.wcs.tests')
 with fits.open(f) as h:w=WCS(h[0].header,h)
 x=[[1,1,np.nan if name.endswith('nan') else 1]];emit({'before_native_call':x});emit({'result':w.wcs_pix2world(x,0)})
elif name=='xarray-11946':
 import pandas as pd,xarray as xr
 src=pd.date_range('2000-01-01',periods=10,freq='6h').as_unit('us');dst=pd.date_range('2000-01-01 03:00',periods=3,freq='12h').as_unit('ns');a=xr.DataArray(np.arange(10.),dims=['time'],coords={'time':src});emit({'source_dtype':str(a.time.dtype),'target_dtype':str(dst.dtype),'mixed':a.interp(time=dst).values,'extrapolated':a.interp(time=dst,kwargs={'fill_value':'extrapolate'}).values,'same_unit_control':a.assign_coords(time=src.as_unit('ns')).interp(time=dst).values,'expected':[.5,2.5,4.5]})
elif name=='xarray-11777':
 import xarray as xr
 a=xr.DataArray([1,2],attrs={'calibration':{'coeffs':np.array([1,2])}});b=xr.DataArray([1,2],attrs={'calibration':{'coeffs':np.array([1,2])}})
 try:emit({'identical':a.identical(b)})
 except Exception as e:emit({'error':type(e).__name__,'message':str(e)})
elif name=='pvlib-2935':
 import pandas as pd,pvlib,pvlib.tools,pvlib.soiling
 times=pd.date_range('2026-03-07','2026-03-10',freq='1min',tz='America/Vancouver',inclusive='left');out={}
 for k,fun in [('released_dst',lambda:pvlib.tools._get_sample_intervals(times,10)),('released_kimber',lambda:pvlib.soiling.kimber(pd.Series(0.,index=pd.date_range('2026-01-01',periods=720,freq='h'))))]:
  try:r=fun();out[k]={'success':True,'size':len(r)}
  except Exception as e:out[k]={'error':type(e).__name__,'message':str(e)}
 # Execute the exact current-HEAD pure Python helper, without importing the whole repository.
 path=pathlib.Path(sys.argv[2])/'pvlib__pvlib-python/pvlib/tools.py';tree=ast.parse(path.read_text());nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ['_get_sample_intervals','_pandas_infer_freq_BaseOffset_transition_handler']];from packaging.version import Version;env={'np':np,'pd':pd,'Version':Version};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env)
 for k,idx in [('head_dst',times),('head_utc_control',times.tz_convert('UTC'))]:
  try:out[k]={'success':True,'result':env['_get_sample_intervals'](idx,10)}
  except Exception as e:out[k]={'error':type(e).__name__,'message':str(e)}
 emit(out)
elif name=='pvlib-1409':
 import pandas as pd,pvlib.modelchain
 # Actual ModelChain method; stub only the caller-owned system/results protocol.
 from types import SimpleNamespace
 class System:
  num_arrays=1
  def calcparams_desoto(self,effective_irradiance,cell_temperature,**kwargs):return ((np.array([5.,np.nan,5.]),np.full(3,1e-9),np.full(3,.1),np.full(3,100.),np.ones(3)),)
  def singlediode(self,*args,**kwargs):
   import pvlib.pvsystem
   return pvlib.pvsystem.singlediode(*args,**kwargs)
  def scale_voltage_current_power(self,x,**kwargs):return x
 s=SimpleNamespace(system=System(),results=SimpleNamespace(effective_irradiance=pd.Series([1000.,np.nan,1000.]),cell_temperature=pd.Series([25.,25.,25.])))
 pvlib.modelchain.ModelChain._singlediode(s,s.system.calcparams_desoto);emit({'dc':s.results.dc.to_dict(orient='list'),'input_missing_index':1})
elif name=='geoarrow-73':
 from geoarrow.types import crs,TypeSpec
 x=crs.create('4326');metadata=x.__geoarrow_crs_json_values__();out={'valid_string_input':'4326','serialized':metadata,'serialized_value_type':type(metadata['crs']).__name__}
 try:crs.create(metadata['crs']);out['roundtrip']='accepted'
 except Exception as e:out['roundtrip_error']=str(e)
 emit(out)
elif name=='geoarrow-65':
 import geoarrow.pyarrow as ga
 from geoarrow.pyarrow import io as gio
 import pyarrow as pa,tempfile
 b=ga.box(ga.array(['POINT (0 1)','POINT (2 3)']));out={'input_type':str(b.type)}
 for k,f in [('as_geoarrow',lambda:ga.as_geoarrow(b)),('write_geoparquet',lambda:gio.write_geoparquet_table(pa.table({'geometry':b}),io.BytesIO()))]:
  try:r=f();out[k]={'success':True,'type':str(getattr(r,'type',None))}
  except Exception as e:out[k]={'error':type(e).__name__,'message':str(e)}
 emit(out)
elif name=='skimage-8433':
 from skimage.restoration import denoise_bilateral
 a=np.zeros((41,41));a[:,20]=1;out={}
 for k,img,axis in [('vertical',a,0),('horizontal',a.T,1)]:
  p=denoise_bilateral(img,sigma_spatial=1,sigma_color=1e6,win_size=7,mode='edge').mean(axis=axis);out[k+'_centroid_shift_px']=float(np.dot(np.arange(41),p)/p.sum()-20)
 emit(out)
elif name.startswith('watershed-'):
 from scipy import ndimage as ndi
 from skimage.segmentation import watershed
 n=int(name.split('-')[1]);a=ndi.gaussian_filter(np.random.default_rng(1).random((n,n)),4);m,_=ndi.label(a<np.percentile(a,2));out={}
 for line in [False,True]:
  t=time.perf_counter();r=watershed(a,m,connectivity=2,watershed_line=line);out[str(line)]={'seconds':time.perf_counter()-t,'maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'shape':r.shape};emit(out)
elif name=='colmap-5077':
 import pycolmap
 cam=pycolmap.Camera(model='SIMPLE_RADIAL_FISHEYE',width=1200,height=1200,params=[300.,600.,600.,0.]);out=[]
 for angle in [85.,90.,95.]:
  pix=np.array([600+300*math.radians(angle),600]);r=cam.cam_from_img(pix);out.append({'angle_deg':angle,'pixel':pix,'cam_from_img':r,'returned_angle_deg':math.degrees(math.atan(np.linalg.norm(r))) if r is not None else None})
 emit(out)
elif name=='lerobot-5553':
 import types,importlib
 root=pathlib.Path(sys.argv[2])/'huggingface__lerobot/src/lerobot'
 for pkg,path in [('lerobot',root),('lerobot.transport',root/'transport'),('lerobot.transport.protocol',root/'transport/protocol'),('lerobot.utils',root/'utils')]:
  m=types.ModuleType(pkg);m.__path__=[str(path)];sys.modules[pkg]=m
 stub=types.ModuleType('lerobot.utils.import_utils');stub._msgpack_available=True;stub.require_package=lambda *args:None;sys.modules[stub.__name__]=stub
 from lerobot.transport.protocol.codec import encode_message,decode_message
 from lerobot.transport.protocol.envelope import Envelope,MessageType
 out=[]
 for x in [True,np.bool_(True),np.int64(1)]:
  try:b=encode_message(Envelope(MessageType.ACTION,'instance','session',4,'request',{'ready':x}));out.append({'input_type':type(x).__name__,'encoded_bytes':len(b),'success':True})
  except Exception as e:out.append({'input_type':type(x).__name__,'error':type(e).__name__,'message':str(e)})
 emit(out)
else:raise ValueError(name)
