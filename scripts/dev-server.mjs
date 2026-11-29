import http from 'node:http';
import {Readable} from 'node:stream';
import fs from 'node:fs';
import path from 'node:path';
import {webcrypto} from 'node:crypto';
import {LocalD1,migrateLocal} from './d1-local.mjs';
globalThis.crypto??=webcrypto;
const root=path.resolve(new URL('..',import.meta.url).pathname);
const file=path.join(root,'.local/dev.sqlite'),exists=fs.existsSync(file),db=new LocalD1(file);
if(!exists)migrateLocal(db,root);
const {default:worker}=await import('../dist/server/index.js?'+Date.now());
const port=Number(process.env.TASK_COMMONS_PORT||8767);
const server=http.createServer(async(req,res)=>{
 try{const headers=new Headers();for(const [k,v]of Object.entries(req.headers))if(v!==undefined)headers.set(k,Array.isArray(v)?v.join(','):v);
  const request=new Request('http://'+req.headers.host+req.url,{method:req.method,headers,...(!['GET','HEAD'].includes(req.method)?{body:Readable.toWeb(req),duplex:'half'}:{})});
  const response=await worker.fetch(request,{DB:db,GUARD_SECRET:'local-development-only'}, {waitUntil:p=>p.catch(console.error)});
  res.writeHead(response.status,Object.fromEntries(response.headers));res.end(Buffer.from(await response.arrayBuffer()));
 }catch(e){console.error(e);res.writeHead(500);res.end('Local development error');}
});
server.listen(port,'127.0.0.1',()=>console.log(`Open Science Agents local Worker preview: http://127.0.0.1:${port}`));
