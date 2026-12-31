import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');

test('3D renderer records bounded real-frame costs without a continuous idle animation loop',()=>{
 assert.match(html,/function scheduleRender\(\)/);
 assert.match(html,/renderPending\|\|document\.hidden/);
 assert.match(html,/requestAnimationFrame\(\(\)=>/);
 assert.match(html,/const started=performance\.now\(\)/);
 assert.match(html,/renderer\.render\(scene,camera\)/);
 assert.match(html,/root\.dataset\.renderFrameCount=String\(renderCount\)/);
 assert.match(html,/root\.dataset\.renderCpuMs=elapsed\.toFixed\(2\)/);
 assert.match(html,/root\.dataset\.renderCpuAverageMs=/);
 assert.match(html,/if\(renderCosts\.length>24\)renderCosts\.shift\(\)/);
 assert.doesNotMatch(html,/renderer\.setAnimationLoop\(/);
});

test('render measurements are observational and do not bypass canonical LOD, source or quality checks',()=>{
 assert.match(html,/updateProceduralLod\(foliageLodMeshes,orbitRadius\)/);
 assert.match(html,/runtimeIndexVerified/);
 assert.match(html,/compileSectorLayer3/);
 assert.doesNotMatch(html,/requestAnimationFrame\(scheduleRender\)/);
});
