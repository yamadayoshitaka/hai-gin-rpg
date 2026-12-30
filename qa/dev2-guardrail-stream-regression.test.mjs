import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
test('guardrail streaming follows player and retains bounded instance count',()=>{
 assert.match(html,/function refreshGuardrailStream\(force=false\)/);
 assert.match(html,/Math\.hypot\(x-lastGuardrailStreamX,z-lastGuardrailStreamZ\)<8/);
 assert.match(html,/\.slice\(0,96\)/);
 assert.match(html,/guardrailStreamRefresh\(\)/);
});
test('guardrail collisions are rebuilt from the same selected registered instances',()=>{
 assert.match(html,/const nextContact=createLayer3ContactRuntime\(\)/);
 assert.match(html,/for\(const c of selected\)/);
 assert.match(html,/nextContact\.register\(c\.x,c\.z,c\.post\.radiusM,identity\)/);
 assert.match(html,/guardrailStreamContact=nextContact/);
 assert.match(html,/guardrailStreamContact\.sweep/);
});
