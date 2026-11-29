"""Evaluate the unchanged mainline eval_loss assignment with deterministic batches."""
import ast,json,pathlib
D=pathlib.Path(__file__).resolve().parent
p=D/'source/huggingface__lerobot/src/lerobot/scripts/lerobot_train.py'
tree=ast.parse(p.read_text());node=next(n for n in ast.walk(tree)if isinstance(n,ast.Assign)and isinstance(n.value,ast.BinOp)and any(isinstance(t,ast.Name)and t.id=='eval_loss'for t in n.targets));rows=[]
for size in [1,2,3,4]:
 values=list(range(1,8));batches=[values[i:i+size]for i in range(0,len(values),size)];env={'eval_loss_sum':sum(sum(b)/len(b)for b in batches),'n_eval_batches':len(batches)}
 exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),'exec'),env);rows.append({'batch_size':size,'actual':env['eval_loss'],'true_sample_mean':4.0})
print(json.dumps(rows,indent=2))
