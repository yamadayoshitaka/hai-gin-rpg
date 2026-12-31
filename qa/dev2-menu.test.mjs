import test from 'node:test';import assert from 'node:assert/strict';import {readFile} from 'node:fs/promises';import {Script} from 'node:vm';
const m=JSON.parse(await readFile(new URL('../dev2/manifest.json',import.meta.url),'utf8'));const html=await readFile(new URL('../dev2/index.html',import.meta.url),'utf8');
test('module graph is complete and acyclic',()=>{assert.equal(m.modules.length,10);const map=new Map(m.modules.map(x=>[x.id,x]));assert.equal(map.size,10);const done=new Set(),active=new Set();function visit(id){assert.ok(map.has(id),id);assert.ok(!active.has(id),'cycle '+id);if(done.has(id))return;active.add(id);const x=map.get(id);assert.equal(x.branch,'dev2-'+id);assert.equal(x.path,id+'/');for(const d of x.dependencies)visit(d);active.delete(id);done.add(id)}for(const id of map.keys())visit(id)});
test('DEV2 menu exposes current registered studio routes without legacy entries',()=>{
 const required=['./objects/registry.html','./objects/audio-management.html','./ui/ui-master.html','./control-action-bindings.html','./action-management.html','./environment-management.html'];
 for(const route of required)assert.ok(html.includes('href="'+route+'"'),route);
 assert.ok(!html.includes('href="./studio.html?module='));
 assert.ok(!html.includes('href="../dev/'));
 assert.ok(!html.includes('href="./erindor-walk-prototype.html"'));
 assert.ok(!html.includes('href="./world-management.html"'));
});
