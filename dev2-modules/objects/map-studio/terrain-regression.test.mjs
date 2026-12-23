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
test('natural neighbors have no wall, explicit cliffs retain a wall',()=>{const m=map(2,1);m.cells[1].height=2;assert.equal(boundaryMesh(m,tiles).indices.length,0);m.cells[1].tile='cliff';assert.ok(boundaryMesh(m,tiles).indices.length>0);});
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

test('rock chips form deterministic continuous graded terrain without cone overlays',()=>{
 const m=map(3,1);m.cells[0].tile='rock';m.cells[1].tile='rock';
 const ts=new Map([...tiles,['rock',{id:'rock',shape:'flat',walkable:true,color:'#888'}]]);
 const a=compileMap(m,ts,new Map()),b=compileMap(m,ts,new Map());
 assert.deepEqual(a.terrain,b.terrain);
 assert.equal(a.terrain.some(g=>g.id==='rock-detail'),false);
 const rock=a.terrain.find(g=>g.id==='rock');assert.ok(rock);
 assert.ok(rock.vertices.length>24,'rock surface should be subdivided');
 const first=a.terrain.find(g=>g.id==='rock');
 assert.ok(first.vertices.some((h,i)=>i%3===1&&h>0),'rock tiles should form a raised surface');
});

test('waterfall sheets only appear where water overlooks lower non-water cells',()=>{const ts=new Map([...tiles,['water',{id:'water',shape:'flat',walkable:false,color:'#4688ac'}]]);const m=map(2,1);m.cells[0]={tile:'water',height:4};m.cells[1]={tile:'grass',height:0};assert.equal(waterfallMesh(m,ts).indices.length,6);assert.equal(compileMap(m,ts,new Map()).terrain.find(g=>g.id==='waterfall').indices.length,6);m.cells[1].height=4;assert.equal(waterfallMesh(m,ts).indices.length,0);m.cells[1]={tile:'water',height:0};assert.equal(waterfallMesh(m,ts).indices.length,0);});

test('all ten map tile types have reusable texture definitions',async()=>{const {TERRAIN_TEXTURE_IDS,drawTerrainTexture}=await import('./terrain-textures.mjs');const {readFile}=await import('node:fs/promises');const tilesData=JSON.parse(await readFile(new URL('./tiles.json',import.meta.url),'utf8'));for(const tile of tilesData.tiles)assert.ok(TERRAIN_TEXTURE_IDS.includes(tile.id),'missing '+tile.id);assert.equal(new Set(TERRAIN_TEXTURE_IDS).size,TERRAIN_TEXTURE_IDS.length);const calls=[];const ctx={fillRect:(...x)=>calls.push(x),beginPath(){},ellipse(){},fill(){},moveTo(){},lineTo(){},stroke(){},quadraticCurveTo(){},createImageData(w,h){return {data:new Uint8ClampedArray(w*h*4)}},putImageData(){}};for(const tile of tilesData.tiles){calls.length=0;drawTerrainTexture(tile.id,ctx,128);assert.equal(calls.length,1);}assert.throws(()=>drawTerrainTexture('unknown',ctx));});

test('terrain impact deforms ground with radial falloff and bounded elevation',async()=>{const {applyTerrainImpact}=await import('./terrain-physics.mjs');const m=map(5,5);const before=m.cells.map(c=>c.height);const r=applyTerrainImpact(m,{x:2,z:2,force:100,radius:2});assert.ok(r.changed.includes(12));assert.ok(m.cells[12].height<before[12]);assert.equal(m.cells[0].height,before[0]);assert.ok(m.cells[12].height<m.cells[11].height);assert.throws(()=>applyTerrainImpact(m,{x:-1,z:2,force:2}));});
test('frozen terrain thaws and rain extinguishes burning ground',async()=>{const {applyTerrainState,stepTerrainEffects}=await import('./terrain-physics.mjs');const m=map(2,1);applyTerrainState(m,{x:0,z:0,state:'frozen'});applyTerrainState(m,{x:1,z:0,state:'burning'});assert.equal(stepTerrainEffects(m,{temperatureC:4,rain:true}),2);assert.equal(m.cells[0].effect,'normal');assert.equal(m.cells[1].effect,'charred');assert.throws(()=>applyTerrainState(m,{x:0,z:0,state:'lava'}));});

