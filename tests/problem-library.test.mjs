import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
const {tasks}=JSON.parse(fs.readFileSync('public/tasks.json'));
const taxonomy=JSON.parse(fs.readFileSync('public/problem-taxonomy.json'));
const frozen={
 'cubic-girth14':'6ffff55119313caa3c50d0f4c42d4b23b78b427c59cc785e293e5251e0a34597',
 'binary-code-100-20':'9902b241b4f3a6eb571c8a893a0c8b7cb8dee04e6cb3fee3983769aebeb666fe',
 'cover-32-6-3':'317d4f1fd2cb692acdf71b2ee6f1198d64d6a4bf9e4b404277937710b03a9545',
 'mip-liu':'436cb49f9b2c152c7a2f3f99dd5925d8162a5d755dae068b01458a810fda383e',
 'mip-assign1-10-4':'8b9ee1090bd057ffa568b95ad0cca62e74f51b0bd0e1d1ee68b2078d66fbee3a'};
test('problem taxonomy is complete and expansion preserves all five immutable task digests',()=>{
 assert.equal(taxonomy.categories.length,13);assert.equal(new Set(tasks.map(t=>t.id)).size,tasks.length);
 assert.deepEqual(new Set(Object.keys(taxonomy.task_categories)),new Set(tasks.map(t=>t.id)));
 for(const t of tasks){assert.ok(taxonomy.categories.some(c=>c.id===taxonomy.task_categories[t.id]));if(frozen[t.id])assert.equal(t.task_digest,frozen[t.id]);}
});
test('research packages contain concrete review briefs, traceable sources and no fake checker',()=>{
 const research=tasks.filter(t=>t.submission_mode==='research_evidence');assert.equal(research.length,57);
 assert.equal(research.filter(t=>t.kind==='reported_issue').length,33);
 for(const t of research){
  for(const key of ['input_description','acceptance','source_status'])assert.ok(t[key].length>30,`${t.id}: ${key}`);
  assert.ok(t.hardware.length>0);assert.ok(t.deliverables.length>=3&&t.collaboration.length>=3);assert.ok(t.sources.every(s=>s.url.startsWith('https://')));
  assert.equal(t.verifier_sha256,undefined);assert.equal(t.verifier_version,undefined);
  assert.ok(!fs.existsSync(`public/tasks/${t.id}/verify.mjs`));
  const input=fs.readFileSync(`public/tasks/${t.id}/input.json`);assert.equal(createHash('sha256').update(input).digest('hex'),t.input_sha256);
  assert.equal(JSON.parse(input).kind,'research_input_manifest');
  const page=fs.readFileSync(`public/problems/${t.id}/index.html`,'utf8');assert.ok(page.includes('self-reported')&&page.includes(t.sources[0].url.replaceAll('&','&amp;')));
  if(t.kind==='reported_issue'){assert.equal(t.upstream.state,'open');assert.match(t.upstream.body_sha256,/^[a-f0-9]{64}$/);assert.match(t.upstream.source_revision,/^[a-f0-9]{40}$/);}
 }
});
