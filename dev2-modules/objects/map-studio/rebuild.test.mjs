import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {mapPreviewObjects} from '../object-graph.mjs';
import {compilePlacements} from './compile.mjs';
import {groundAt,moveWalker,buildWalkMap} from './walk.mjs';
const parse=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const registry=parse('../registry.json'),hierarchy=parse('./world-hierarchy.json');
const reviewedQuality={photorealistic:true,geometry:true,pbrMaterials:true,seams:true,mobilePerformance:true,evidence:'test-fixture-only'};
const item=(id,status='approved',extra={})=>({id,categoryId:'map_tile',assetType:'terrain_surface',status,active:status==='approved',approved:status==='approved',surface:{repoPath:'dev2-modules/objects/unified/engine/candidates/'+id+'/near.glb'},collision:{type:'mesh',walkable:true},qualityReview:status==='approved'?reviewedQuality:undefined,...extra});
const placement=(assetId,x,z,height=0,extra={})=>({assetId,x,z,height,...extra});
test('one master-driven 2D layout only; no retired references or unregistered placements',()=>{
 const layouts=hierarchy.nodes.filter(x=>x.layoutPath).map(x=>x.layoutPath);
 assert.equal(layouts.length,1);
 assert.equal(readdirSync(new URL('./',import.meta.url)).filter(x=>/^erindor-(area-|sector-|layout[.]json)/.test(x)).length,0);
 assert(!registry.items.some(x=>/^MAP_TILE_(SEAMLESS|PHOTO)_/.test(x.id)));
 const field=parse('./'+layouts[0]);const approved=mapPreviewObjects(registry);
 assert(field.placements.every(p=>approved.has(p.assetId)));
 assert(registry.items.filter(x=>x.generationRecipeKey&&!x.qualityReview?.photorealistic).every(x=>!approved.has(x.id)));
});
test('candidate/deleted objects cannot enter placement or compile even with a candidate GLB',()=>{
 const graph=mapPreviewObjects({items:[item('ok'),item('candidate','candidate',{candidateModel:'generated/bad.glb'}),item('gone','deleted')]});
 assert.deepEqual([...graph.keys()],['ok']);
 const c=compilePlacements([placement('ok',0,0),placement('candidate',1,0),placement('gone',2,0)],graph,{width:3,height:1,cellSizeM:4});
 assert.equal(c.diagnostics.length,2);assert.deepEqual(c.sourcePlacements.map(p=>p.assetId),['ok']);assert.deepEqual(Object.keys(c.models),['ok']);
});
test('photogrammetric relief and shared edges: render subdivision and collision are identical',()=>{
 const r=Array(25).fill(0);r[12]=.12;
 const graph=mapPreviewObjects({items:[item('grass','approved',{surfaceRelief:r}),item('road')]});
 const c=compilePlacements([placement('grass',0,0),placement('road',1,0,.25)],graph,{width:2,height:1,cellSizeM:4});
 assert.equal(c.connectionEdges.length,1);
 const g=c.terrain.find(x=>x.assetId==='grass'&&x.surfaceRole!=='seam'),v=g.vertices;
 const map={width:2,height:1,cellSizeM:4,cells:c.walkCells},tiles=new Map();
 for(let i=0;i<v.length;i+=3){if(v[i]<4&&v[i+2]<4)assert(Math.abs(groundAt(map,tiles,v[i],v[i+2])-v[i+1])<1e-8);}
 assert.equal(c.walkCells[0].heightCorners[1],c.walkCells[1].heightCorners[0]);
 assert.equal(c.walkCells[0].heightCorners[3],c.walkCells[1].heightCorners[2]);
 assert(c.terrain.every(x=>x.vertices.every(Number.isFinite)&&x.normals.every(Number.isFinite)));
});
test('registered natural props use LOD and collision metadata, no terrain overwrite',()=>{
 const lodModels=Object.fromEntries(['near','mid','far'].map(l=>[l,{repoPath:'dev2-modules/objects/unified/engine/candidates/tree/'+l+'.glb'}]));
 const graph=mapPreviewObjects({items:[item('ground'),item('tree','approved',{assetType:'vegetation',lodModels,collision:{type:'static_obstacle',walkable:false}})]});
 const c=compilePlacements([placement('ground',0,0),placement('tree',0,0,0,{scale:[1.5,1.5,1.5]})],graph,{width:1,height:1});
 assert.equal(c.walkCells[0].tile,'ground');assert.equal(c.instances[1].placementType,'free');
 assert.equal(c.instances[1].collision.type,'static_obstacle');assert.equal(Object.keys(c.lodModels.tree).length,3);
 const walker=moveWalker({width:1,height:1,cellSizeM:2,cells:c.walkCells},new Map(),[{minX:.8,maxX:1.2,minZ:.8,maxZ:1.2,minY:0,maxY:3}],{x:.4,y:0,z:1},.6,0);
 assert(walker.x<.8);
});
test('all old 2D transfers rejected; viewer compiles only the new registered source',()=>{
 const html=readFileSync(new URL('./viewer.html',import.meta.url),'utf8');
 assert.match(html,/params\.has\('compiled'\)/);assert.match(html,/compilePlacements\(source\.placements,assets/);
 assert.match(html,/if\(data\.diagnostics\.length\)throw Error/);assert.doesNotMatch(html,/createSectorStreamer|erindor-layout/);
});

test('2x2 seam junction at unequal elevations matches rendered and collision vertices without relief',()=>{
 const graph=mapPreviewObjects({items:[item('a'),item('b')]});
 const c=compilePlacements([placement('a',0,0,0),placement('b',1,0,.2),placement('b',0,1,.4),placement('a',1,1,1.1)],graph,{width:2,height:2,cellSizeM:4});
 assert.equal(c.connectionEdges.length,4);
 const map={width:2,height:2,cellSizeM:4,cells:c.walkCells};
 const seen=new Map();
 for(const batch of c.terrain.filter(t=>!t.surfaceRole)){
  for(let i=0;i<batch.vertices.length;i+=3){
   const [x,y,z]=batch.vertices.slice(i,i+3);const key=x+':'+z;
   if(seen.has(key))assert(Math.abs(seen.get(key)-y)<1e-8, 'shared corner or edge gap '+key);
   seen.set(key,y);
   if(x<8&&z<8)assert(Math.abs(groundAt(map,new Map(),x,z)-y)<1e-8,'collision height mismatch '+key);
  }
 }
 assert.equal(seen.size,81);
});

test('canonical relief locks shared borders, shades interior relief, and preserves collision',()=>{
 const profile=Array(25).fill(.3);profile[12]=.1;profile[11]=.02;
 const g=mapPreviewObjects({items:[item('a','approved',{surfaceRelief:profile}),item('b')]});
 const c=compilePlacements([placement('a',0,0),placement('b',1,0)],g,{width:2,height:1,cellSizeM:4});
 const a=c.terrain.find(t=>t.assetId==='a'&&!t.surfaceRole),b=c.terrain.find(t=>t.assetId==='b'&&!t.surfaceRole);
 for(let z=0;z<5;z++){const j=(z*5+4)*3,k=z*5*3;assert.deepEqual(a.vertices.slice(j,j+3),b.vertices.slice(k,k+3));assert.deepEqual(a.normals.slice(j,j+3),b.normals.slice(k,k+3));}
 assert(a.normals.some((n,i)=>i%3!==1&&Math.abs(n)>.001));
 const map={width:2,height:1,cellSizeM:4,cells:c.walkCells};
 for(let i=0;i<a.vertices.length;i+=3){const [x,y,z]=a.vertices.slice(i,i+3);if(z<4&&x<4)assert(Math.abs(groundAt(map,new Map(),x,z)-y)<1e-8);}
 const seam=c.terrain.find(t=>t.surfaceRole==='seam');for(let i=0;i<seam.vertices.length;i+=3){const [x,y,z]=seam.vertices.slice(i,i+3);if(z<4)assert(Math.abs(groundAt(map,new Map(),x,z)+.012-y)<1e-8);}
});

test('hash-bound dense GLB relief keeps 16-grid shape, UV scale and shared edge with legacy 4-grid',()=>{
 const hash='a'.repeat(64),heightSamples=Array(289).fill(.1);heightSamples[8*17+8]=.22;
 const a=item('dense','approved',{candidateRevision:hash,runtimeRelief:{sourceSha256:hash,steps:16,heightSamples,uvRepeatPer4m:2}});
 const graph=mapPreviewObjects({items:[a,item('legacy')]});const c=compilePlacements([placement('dense',0,0),placement('legacy',1,0)],graph,{width:2,height:1,cellSizeM:4});
 const d=c.terrain.find(t=>t.assetId==='dense'&&!t.surfaceRole),l=c.terrain.find(t=>t.assetId==='legacy'&&!t.surfaceRole);
 assert.equal(d.indices.length/3,512);assert.equal(l.indices.length/3,32);assert.equal(c.terrainTextureRepeat.dense,2);
 assert.equal(d.uvs[32],2);assert.equal(c.walkCells[0].surfaceRelief.length,289);
 for(let j=0;j<=4;j++){const i=(j*4*17+16)*3,k=j*5*3;assert.deepEqual(d.vertices.slice(i,i+3),l.vertices.slice(k,k+3));assert.deepEqual(d.normals.slice(i,i+3),l.normals.slice(k,k+3));}
 assert.equal(groundAt({width:2,height:1,cellSizeM:4,cells:c.walkCells},new Map(),2,2),.22);
 const stale=mapPreviewObjects({items:[{...a,candidateRevision:'b'.repeat(64)}]});assert.equal(compilePlacements([placement('dense',0,0)],stale,{width:1,height:1,cellSizeM:4}).terrain[0].indices.length/3,32);
});

test('32-grid photo relief matches 16-grid boundary and exact walk height',()=>{
 const hash='c'.repeat(64),mk=(id,steps)=>item(id,'approved',{candidateRevision:hash,runtimeRelief:{sourceSha256:hash,steps,heightSamples:Array((steps+1)**2).fill(.07),uvRepeatPer4m:2}});
 const c=compilePlacements([placement('stone',0,0),placement('other',1,0)],mapPreviewObjects({items:[mk('stone',32),mk('other',16)]}),{width:2,height:1,cellSizeM:4});
 const a=c.terrain.find(t=>t.assetId==='stone'&&!t.surfaceRole),b=c.terrain.find(t=>t.assetId==='other'&&!t.surfaceRole);
 assert.equal(a.indices.length/3,2048);assert.equal(b.indices.length/3,512);assert.equal(c.walkCells[0].surfaceRelief.length,1089);
 for(let j=0;j<=16;j++){const i=(j*2*33+32)*3,k=j*17*3;assert.deepEqual(a.vertices.slice(i,i+3),b.vertices.slice(k,k+3));assert.deepEqual(a.normals.slice(i,i+3),b.normals.slice(k,k+3));}
 assert.equal(groundAt({width:2,height:1,cellSizeM:4,cells:c.walkCells},new Map(),2,2),.07);
});

test('dense terrain chunks remain 16-bit indexable without dropping geometry',()=>{
 const hash='d'.repeat(64),a=item('dense','approved',{candidateRevision:hash,runtimeRelief:{sourceSha256:hash,steps:32,heightSamples:Array(1089).fill(.03),uvRepeatPer4m:2}});
 const placements=Array.from({length:64},(_,i)=>placement('dense',i%8,Math.floor(i/8)));
 const c=compilePlacements(placements,mapPreviewObjects({items:[a]}),{width:8,height:8,cellSizeM:4});
 assert.equal(c.terrain.length,4);assert.equal(c.terrain.reduce((n,g)=>n+g.indices.length/3,0),64*2048);
 assert(c.terrain.every(g=>g.vertices.length/3===16*1089&&g.indices.every(i=>i<65536)));
});

test('browser walk-map retains exact compiled dense relief and avoids repeated validation',()=>{ const r=Array(1089).fill(0);r[544]=.12; const a=item('cobble','approved',{candidateRevision:'a'.repeat(64),runtimeRelief:{steps:32,sourceSha256:'a'.repeat(64),heightSamples:r,uvRepeatPer4m:2}});const c=compilePlacements([placement('cobble',0,0)],mapPreviewObjects({items:[a]}),{width:1,height:1,cellSizeM:4});const map=buildWalkMap(c);assert.equal(map.cells[0].shape,c.walkCells[0].shape);assert(Object.isFrozen(map.cells[0].surfaceRelief));assert.equal(groundAt(map,new Map(),2,2),.12);assert.deepEqual(map.cells[0].surfaceRelief,c.walkCells[0].surfaceRelief);});
