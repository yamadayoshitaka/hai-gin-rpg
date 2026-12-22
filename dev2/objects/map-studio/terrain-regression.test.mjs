import test from 'node:test';
import assert from 'node:assert/strict';
import {terrainMesh,boundaryMesh,placementTransform,rockFormationMesh,waterfallMesh} from './terrain.mjs';
import {applyHeightBrush} from './height-brush.mjs';
import {compileMap} from './compile.mjs';
import {groundAt,moveWalker} from './walk.mjs';
const tiles=new Map([['grass',{id:'grass',shape:'flat',walkable:true,color:'#777'}],['slope',{id:'slope',shape:'slope',walkable:true,color:'#777'}],['steps',{id:'steps',shape:'steps',walkable:true,color:'#777'}],['cliff',{id:'cliff',shape:'cliff',walkable:false,color:'#777'}]]);
const map=(w=3,h=3)=>({version:1,width:w,height:h,cellSizeM:2,cells:Array.from({length:w*h},()=>({tile:'grass',height:0})),instances:[]});
test('mountain/valley and source immutability',()=>{const m=map(),a=applyHeightBrush(m,{x:1,z:1,radius:2,strength:3,mode:'raise'}),b=applyHeightBrush(a,{x:1,z:1,radius:1,strength:5,mode:'lower'});assert.equal(m.cells[4].height,0);assert.equal(a.cells[4].height,3);assert.equal(b.cells[4].height,-2);});
test('smoothing uses snapshot, preserving height limits',()=>{const m=map();m.cells[4].height=100;const a=applyHeightBrush(m,{x:1,z:1,radius:2,mode:'smooth',strength:1});assert.ok(a.cells[4].height<100);assert.equal(m.cells[4].height,100);});
test('slope, step and cliff surface elevations',()=>{const m=map();for(const [shape,elevation] of [['grass',0],['slope',.5],['steps',.375],['cliff',2]]){m.cells[4].tile=shape;assert.equal(placementTransform({x:1,z:1,rotation:0},m,tiles).position[1],elevation);assert.ok(terrainMesh(tiles.get(shape),0,2).indices.length>0);}});
test('boundary wall for unequal adjacent cells',()=>{const m=map(2,1);m.cells[1].height=2;assert.ok(boundaryMesh(m,tiles).indices.length>0);});
test('compiler exports walkability and grouped terrain',()=>{const m=map();m.cells[4].tile='cliff';const compiled=compileMap(m,tiles,new Map());assert.equal(compiled.walkCells[4].walkable,false);assert.ok(compiled.terrain.length>=2);});
test('reject invalid brushes',()=>{assert.throws(()=>applyHeightBrush(map(),{radius:0}));assert.throws(()=>applyHeightBrush(map(),{mode:'unknown'}));});

test('ground height interpolates slope and steps and rejects cliffs',()=>{const m=map(3,1);m.cells[0].tile='slope';m.cells[1].tile='steps';m.cells[2].tile='cliff';assert.equal(groundAt(m,tiles,1,1),.5);assert.equal(groundAt(m,tiles,3,1),.5);assert.equal(groundAt(m,tiles,5,1),null);});
test('walker rejects cliffs and tall ledges',()=>{const m=map(3,1);m.cells[1].tile='cliff';let p={x:1,y:0,z:1};assert.ok(moveWalker(m,tiles,[],p,2,0).x<2);m.cells[1].tile='grass';m.cells[1].height=2;assert.ok(moveWalker(m,tiles,[],p,2,0).x<2);});
test('walker climbs quarter-metre steps and respects solid obstacles',()=>{const m=map(3,1);m.cells[1].tile='steps';let p={x:1,y:0,z:.5};p=moveWalker(m,tiles,[],p,2,0);assert.equal(p.x,3);assert.equal(p.y,.25);m.cells[1].tile='grass';const obstacle=[{minX:3,maxX:4,minY:0,maxY:2,minZ:0,maxZ:2,walkSurface:false}];assert.ok(moveWalker(m,tiles,obstacle,{x:1,y:0,z:1},2,0).x<=2.75);});

test('fast walker cannot tunnel across an isolated cliff tile',()=>{const m=map(5,1);m.cells[2].tile='cliff';const q=moveWalker(m,tiles,[],{x:1,y:0,z:1},8,0);assert.ok(q.x<4,'blocked before cliff');});
test('walker stops at outer map boundary',()=>{const m=map(2,1);const q=moveWalker(m,tiles,[],{x:1,y:0,z:1},8,0);assert.ok(q.x<4);});

test('invalid movement deltas cannot corrupt walker position',()=>{const m=map(),p={x:1,y:0,z:1};assert.deepEqual(moveWalker(m,tiles,[],p,NaN,1),p);assert.deepEqual(moveWalker(m,tiles,[],p,Infinity,1),p);});
test('terrain brush clamps to supported minimum and maximum elevations',()=>{const m=map();assert.equal(applyHeightBrush(m,{x:1,z:1,radius:1,strength:100,mode:'raise'}).cells[4].height,100);assert.equal(applyHeightBrush(m,{x:1,z:1,radius:1,strength:100,mode:'lower'}).cells[4].height,-20);});

test('brush rejects radius or strength outside UI limits',()=>{assert.throws(()=>applyHeightBrush(map(),{radius:33}));assert.throws(()=>applyHeightBrush(map(),{radius:.5}));assert.throws(()=>applyHeightBrush(map(),{strength:101}));});

test('UI component master and screen layout references are separated and valid',async()=>{const {readFile}=await import('node:fs/promises');const base=new URL('./',import.meta.url);const components=JSON.parse(await readFile(new URL('ui-components.json',base),'utf8'));const layouts=JSON.parse(await readFile(new URL('screen-layouts.json',base),'utf8'));const ids=new Set(components.components.map(x=>x.id));assert.equal(ids.size,components.components.length);assert.ok(components.components.some(x=>x.id==='analog-stick'&&x.kind==='analog'&&x.axes===2));for(const screen of layouts.screens)for(const slot of screen.components){assert.ok(ids.has(slot.ref),'unknown component '+slot.ref);assert.ok(Array.isArray(slot.offsetPx)&&slot.offsetPx.length===2);}});

test('rock detail is deterministic and grouped in one draw call',()=>{const a=rockFormationMesh(1,2,4,2),b=rockFormationMesh(1,2,4,2);assert.deepEqual(a,b);assert.equal(a.indices.length,63);const m=map(3,1);m.cells[0].tile='rock';m.cells[1].tile='rock';const compiled=compileMap(m,new Map([...tiles,['rock',{id:'rock',shape:'flat',walkable:true,color:'#888'}]]),new Map());const rock=compiled.terrain.find(g=>g.id==='rock-detail');assert.ok(rock);assert.equal(rock.vertices.length,2*a.vertices.length);assert.equal(rock.indices.length,2*a.indices.length);});

test('waterfall sheets only appear where water overlooks lower non-water cells',()=>{const ts=new Map([...tiles,['water',{id:'water',shape:'flat',walkable:false,color:'#4688ac'}]]);const m=map(2,1);m.cells[0]={tile:'water',height:4};m.cells[1]={tile:'grass',height:0};assert.equal(waterfallMesh(m,ts).indices.length,6);assert.equal(compileMap(m,ts,new Map()).terrain.find(g=>g.id==='waterfall').indices.length,6);m.cells[1].height=4;assert.equal(waterfallMesh(m,ts).indices.length,0);m.cells[1]={tile:'water',height:0};assert.equal(waterfallMesh(m,ts).indices.length,0);});
