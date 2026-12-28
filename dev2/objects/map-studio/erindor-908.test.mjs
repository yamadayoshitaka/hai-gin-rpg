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
assert.equal(terrainBase({cornerHeightsM:[1,2,3,2]}).indices.length,12);
assert.equal(cliffWall([0,0],[4,0],[5,5],[0,0]).angleDeg,90);
console.log({edges,flat});

const mainland=read('erindor-mainland-800.json'),network=read('erindor-network-908.json'),detail=read('erindor-mainland-800-detail-index.json');
assert.equal(mainland.sectors.length,800);
assert.equal(detail.sectorCount,800);
assert.equal(detail.sectors.length,800);
const sectorById=new Map(f.sectors.map(s=>[s.id,s]));
for(const d of detail.sectors){
 const s=sectorById.get(d.id);assert(s,'unknown detail sector '+d.id);
 assert.deepEqual(d.grid,{x:s.x,z:s.z});
 assert.equal(d.baseTileId,s.tileId);
 assert.equal(d.representativeElevationM,s.elevationM);
 for(const [dir,dx,dz] of [['north',0,-1],['east',1,0],['south',0,1],['west',-1,0]]){
  const neighbor=map.get((s.x+dx)+','+(s.z+dz));
  assert.equal(d.neighbors[dir]?.sectorId??null,neighbor?.id??null,'neighbor '+d.id+' '+dir);
  if(neighbor)assert.equal(d.neighbors[dir].elevationDeltaM,neighbor.elevationM-s.elevationM);
 }
}
let checkedCorridorBorders=0, reservedStageBorders=0;
for(const [kind,routes] of [['road',network.roads],['river',network.rivers]]){
 for(const route of routes)for(let i=1;i<route.sectors.length;i++){
  const a=sectorById.get(route.sectors[i-1]),b=sectorById.get(route.sectors[i]);if(!a||!b)continue;
  const dx=b.x-a.x,dz=b.z-a.z;
  assert.equal(Math.abs(dx)+Math.abs(dz),1,'nonadjacent '+kind+' '+a.id+' -> '+b.id);
  // Capital/town stage reservations deliberately suppress procedural roads and rivers.
  // Their entrances must be authored in the separate stage connection layer.
  if(a.stageId||b.stageId){reservedStageBorders++;continue;}
  const ax=dx===1?119:dx===-1?0:60,az=dz===1?89:dz===-1?0:45;
  const bx=dx===1?0:dx===-1?119:60,bz=dz===1?0:dz===-1?89:45;
  // The river is two cells wide and its rasterized edge may cover one or
  // two adjacent cells. Require at least one matching pair, not three cells.
  let matched=false;
  for(const offset of [-1,0,1]){
   const ca=f.cell(a,Math.max(0,Math.min(119,ax+(dz?offset:0))),Math.max(0,Math.min(89,az+(dx?offset:0))));
   const cb=f.cell(b,Math.max(0,Math.min(119,bx+(dz?offset:0))),Math.max(0,Math.min(89,bz+(dx?offset:0))));
   if(ca[kind]&&cb[kind])matched=true;
  }
  assert(matched,kind+' disconnected at '+a.id+' -> '+b.id+' boundary');
  checkedCorridorBorders++;
 }
}
console.log({definedMainlandSectors:detail.sectors.length,checkedCorridorBorders,reservedStageBorders});

// Full mainland geometry contract: validate all 800 x 120 x 90 cells, not
// merely representative sector elevations. Never mutate the 2D master.
let checkedMainlandCells=0,checkedSharedVertices=0;
for(const sector of mainland.sectors){
 const prevRow=new Array(121);
 for(let z=0;z<90;z++){
  let left=null;
  for(let x=0;x<120;x++){
   const c=f.cell(sector,x,z),h=c.cornerHeightsM;
   assert.equal(h.length,4,sector.id+' corner count');
   assert(h.every(Number.isFinite),sector.id+' invalid height '+x+','+z);
   assert(h.every(v=>v>=0&&v<=2400),sector.id+' elevation out of range '+x+','+z);
   if(left){assert.equal(left[1],h[0],sector.id+' west seam');assert.equal(left[2],h[3],sector.id+' southwest seam');checkedSharedVertices+=2}
   if(z>0){const above=prevRow[x];assert.equal(above[3],h[0],sector.id+' north seam');assert.equal(above[2],h[1],sector.id+' northeast seam');checkedSharedVertices+=2}
   prevRow[x]=h;left=h;checkedMainlandCells++;
  }
 }
 // Geometry is authored once from the shared base, with an underside and
 // exposed sides only where the outer boundary needs them.
 const first=f.cell(sector,0,0);
 const mesh=terrainBase(first,{exposedEdges:[true,false,false,true]});
 assert.equal(mesh.indices.length,24,sector.id+' top/bottom/exposed walls');
 assert.equal(mesh.collision.indices.length,mesh.indices.length);
}
assert.equal(checkedMainlandCells,800*120*90);
console.log({checkedMainlandCells,checkedSharedVertices});
