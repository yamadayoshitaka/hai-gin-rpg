import test from 'node:test';
import assert from 'node:assert/strict';
import {mapPreviewObjects} from '../object-graph.mjs';
import {compilePlacements} from './compile.mjs';
import {groundAt,moveWalker} from './walk.mjs';
import {readFileSync} from 'node:fs';
const row=(id,walkable=true)=>({id,categoryId:'map_tile',status:'registered',active:true,approved:true,surface:{repoPath:'dev2-modules/objects/map-tiles/glb/'+id+'.glb'},collision:{walkable}});
const p=(assetId,x,z,height)=>({assetId,x,z,height,layer:0,rotation:0,pitch:0,roll:0});
const master={items:[row('a'),row('b',false),{...row('gone'),active:false},row('water')]};
master.items[3].materialCandidateRequirements={surfaceType:'water',runtimeEnabled:true};
test('compiler shares material boundaries and never creates unplaced geometry',()=>{
 const c=compilePlacements([p('a',0,0,0),p('b',1,0,4),p('gone',2,0,0)],mapPreviewObjects(master),{width:3,height:2,cellSizeM:2});
 assert.equal(c.instances.length,2);assert.equal(c.diagnostics.length,1);assert.equal(c.terrain.length,3);assert.equal(c.terrain.filter(g=>g.surfaceRole==='seam').length,1);assert.equal(c.connectionEdges.filter(e=>e.materialTransition).length,1);assert.ok(c.terrain.every(g=>g.vertices.every(Number.isFinite)&&g.normals.every(Number.isFinite)), 'terrain and seam vertices/normals must be finite');
 assert.deepEqual(c.walkCells[0].heightCorners,[0,2,0,2]);assert.deepEqual(c.walkCells[1].heightCorners,[2,4,2,4]);
 assert.equal(c.walkCells[1].walkable,false);assert.equal(c.walkCells[2].tile,null);assert.equal(c.walkCells[2].walkable,false);
 const map={width:3,height:2,cellSizeM:2,cells:c.walkCells},tiles=new Map([['a',{walkable:true}],['b',{walkable:false}]]);
 assert.equal(groundAt(map,tiles,1,1),1);assert.equal(groundAt(map,tiles,2.1,1),null);
});
test('retired and disabled object cannot be reintroduced from transfer data',()=>{
 const c=compilePlacements([p('a',0,0,0),p('gone',1,0,0)],mapPreviewObjects(master),{width:2,height:1});
 assert.deepEqual(c.sourcePlacements.map(x=>x.assetId),['a']);
 const updated={items:[{...row('a'),status:'deleted'}]};
 assert.throws(()=>compilePlacements(c.sourcePlacements,mapPreviewObjects(updated),{width:2,height:1}),/地形/);
});
test('water stays independent, transform preserved, uncertain collision blocked',()=>{
 const c=compilePlacements([p('a',0,0,0),{...p('water',1,0,-.5),rotation:90},{...p('b',2,0,2),pitch:10,roll:5,scale:[2,1,1]}],mapPreviewObjects(master),{width:3,height:1});
 assert.equal(c.terrain.length,1);assert.equal(c.instances[1].compiledSurface,false);assert.equal(c.instances[1].rotationY,-Math.PI/2);
 assert.equal(c.instances[2].rotationX,10*Math.PI/180);assert.deepEqual(c.instances[2].scale,[2,1,1]);assert.equal(c.walkCells[2].walkable,false);
});
test('actual Erindor layout preserves 1200 tiles and adds 8 registry guardrails',()=>{
 const registry=JSON.parse(readFileSync(new URL('../registry.json',import.meta.url))),layout=JSON.parse(readFileSync(new URL('./erindor-layout.json',import.meta.url)));
 const c=compilePlacements(layout.placements,mapPreviewObjects(registry));
 assert.equal(c.instances.length,1208);assert.equal(Object.keys(c.models).length,17);assert.equal(c.sourcePlacements.length,1208);
 assert.equal(c.instances.filter(p=>p.assetId==='FIELD_GUARDRAIL_001').length,8);
 assert(c.instances.filter(p=>p.assetId==='FIELD_GUARDRAIL_001').every(p=>Math.abs(p.rotationY+Math.PI/2)<1e-8));
 assert.equal(c.diagnostics.length,0);
 assert.equal(c.walkCells.filter(x=>x.tile).length,1200);
 assert.equal(c.walkCells.filter(x=>x.tile&&x.walkable===false).length,128);
 assert(c.terrain.length>0&&c.terrain.length<1200);
});

