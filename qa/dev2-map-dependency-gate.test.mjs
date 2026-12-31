import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {CANONICAL_MAP_MODULES,auditMapDependencySources} from './dev2-map-dependency-gate.mjs';

const originals=()=>Object.fromEntries(CANONICAL_MAP_MODULES.map(path=>[path,readFileSync(new URL('../'+path,import.meta.url),'utf8')]));

test('canonical 2D/3D map has no batch, private-model API or mannequin source dependencies',()=>{
 assert.deepEqual(auditMapDependencySources(originals()),[]);
});

test('dependency gate catches imports, URLs, and job triggers hidden in any map module',()=>{
 const cases=[
 "import {GithubJobs} from '../model-creator-api.mjs';",
 "fetch('https://api.github.com/repos/yamadayoshitaka/hai-gin-rpg-model-jobs/actions/workflows/model-create.yml/dispatches')",
 "import '../../dev2-modules/characters/mannequin/v4/model_job.py'",
 '<iframe src="../character-model-preview.html"></iframe>',
 "const code='github-model-jobs-template'",
 ];
 for(const sample of cases){
  const sources=originals(),p=CANONICAL_MAP_MODULES[0];sources[p]+='\n'+sample;
  const errors=auditMapDependencySources(sources);
  assert.ok(errors.some(s=>s.startsWith(p+':')),sample);
 }
});
test('audit fails closed when any canonical source was omitted or a new implicit source appears',()=>{
 const sources=originals();
 delete sources[CANONICAL_MAP_MODULES[0]];
 assert.throws(()=>auditMapDependencySources(sources),/MAP_DEPENDENCY_AUDIT_INCOMPLETE/);
 const all=originals();all['dev2/private-backdoor.mjs']='import secret from "../model-creator-api.mjs"';
 assert.throws(()=>auditMapDependencySources(all),/MAP_DEPENDENCY_UNKNOWN_PATH/);
});
