import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {mapPreviewObjects} from '../object-graph.mjs';
const lock=JSON.parse(await readFile(new URL('./frozen-research-originals.json',import.meta.url)));
const registry=JSON.parse(await readFile(new URL('../registry.json',import.meta.url)));
const eligible=mapPreviewObjects(registry);
const records=await Promise.all(lock.items.map(async original=>{
 const row=registry.items.find(r=>r.id===original.id);
 assert.ok(row,original.id);
 assert.equal(row.photorealRevisionCycle,original.cycle);
 assert.equal(row.candidateRevision,original.revision);
 assert.deepEqual(row.candidateLodModels,original.lods);
 assert.deepEqual((row.reviewHistory||[]).slice(0,original.reviewHistory.length),original.reviewHistory);
 assert.deepEqual((row.seamReviewHistory||[]).slice(0,original.seamReviewHistory.length),original.seamReviewHistory);
 assert.equal(eligible.has(row.id),false);
 const lods=await Promise.all(Object.entries(original.lods).map(async ([lod,{repoPath,sha256}])=>{
  assert.match(repoPath,/^dev2-modules\/objects\/unified\/engine\/candidates\/[A-Za-z0-9_]+\/(near|mid|far)\.glb$/);
  const actual=createHash('sha256').update(await readFile(repoPath)).digest('hex');
  assert.equal(actual,sha256,repoPath);return {lod,sha256:actual};
 }));
 return {id:row.id,cycle:original.cycle,lods};
}));
await mkdir('runtime-research',{recursive:true});
await writeFile('runtime-research/original-protection.json',JSON.stringify({baseline:lock.baseline,records},null,2));
console.log('Frozen originals verified:',records.length,'assets,',records.reduce((a,b)=>a+b.lods.length,0),'GLBs');