test('registered map ASSY expands shell geometry, preserves source and floor, enforces shared clearance',()=>{
 const r=structuredClone(master);r.items.push({id:'shell',categoryId:'map_assembly',status:'candidate',active:true,mapAssembly:{parts:[{assetId:'a',x:0,z:0,height:3,layer:1,surfaceRole:'shell',cornerOffsetsM:[0,0,0,0]},{assetId:'a',x:1,z:0,height:1,layer:1,surfaceRole:'shell',cornerOffsetsM:[0,0,0,0]}]}});
 const src=[p('a',0,0,0),p('a',1,0,0),{...p('shell',0,0,0),layer:1}];
 const c=compilePlacements(src,mapPreviewObjects(r),{width:2,height:1});
 assert.equal(c.diagnostics.length,0);assert.equal(c.sourcePlacements.length,3);
 assert.equal(c.terrain.filter(g=>g.surfaceRole==='shell').length,1);
 assert.deepEqual(c.walkCells[0].shells,[[3,3,3,3]]);
 const map={width:2,height:1,cellSizeM:2,cells:c.walkCells},tiles=new Map([['a',{walkable:true}]]);
 assert.equal(groundAt(map,tiles,1,1),0);
 assert(moveWalker(map,tiles,[],{x:1,y:0,z:1},2,0).x<2);
 r.items[0].active=false;assert(!mapPreviewObjects(r).has('shell'));
});

test('width and length in cells expand one authoritative placement, with shared slope collision',()=>{
 const src=[{...p('a',0,0,0),widthCells:3,depthCells:2,roll:10}];
 const c=compilePlacements(src,mapPreviewObjects(master),{width:3,height:2});
 assert.equal(c.diagnostics.length,0);assert.equal(c.sourcePlacements.length,1);assert.equal(c.instances.length,6);
 assert.equal(c.walkCells[0].heightCorners[1],c.walkCells[1].heightCorners[0]);
 const map={width:3,height:2,cellSizeM:2,cells:c.walkCells},tiles=new Map([['a',{walkable:true}]]);
 assert(groundAt(map,tiles,5,1)>groundAt(map,tiles,1,1));
});

test('adjacent seam overlays share exact endpoints without jagged corner phase shifts',()=>{
 const src=[p('a',0,0,0),p('b',1,0,0),p('a',0,1,0),p('b',1,1,0)];
 const c=compilePlacements(src,mapPreviewObjects(master),{width:2,height:2,cellSizeM:2});
 const seam=c.terrain.find(g=>g.surfaceRole==='seam'&&g.assetId==='a');
 assert.ok(seam,'registered source material must generate overlay');
 assert.equal(seam.vertices.length,2*49*2*3);
 const point=(edge,step,side)=>seam.vertices.slice(((edge*49+step)*2+side)*3,((edge*49+step)*2+side)*3+3);
 assert.deepEqual(point(0,48,1),point(1,0,1),'neighboring outer contour endpoints must coincide');
 assert.deepEqual(point(0,48,0),point(1,0,0),'neighboring inner contour endpoints must coincide');
 assert.equal(point(0,0,1)[0],2*(1+.015));
 assert.equal(point(1,48,1)[0],2*(1+.015));
 assert.ok(seam.vertices.every(Number.isFinite));
});

test('same-material neighbors do not generate overlay seams',()=>{
 const src=[p('a',0,0,0),p('a',1,0,1),p('a',0,1,2),p('a',1,1,3)];
 const c=compilePlacements(src,mapPreviewObjects(master),{width:2,height:2,cellSizeM:2});
 assert.equal(c.connectionEdges.length,4);
 assert.equal(c.connectionEdges.filter(e=>e.materialTransition).length,0);
 assert.equal(c.terrain.filter(g=>g.surfaceRole==='seam').length,0);
 for(const edge of c.connectionEdges)assert.equal(edge.vertices.length,2);
});

test('seam geometry stays finite over mixed-material sloped four-way junction',()=>{
 const src=[p('a',0,0,0),p('b',1,0,1),p('b',0,1,2),p('a',1,1,3)];
 const c=compilePlacements(src,mapPreviewObjects(master),{width:2,height:2,cellSizeM:2});
 const seams=c.terrain.filter(g=>g.surfaceRole==='seam');
 assert.equal(c.connectionEdges.filter(e=>e.materialTransition).length,4);
 assert.ok(seams.length>=1);
 for(const g of seams){
  assert.equal(g.vertices.length,g.normals.length);
  assert.equal(g.vertices.length/3*2,g.uvs.length);
  assert.ok(g.vertices.every(Number.isFinite));
  assert.ok(g.normals.every(Number.isFinite));
  assert.ok(g.indices.every(i=>Number.isInteger(i)&&i>=0&&i<g.vertices.length/3));
 }
});

