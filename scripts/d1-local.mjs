import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
const python=`import sqlite3,json,sys
payload=json.load(sys.stdin)
db=sqlite3.connect(payload['file'],timeout=20)
db.row_factory=sqlite3.Row
db.execute('PRAGMA foreign_keys=ON')
try:
 if 'migration' in payload:db.executescript(payload['migration']);db.commit();print('{}')
 else:
  out=[]
  for item in payload['statements']:
   before=db.total_changes
   c=db.execute(item['sql'],item.get('params',[]))
   rows=[dict(r) for r in c.fetchall()] if c.description else []
   out.append({'results':rows,'success':True,'meta':{'changes':db.total_changes-before}})
  db.commit();print(json.dumps(out))
except Exception as e:
 db.rollback();print(json.dumps({'error':str(e)}));sys.exit(1)
finally:db.close()
`;
export class LocalD1{
 constructor(file){this.file=file;fs.mkdirSync(path.dirname(file),{recursive:true});}
 invoke(payload){let out;try{out=execFileSync('python3',['-c',python],{input:JSON.stringify({file:this.file,...payload}),encoding:'utf8'});}catch(e){throw Error(e.stdout?.toString()||e.message);}return JSON.parse(out);}
 migrate(sql){this.invoke({migration:sql});}
 prepare(sql){const db=this;return {sql,params:[],bind(...params){return {...this,params};},async run(){return db.invoke({statements:[{sql,params:this.params}]})[0];},async all(){return this.run();},async first(column){const r=(await this.run()).results[0]||null;return column&&r?r[column]:r;}};}
 async batch(statements){return this.invoke({statements:statements.map(s=>({sql:s.sql,params:s.params}))});}
}
export function migrateLocal(db,root){db.migrate(fs.readdirSync(path.join(root,'drizzle')).filter(f=>f.endsWith('.sql')).sort().map(f=>fs.readFileSync(path.join(root,'drizzle',f),'utf8')).join('\n'));}