test('world clock and temperature survive map compilation and advance deterministically',async()=>{const {normalizeWorld,advanceWorld,worldConditions,formatWorldTime}=await import('./environment.mjs');const m=map(2,1);m.world={minutes:1439,day:2,season:'winter',weather:'snow',baseTemperatureC:0};const compiled=compileMap(m,tiles,new Map());assert.equal(compiled.world.season,'winter');const next=advanceWorld(compiled.world,2);assert.equal(next.day,3);assert.equal(formatWorldTime(next),'00:01');assert.ok(worldConditions(next).temperatureC<0);assert.equal(normalizeWorld({minutes:-60}).minutes,1380);assert.throws(()=>advanceWorld(next,-1));});

test('terrain physics state and world settings survive compile boundary',async()=>{const {applyTerrainImpact,applyTerrainState}=await import('./terrain-physics.mjs');const m=map(3,3);m.world={day:4,minutes:360,season:'winter',weather:'snow',baseTemperatureC:-5};applyTerrainImpact(m,{x:1,z:1,force:100,radius:1});applyTerrainState(m,{x:1,z:1,state:'frozen'});const compiled=compileMap(m,tiles,new Map());assert.equal(compiled.world.day,4);assert.equal(compiled.world.weather,'snow');assert.equal(compiled.walkCells[4].effect,'frozen');assert.ok(compiled.walkCells[4].height<0);});

test('swordsman movement heading and gait remain finite and idle-safe',async()=>{const {movementHeading,gaitPose}=await import('./avatar-motion.mjs');assert.equal(movementHeading(0,0,1.2),1.2);assert.ok(Math.abs(movementHeading(1,0)-Math.PI/2)<1e-8);assert.equal(movementHeading(0,1),0);const idle=gaitPose(1,0);assert.equal(idle.leftLeg,0);assert.equal(idle.bob,0);const moving=gaitPose(.25,3);assert.ok(Math.abs(moving.leftLeg)>0);assert.equal(moving.leftLeg,-moving.rightLeg);assert.throws(()=>gaitPose(NaN,1));});

test('gravity accelerates fall, clamps terminal speed and lands without tunnelling',async()=>{const {advanceVertical}=await import('./gravity.mjs');let p={y:4,vy:0,grounded:false};for(let i=0;i<40;i++)p=advanceVertical(p,0,.05);assert.equal(p.y,0);assert.equal(p.vy,0);assert.equal(p.grounded,true);assert.ok(p.landed||p.y===0);const fall=advanceVertical({y:50,vy:-100,grounded:false},null,.05);assert.equal(fall.vy,-35);assert.throws(()=>advanceVertical({y:0},0,1));});

test('terrain environment state covers freezing, wetness and fire deterministically',async()=>{
 const {terrainEnvironmentState}=await import('./terrain.mjs');
 const water={id:'water',walkable:false},grass={id:'grass',walkable:true};
 const ice=terrainEnvironmentState({height:0},water,{temperatureC:-4});
 assert.equal(ice.frozen,true);assert.equal(ice.walkable,true);assert.equal(ice.materialState,'frozen');
 const flame=terrainEnvironmentState({height:0},grass,{temperatureC:20,fireSeconds:15,wetness:0});
 assert.equal(flame.burning,true);assert.equal(flame.burnProgress,.5);
 const wet=terrainEnvironmentState({height:0},grass,{wetness:1,elapsedSeconds:86400});
 assert.equal(wet.materialState,'wet');assert.ok(wet.erosion>0);
 assert.throws(()=>terrainEnvironmentState({},grass,{temperatureC:NaN}));
});
test('terrain impact proposal does not mutate map and clamps height',async()=>{
 const {terrainImpactProposal}=await import('./terrain.mjs');
 const m=map(3,3);m.cells[4].height=-19.9;
 const snapshot=JSON.stringify(m);
 const result=terrainImpactProposal(m,1,1,{force:10,radius:2,depth:2});
 assert.equal(result.affected,1);assert.equal(result.edits[0].index,4);
 assert.equal(result.edits[0].newHeight,-20);
 assert.equal(JSON.stringify(m),snapshot);
 assert.equal(terrainImpactProposal(m,1,1,{force:0}).affected,0);
 assert.throws(()=>terrainImpactProposal(m,1,1,{force:-1}));
 assert.throws(()=>terrainImpactProposal(m,-1,1,{force:2}));
 assert.throws(()=>terrainImpactProposal(m,3,1,{force:2}));
});

