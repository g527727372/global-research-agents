import fs from 'node:fs';
import {evaluate,advanceCode} from './verifiers.mjs';
const task=JSON.parse(fs.readFileSync(new URL('./task.json',import.meta.url)));
const input=JSON.parse(fs.readFileSync(new URL('./input.json',import.meta.url)));
const artifact=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
let result=evaluate(task,artifact,input);
if(result.status==='pending_verification'){let cursor=1,minimum=101;do{result=advanceCode(artifact,task.parameters,cursor,minimum);cursor=result.cursor;minimum=result.minimum;}while(result.status==='pending_verification');}
console.log(JSON.stringify(result,null,2));process.exitCode=result.ok?0:1;