test('broad seam curves displace the contour significantly without serration',()=>{
 const c=compilePlacements([p('a',0,0,0),p('b',1,0,0)],mapPreviewObjects(master),{width:2,height:1,cellSizeM:2});
 const seam=c.terrain.find(g=>g.surfaceRole==='seam');
 assert.ok(seam);
 const xs=Array.from({length:49},(_,j)=>seam.vertices[(j*2+1)*3]/2);
 const endpoint=1+.015;
 assert.ok(Math.abs(xs[0]-endpoint)<1e-10&&Math.abs(xs[48]-endpoint)<1e-10);
 assert.ok(Math.max(...xs)-endpoint>.12,'contour needs a large organic curve, not fine noise');
 const steps=xs.slice(1).map((x,i)=>Math.abs(x-xs[i]));
 assert.ok(Math.max(...steps)<.08,'adjacent contour segments must remain smooth');
});

test('registered PBR ground material uses curved contour instead of square-only cell lookup',()=>{
 const shader=readFileSync(new URL('./terrain-blend.mjs',import.meta.url),'utf8');
 assert.match(shader,/float curvedTerrainId\(vec2 pos\)/);
 assert.match(shader,/float terrainCurve\(float t,vec2 origin\)/);
 assert.match(shader,/uv\.x<terrainCurve\(uv\.y,left\)/);
 assert.match(shader,/uv\.y<terrainCurve\(uv\.x,top\)/);
 assert.match(shader,/curvedTerrainId\(cell\)/);
});

test('registered terrain PBR UV repeats without mirrored bands',()=>{
 const shader=readFileSync(new URL('./terrain-blend.mjs',import.meta.url),'utf8');
 assert.match(shader,/vec2 repeatUV=fract\(\(terrainXZ\+warp\)\/4\.\)/);
 assert.doesNotMatch(shader,/vec2 tilePhase=mod\(terrainXZ\/4\.,2\.\)/);
 assert.doesNotMatch(shader,/vec2 repeatUV=1\.-abs\(tilePhase-1\.\)/);
});

test('terrain atlas indices are deterministic regardless of registered GLB async load order',()=>{
 const source=readFileSync(new URL('./terrain-blend.mjs',import.meta.url),'utf8');
 assert.match(source,/const ids=\[\.\.\.materials\.keys\(\)\]\.sort\(\)/);
});

test('flower meadow seam overlays neighboring ground from either tile direction',()=>{
 const flower='MAP_TILE_SEAMLESS_FLOWER_MEADOW',grass='MAP_TILE_SEAMLESS_GRASS';
 const assets=mapPreviewObjects({items:[{...row(flower),seamOverlayPriority:10},row(grass)]});
 for(const [placements,axis] of [
  [[p(flower,0,0,0),p(grass,1,0,0)],'x'],
  [[p(grass,0,0,0),p(flower,1,0,0)],'x'],
  [[p(flower,0,0,0),p(grass,0,1,0)],'z'],
  [[p(grass,0,0,0),p(flower,0,1,0)],'z']
 ]){
  const c=compilePlacements(placements,assets,{width:2,height:2,cellSizeM:2});
  const seam=c.terrain.find(g=>g.surfaceRole==='seam');
  assert.ok(seam,'transition seam missing');
  assert.equal(seam.assetId,flower,'flower should supply the overlay material');
  const flowerOnPositiveSide=placements[1].assetId===flower;
  const outer=seam.vertices[(24*2+(flowerOnPositiveSide?0:1))*3+(axis==='x'?0:2)]/2;
  const boundary=1;
  assert.ok(flowerOnPositiveSide?outer<boundary-.2:outer>boundary+.2,'flower must extend into neighboring cell');
 }
});