test('procedural terrain materials draw repeatable material-specific microdetail',async()=>{
 const {drawTerrainTexture}=await import('./terrain-textures.mjs');
 const trace=id=>{const commands=[];const ctx={fillRect(){},beginPath(){},ellipse(){},fill(){},moveTo(...v){commands.push(['M',...v])},lineTo(...v){commands.push(['L',...v])},stroke(){},quadraticCurveTo(){},createImageData(w,h){return {data:new Uint8ClampedArray(w*h*4)}},putImageData(){}};drawTerrainTexture(id,ctx,128);return commands};
 for(const id of ['grass','slope','rock','cliff','soil','sand','snow']){
  const first=trace(id);assert.ok(first.length>=(['rock','cliff'].includes(id)?100:180),'insufficient microdetail '+id);assert.deepEqual(first,trace(id),'non-deterministic '+id);
 }
});

test('natural elevation uses continuous shared corners without block boundary walls',async()=>{
 const {smoothTerrainCorners,smoothTerrainCellMesh,boundaryMesh}=await import('./terrain.mjs');
 const m={width:2,height:1,cellSizeM:2,cells:[{tile:'grass',height:0},{tile:'grass',height:2}]};
 const tiles=new Map([['grass',{id:'grass',shape:'flat',walkable:true}]]);
 const corners=smoothTerrainCorners(m,tiles);
 const left=smoothTerrainCellMesh(m,tiles,0,0,corners),right=smoothTerrainCellMesh(m,tiles,1,0,corners);
 assert.equal(left.vertices[4],right.vertices[1]);
 assert.equal(left.vertices[7],right.vertices[10]);
 assert.equal(boundaryMesh(m,tiles).indices.length,0);
});


test('compiled natural ground matches triangle collision height at off-diagonal samples',()=>{
 const m=map(2,2);m.cells[0].height=0;m.cells[1].height=4;m.cells[2].height=2;m.cells[3].height=8;
 const compiled=compileMap(m,tiles,new Map());const mesh=compiled.terrain.find(g=>g.id==='grass');
 const cornerHeights=(x,z)=>{const corners=[0,1,2,3].map(k=>mesh.vertices[k*3+1]);return corners};
 for(const [x,z] of [[.4,.2],[1.6,.4],[.4,1.6],[1.7,1.8]]){
  const u=x/2,f=z/2;const v=mesh.vertices;
  const a=v[1],b=v[4],e=v[7],d=v[10];
  const expected=u<=f?a*(1-f)+d*(f-u)+e*u:a*(1-u)+e*f+b*(u-f);
  assert.ok(Math.abs(groundAt(m,tiles,x,z)-expected)<1e-5,'height mismatch at '+x+','+z);
 }
});


test('natural steep slope blocks traversal but shallow incline permits it',()=>{
 const gentle=map(3,1);gentle.cells[1].height=.5;gentle.cells[2].height=1;
 const walk=moveWalker(gentle,tiles,[],{x:.5,y:groundAt(gentle,tiles,.5,1),z:1},2,0);
 assert.ok(walk.x>2,'shallow natural incline should be traversable');
 const steep=map(3,1);steep.cells[1].height=8;steep.cells[2].height=16;
 const blocked=moveWalker(steep,tiles,[],{x:.5,y:groundAt(steep,tiles,.5,1),z:1},2,0);
 assert.ok(blocked.x<2,'steep natural incline should be blocked');
});


test('showcase river has a carved bed, downstream grade and visible water-flow vector',async()=>{
 const {createTerrainShowcase}=await import('./demo-map.mjs');
 const ts=new Map([...tiles,['water',{id:'water',shape:'water',walkable:false,color:'#4688ac',materialId:'TERRAIN_WATER'}]]);
 for(const tile of ts.values())tile.materialId||='TERRAIN_GRASS';
 const demo=createTerrainShowcase(ts);
 assert.ok(demo.waterFlow.dz>0,'showcase water must flow downstream');
 const river=demo.placedTiles.filter(c=>c.tileId==='water'&&c.z<60);
 assert.ok(river.length>20,'river must occupy multiple downstream cells');
 const first=river.filter(c=>c.z<12),last=river.filter(c=>c.z>48);
 assert.ok(first.length&&last.length);
 const riverMesh=demo.terrain.find(g=>g.id==='water');assert.ok(riverMesh&&riverMesh.indices.length>0);
 const heights=riverMesh.vertices.filter((_,i)=>i%3===1);
 assert.ok(Math.max(...heights)-Math.min(...heights)>.25,'river surface must not be perfectly level');
});
