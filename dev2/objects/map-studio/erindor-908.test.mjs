import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createField} from './erindor-field-908.mjs';
import {terrainBase,cliffWall} from './erindor-terrain-base.mjs';
const read=n=>JSON.parse(readFileSync(new URL(n,import.meta.url),'utf8'));
const f=createField(read('erindor-mainland-800.json'),read('erindor-islands-108.json'),read('erindor-network-908.json'));
assert.equal(f.sectors.length,908);
const map=new Map(f.sectors.map(s=>[s.x+','+s.z,s]));
let edges=0,flat=0;
for(const s of f.sectors){
 for(const [dx,dz] of [[1,0],[0,1]]){
  const n=map.get((s.x+dx)+','+(s.z+dz));if(!n)continue;
  for(let k=0;k<(dx?90:120);k++){
   const a=f.cell(s,dx?119:k,dx?k:89),b=f.cell(n,dx?0:k,dx?k:0);
   assert.deepEqual(dx?[a.cornerHeightsM[1],a.cornerHeightsM[2]]:[a.cornerHeightsM[3],a.cornerHeightsM[2]],dx?[b.cornerHeightsM[0],b.cornerHeightsM[3]]:[b.cornerHeightsM[0],b.cornerHeightsM[1]]);edges++;
  }
 }
 if(s.stageId&&s.terrainMode!=='highland-excavation')for(let z=0;z<90;z++)for(let x=0;x<120;x++){const c=f.cell(s,x,z);assert(c.cornerHeightsM.every(h=>h===s.elevationM));assert.equal(c.slopeGrade,0);assert.equal(c.road,false);assert.equal(c.river,false);flat++}
}
assert.equal(terrainBase({cornerHeightsM:[1,2,3,2]}).indices.length,6);
assert.equal(cliffWall([0,0],[4,0],[5,5],[0,0]).angleDeg,90);
console.log({edges,flat});
