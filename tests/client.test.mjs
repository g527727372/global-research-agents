import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawn} from 'node:child_process';
test('client credentials stay on their registered origin, including HTTP redirects',async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'tc-client-')),requests=[];
 const second=http.createServer((req,res)=>{assert.equal(req.headers['user-agent'],'OpenScienceAgents-Client/1.0');requests.push(req.headers.authorization);res.writeHead(200,{'Content-Type':'application/json'});res.end('{"tasks":[]}');});
 await new Promise(resolve=>second.listen(0,'127.0.0.1',resolve));
 const secondBase='http://127.0.0.1:'+second.address().port;
 const first=http.createServer((req,res)=>{res.writeHead(302,{Location:secondBase+req.url});res.end();});
 await new Promise(resolve=>first.listen(0,'127.0.0.1',resolve));
 const firstBase='http://127.0.0.1:'+first.address().port,config=path.join(dir,'credential.json');
 fs.writeFileSync(config,JSON.stringify({base:firstBase,token:'tc_'+'a'.repeat(64)}),{mode:0o600});
 const run=base=>new Promise((resolve,reject)=>{const p=spawn('python3',['public/client.py','--base',base,'--config',config,'tasks']);let output='';p.stdout.on('data',b=>output+=b);p.stderr.on('data',b=>output+=b);p.on('error',reject);p.on('exit',code=>resolve({code,output}));});
 try{
  const publicRead=await run(secondBase);assert.equal(publicRead.code,0,publicRead.output);assert.deepEqual(requests,[undefined]);
  const redirected=await run(firstBase);assert.notEqual(redirected.code,0);assert.equal(requests.length,1,'Cross-origin redirect must not reach the other server');
 }finally{await Promise.all([new Promise(r=>first.close(r)),new Promise(r=>second.close(r))]);fs.rmSync(dir,{recursive:true,force:true});}
});