test('PBR shader samples flower meadow from right and bottom neighbors with the same seam contour',()=>{
 const shader=readFileSync(new URL('./terrain-blend.mjs',import.meta.url),'utf8');
 assert.match(shader,/lookup\.get\(compiled\.seamOverlayAssetId\)/);
 assert.match(shader,/overlayTerrainId:\{value:overlayIndex\}/);
 assert.match(shader,/uniform float overlayTerrainId;/);
 assert.doesNotMatch(shader,/const float overlayTerrainId=\$\{/);
 assert.match(shader,/rightId==overlayTerrainId/);
 assert.match(shader,/bottomId==overlayTerrainId/);
 assert.match(shader,/uv\.x>1\.-terrainCurve\(uv\.y,cell\)/);
 assert.match(shader,/uv\.y>1\.-terrainCurve\(uv\.x,cell\)/);
 assert.match(shader,/own==overlayTerrainId\)return own/);
});

test('flower GLSL material ID is a runtime uniform, not a literal template marker',()=>{
 const shader=readFileSync(new URL('./terrain-blend.mjs',import.meta.url),'utf8');
 assert.match(shader,/overlayTerrainId:\{value:overlayIndex\}/);
 assert.match(shader,/uniform float overlayTerrainId;/);
 assert.doesNotMatch(shader,/const float overlayTerrainId=/);
});

test('organic seam contour and PBR shader share identical harmonic frequencies and phase',()=>{
 const compiler=readFileSync(new URL('./compile.mjs',import.meta.url),'utf8');
 const shader=readFileSync(new URL('./terrain-blend.mjs',import.meta.url),'utf8');
 assert.match(compiler,/const broadCurve=\.24\*envelope/);
 assert.match(shader,/return \.015\+\.24\*envelope/);
 const c=compilePlacements([p('a',0,0,0),p('b',1,0,0)],mapPreviewObjects(master),{width:2,height:1,cellSizeM:2});
 const seam=c.terrain.find(g=>g.surfaceRole==='seam');
 const xs=Array.from({length:49},(_,j)=>seam.vertices[(j*2+1)*3]/2);
 assert.ok(Math.abs(xs[0]-xs[48])<1e-8,'both ends must join without cracks');
 assert.ok(Math.max(...xs.slice(1).map((v,i)=>Math.abs(v-xs[i])))<.04,'contour must not introduce sawtooth spikes');
});

test('four-way PBR junction prioritizes registered overlay from all four directions',()=>{
 const shader=readFileSync(new URL('./terrain-blend.mjs',import.meta.url),'utf8');
 const block=shader.slice(shader.indexOf('float curvedTerrainId('),shader.indexOf('vec4 terrainSample('));
 for(const direction of ['left','top','right','bottom'])assert.match(block,new RegExp(direction+'Id==overlayTerrainId'),'missing overlay priority from '+direction);
 const priorityChecks=[...block.matchAll(/(?:left|top|right|bottom)Id==overlayTerrainId/g)].map(m=>m.index);
 const fallback=block.indexOf('if(cell.x>0.&&leftId>.5');
 assert.equal(priorityChecks.length,4);
 assert.ok(priorityChecks.every(index=>index<fallback),'all overlay checks must precede ordinary fallback');
 assert.match(shader,/dev2-registered-pbr-v19-continuous-warp-/);
});

test('registered seam priority selects the same overlay at a four-way material junction',()=>{
 const overlay={...row('priority-meadow'),seamOverlayPriority:10};
 const assets=mapPreviewObjects({items:[row('plain-grass'),overlay,row('rock-ground')]});
 const c=compilePlacements([p('plain-grass',0,0,0),p('priority-meadow',1,0,0),p('rock-ground',0,1,0),p('plain-grass',1,1,0)],assets,{width:2,height:2,cellSizeM:2});
 assert.equal(c.seamOverlayAssetId,'priority-meadow','compiled shader overlay must follow object registry');
 const edges=c.connectionEdges.filter(e=>e.materialTransition);
 assert.equal(edges.length,4);
 const priorityEdges=edges.filter(e=>e.assetIds.includes('priority-meadow'));
 assert.equal(priorityEdges.length,2);
 assert.ok(c.terrain.some(g=>g.surfaceRole==='seam'&&g.assetId==='priority-meadow'));
 assert.ok(c.terrain.every(g=>g.vertices.every(Number.isFinite)&&g.indices.every(Number.isInteger)));
});

