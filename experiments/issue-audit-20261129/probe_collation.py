import torch,ast,pathlib,json
D=pathlib.Path(__file__).resolve().parent
p=D/'source/huggingface__lerobot/src/lerobot/utils/collate.py';tree=ast.parse(p.read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='lerobot_collate_fn')
from torch.utils.data._utils.collate import default_collate
from typing import Any
ns={'default_collate':default_collate,'_PYTHON_LIST_KEYS':{'language_events'},'LANGUAGE_COLUMNS':{'language_events'},'Any':Any}
exec(compile(ast.Module(body=[fn],type_ignores=[]),str(p),'exec'),ns)
a={'index':torch.tensor(0),'language_events':[]};b={'index':torch.tensor(1),'language_events':[],'action':torch.zeros(2)};runs=[]
for label,rows in [('reported_order',[a,b]),('reverse_order',[b,a]),('consistent_control',[b,b])]:
 try:r=ns['lerobot_collate_fn'](rows);runs.append({'order':label,'keys':list(r),'success':True})
 except Exception as e:runs.append({'order':label,'error':type(e).__name__,'message':str(e)})
r={'case':'lerobot-5555','torch':torch.__version__,'method':'Unchanged function AST at pinned HEAD, actual PyTorch default_collate, supplied language globals limited to language_events used in this fixture. No whole LeRobot import.','runs':runs};(D/'lerobot-5555.result.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
