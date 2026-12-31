import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {auditIsolatedScope} from './dev2-isolated-scope-gate.mjs';

test('DEV2 isolated gate allows only owned code, QA, approved CI and design records',()=>{
 const paths=['dev2/objects/base-3d.html','dev2/ui/road-vegetation-clearance.mjs',
 'qa/dev2-isolated-scope-gate.mjs','qa/dev2-isolated-scope-gate.test.mjs',
 'qa/dev2-release-quality-gate.mjs','qa/dev2-map-dependency-gate.mjs',
 '.github/workflows/dev2-base-map-isolated-qa.yml',
 '.github/workflows/dev2-isolated-editor-qa.yml',
 'docs/design/DEV2-700-WORK-LEDGER.md','docs/design/DETAIL-DESIGN.md',
 'data/map-studio/objects.json','src/dev2/object-master.mjs'];
 assert.deepEqual(auditIsolatedScope(paths),[]);
});
test('DEV, STAGE, PROD, MAIN, OW, mannequin, and arbitrary workflow changes are rejected',()=>{
 const paths=['dev/legacy.js','stage/config.json','prod/index.html','ow/scene.html',
 'src/dev2/mannequin.mjs','dev2/mannequin/face-regression.json',
 'dev2/character-model-creator.html','dev2/character-model-creator.mjs','dev2/character-model-preview.html','dev2/model-creator-api.mjs','dev2/characters/mannequin.glb',
 '.github/workflows/production-deploy.yml',
 'qa/legacy.test.mjs','models/mannequin.glb','README.md','../dev2/objects/registry.html'];
 assert.deepEqual(auditIsolatedScope(paths),paths);
});
test('gate rejects empty scope rather than silently passing',()=>{
 assert.throws(()=>auditIsolatedScope([]),/DEV2_SCOPE_NO_CHANGED_FILES/);
});
test('gate CLI passes allowed files, fails on protected legacy files',()=>{
 const url=new URL('./dev2-isolated-scope-gate.mjs',import.meta.url);
 const pass=spawnSync(process.execPath,[url.pathname],{input:'dev2/objects/registry.html\n',encoding:'utf8'});
 assert.equal(pass.status,0,pass.stderr);
 const fail=spawnSync(process.execPath,[url.pathname],{input:'dev2/objects/registry.html\nprod/index.html\n',encoding:'utf8'});
 assert.notEqual(fail.status,0);
 assert.match(fail.stderr,/PROTECTED_LEGACY_OR_UNSCOPED_CHANGE/);
});