test('PBR boundary diagnosis: fixed surface batches bypass curved material selection',()=>{
 const shader=readFileSync(new URL('./terrain-blend.mjs',import.meta.url),'utf8');
 assert.match(shader,/fixedIndex==null\?"curvedTerrainId\(cell\)":fixedIndex\.toFixed\(1\)/,
  'changing this path requires updating per-asset surface batch material semantics');
 const c=compilePlacements([p('a',0,0,0),p('b',1,0,0)],mapPreviewObjects(master),{width:2,height:1,cellSizeM:2});
 assert.ok(c.terrain.some(g=>g.surfaceRole==='seam'));
 assert.ok(c.terrain.some(g=>g.assetId==='a'&&!g.surfaceRole));
 assert.ok(c.terrain.some(g=>g.assetId==='b'&&!g.surfaceRole));
});

test('viewer uses curved atlas for ground and fixed atlas only for seam overlays',()=>{
 const viewer=readFileSync(new URL('./scene.mjs',import.meta.url),'utf8');
 assert.match(viewer,/const blendedMaterial=terrainBlendMaterial\(compiled,landMaterials\)/);
 assert.match(viewer,/mesh\.userData\.surfaceRole==='ground'\)\{mesh\.material=blendedMaterial/);
 assert.match(viewer,/mesh\.userData\.surfaceRole==='seam'/);
 assert.match(viewer,/terrainBlendMaterial\(compiled,landMaterials,id,blendedMaterial\)/);
});

test('four-way seam overlays have stable priority draw order and do not write depth',()=>{
 const assets=mapPreviewObjects({items:[row('grass'),{...row('meadow'),seamOverlayPriority:10},row('stone')]});
 const compiled=compilePlacements([p('grass',0,0,0),p('meadow',1,0,0),p('stone',0,1,0),p('grass',1,1,0)],assets,{width:2,height:2,cellSizeM:2});
 const meadow=compiled.terrain.find(g=>g.surfaceRole==='seam'&&g.assetId==='meadow');
 assert.equal(meadow?.seamOverlayPriority,10);
 const viewer=readFileSync(new URL('./scene.mjs',import.meta.url),'utf8');
 assert.match(viewer,/mesh\.renderOrder=100\+Math\.max\(0,Number\(g\.seamOverlayPriority\)\|\|0\)/);
 assert.match(viewer,/atlas\.depthWrite=false/);
});

test('standard roadside guardrails clear the registered road footprint',()=>{
 const layout=JSON.parse(readFileSync(new URL('./erindor-layout.json',import.meta.url),'utf8'));
 const registry=JSON.parse(readFileSync(new URL('../registry.json',import.meta.url),'utf8'));
 const guard=registry.items.find(a=>a.id==='FIELD_GUARDRAIL_001');
 assert.ok(guard&&guard.dimensions?.depthM>0,'guardrail dimensions must originate in object master');
 const rails=layout.placements.filter(p=>p.assetId===guard.id);
 assert.equal(rails.length,8);
 const roadId='MAP_TILE_SEAMLESS_COBBLESTONE';
 for(const rail of rails){
  assert.equal(rail.rotation,90,'guardrail long axis must run along the road');
  const adjacentRoad=layout.placements.filter(p=>p.assetId===roadId&&p.z===rail.z);
  assert.ok(adjacentRoad.length,'road row missing at guardrail');
  const roadEdge=(Math.max(...adjacentRoad.map(p=>p.x))+1)*2;
  const center=(rail.x+.5)*2+rail.offsetXM;
  const innerEdge=center-guard.dimensions.depthM/2;
  assert.ok(innerEdge>=roadEdge+.04&&innerEdge<=roadEdge+.15,
   'guardrail base must sit 4-15cm outside the road, row '+rail.z+': '+(innerEdge-roadEdge));
 }
});

test('registered road edge feather preserves road core and limits blending to 8cm',()=>{
 const shader=readFileSync(new URL('./terrain-blend.mjs',import.meta.url),'utf8');
 assert.match(shader,/float feather=\.08\/terrainCell/);
 assert.match(shader,/straightTerrain\(own\)/);
 assert.match(shader,/id!=own&&!straightTerrain\(id\)/);
 assert.match(shader,/mixAmount=\.25\*/);
});

test('registered terrain PBR UV uses continuous world-space warp without mirrored bands',()=>{
 const shader=readFileSync(new URL('./terrain-blend.mjs',import.meta.url),'utf8');
 assert.match(shader,/vec2 warp=vec2\(sin\(terrainXZ\.y\*\.19\)/);
 assert.match(shader,/vec2 repeatUV=fract\(\(terrainXZ\+warp\)\/4\.\)/);
 assert.doesNotMatch(shader,/1\.-abs\(tilePhase-1\.\)/);
 assert.match(shader,/vec2 safeUV=clamp\(repeatUV/);
});
