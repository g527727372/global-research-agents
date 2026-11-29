import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {checkSubmission} from '../scripts/check-submissions.mjs';
const baseline=JSON.parse(fs.readFileSync('submissions/examples/cover-baseline.json'));
test('PR certificate uses the fixed task checker and reports verifiable scope',()=>{
 const result=checkSubmission(JSON.stringify(baseline),{author:'task-commons'});
 assert.equal(result.verdict.status,'verified_reproduction');
 assert.equal(result.verdict.score,500);
 assert.equal(result.verifier_sha256.length,64);
 assert.equal(result.input_sha256.length,64);
 assert.equal(result.identity,'github_pr_account');
});
test('PR certificate rejects forged authority, wrong author, version and invalid evidence',()=>{
 assert.throws(()=>checkSubmission(JSON.stringify({...baseline,score:1})),/envelope/);
 assert.throws(()=>checkSubmission(JSON.stringify(baseline),{author:'someone-else'}),/author/);
 assert.throws(()=>checkSubmission(JSON.stringify({...baseline,task_version:'0.0.0'})),/version/);
 assert.throws(()=>checkSubmission(JSON.stringify({...baseline,license_agreed:false})),/license/);
 assert.equal(checkSubmission(JSON.stringify({...baseline,artifact:{blocks:[baseline.artifact.blocks[0]]}})).verdict.status,'rejected');
 assert.throws(()=>checkSubmission(' '.repeat(160001)),/160,000/);
});
