import assert from 'node:assert/strict';
import {buildSceneryPackage} from './sector-scenery-package.mjs';
import {stitchedScenery} from './sector-scenery-stitch.mjs';
const sectors=[];
for(let z=-2;z<=2;z++)for(let x=-2;x<=2;x++)sectors.push({id:x+','+z,x,z,elevationM:100});
const field={sectors,vertex:(x,z)=>100+x*.01+z*.02};
const p=buildSceneryPackage(field,'0,0');
assert.deepEqual(p.centerOrigin,[0,0,0]);
assert.equal(p.meshes.length,24);
assert.equal(p.manifest.entries.filter(e=>e.lod==='adjacent').length,8);
for(const m of p.meshes){assert.equal(m.collision,false);assert.ok(m.positions.every(Number.isFinite));assert.ok(m.indices.every(i=>Number.isInteger(i)&&i>=0&&i<m.positions.length/3));}
const a=stitchedScenery(field,sectors.find(s=>s.id==='0,0'),2);
const b=stitchedScenery(field,sectors.find(s=>s.id==='1,0'),5);
function edge(m,x){const out=[];for(let i=0;i<m.positions.length;i+=3)if(m.positions[i]===x)out.push([m.positions[i+2],m.positions[i+1]]);return out.sort((a,b)=>a[0]-b[0]);}
assert.equal(edge(a,480).length,91);
assert.deepEqual(edge(a,480),edge(b,0));
console.log('scenery regression passed');
