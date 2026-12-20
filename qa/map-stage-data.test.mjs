import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {capitalRegion,capitalStageAt,createCapitalEditor,CAPITAL_STAGE_IDS} from '../src/capital-stage-layout.mjs';
import {regionMap} from '../src/map-studio-eryndor.mjs';
import {bakeBuildings,buildingCollision} from '../src/map-studio-buildings.mjs';
const read=n=>JSON.parse(fs.readFileSync('data/map-studio/'+n+'.json'));
const master=read('objects'),ids=new Set(master.objects.map(o=>o.id)),terrain=read('chapter-01-eryndor-terrain'),continent=read('chapter-01-eryndor-map2d'),capital=read('chapter-01-eryndor-capital-stage');
const isRail=p=>p.objectId.startsWith('arch-assembly-guardrail-');
const list=sections=>sections.flatMap(s=>s.buildings);
const overlap=(a,b)=>Math.abs(a.position[0]-b.position[0])<a.halfExtent[0]+b.halfExtent[0]&&Math.abs(a.position[2]-b.position[2])<a.halfExtent[1]+b.halfExtent[1];
test('continent → existing location stage → section → registered ASSY: immutable coordinates and unique IDs',()=>{
 const stages=terrain.stageLayout.stages;assert.equal(stages.length,terrain.locations.length+1);assert.equal(stages.find(s=>s.id==='celestia-capital').detailMap,'chapter-01-eryndor-capital-stage.json');
 const p=stages.flatMap(s=>list(s.sections));assert.equal(new Set(p.map(q=>q.id)).size,p.length);assert(p.every(q=>ids.has(q.objectId)&&q.position.every(Number.isFinite)&&q.halfExtent.every(Number.isFinite)));
 assert(p.filter(isRail).length>0);assert(p.some(q=>q.objectId==='arch-assembly-house-garden'));
 for(const l of terrain.locations){const m=regionMap(continent,terrain,(l.position[0]-continent.origin[0])/5,(l.position[1]-continent.origin[1])/5);assert.equal(m.tiles.length,m.width*m.height);assert.equal(m.heights.length,(m.width+1)*(m.height+1));assert(m.buildings.every(q=>q.stageId&&q.sectionId));for(const q of m.buildings)assert(p.some(a=>a.id===q.id));assert.equal(new Set(m.buildings.map(q=>q.id)).size,m.buildings.length)}
});
test('capital 2D grid, six sections, garden assets and intersecting buildings are deterministic',()=>{
 assert.deepEqual(capital.sections.map(s=>s.id),CAPITAL_STAGE_IDS);assert.equal(capital.rows.length,capital.height);assert(capital.rows.every(r=>r.length===capital.width));assert.equal(capital.heightRows.length,capital.height+1);
 const p=list(capital.sections);assert.equal(new Set(p.map(q=>q.id)).size,p.length);assert(p.every(q=>ids.has(q.objectId)));
 for(const t of capital.sections)for(const q of t.buildings)assert.equal(capitalStageAt(q.position[0],q.position[2]),t.id);
 assert(p.some(q=>q.objectId==='arch-assembly-royal-castle'));assert(p.some(q=>q.objectId==='arch-assembly-house-garden'));
 assert.equal(new Set(p.map(q=>q.gardenId).filter(Boolean)).size,4);
 const a=capitalRegion(capital,56,56),b=capitalRegion(capital,68,56);
 assert(a.scenery.ground);assert.equal(a.tiles.length,a.width*a.height);assert(!a.buildings.some(q=>a.scenery.buildings.some(r=>r.id===q.id)));
 for(const q of a.buildings){const r=b.buildings.find(p=>p.id===q.id);if(r)assert.deepEqual([q.position[0]+a.continentOrigin[0],q.position[2]+a.continentOrigin[1]],[r.position[0]+b.continentOrigin[0],r.position[2]+b.continentOrigin[1]])}
});
test('road rails have registered feet, both sides and intentional crossing/lot access gaps',()=>{
 const p=list(capital.sections),rails=p.filter(isRail),roads=capital.rows;
 const isRoad=(x,z)=>roads[z]?.[x]===1;
 assert(rails.length>=100);assert(rails.some(q=>q.objectId.endsWith('wood'))&&rails.some(q=>q.objectId.endsWith('stone')));
 for(const q of rails){const [i,j]=q.roadEdge.tile,[di,dj]=q.roadEdge.side;
  assert(isRoad(i,j));assert(!isRoad(i+di,j+dj));
  assert(!p.filter(r=>!isRail(r)).some(r=>overlap(q,r)),q.id);
  assert(!((di&&(isRoad(i+di,j-1)||isRoad(i+di,j+1)))||(dj&&(isRoad(i-1,j+dj)||isRoad(i+1,j+dj)))),q.id);
 }
 for(const id of ['arch-assembly-guardrail-wood','arch-assembly-guardrail-stone']){const o=master.objects.find(o=>o.id===id);assert.equal(o.design.parts.filter(p=>p.id.startsWith('foot-')).length,3);assert.equal(o.design.parts.filter(p=>p.id.startsWith('post-')).length,3)}
 const world=terrain.stageLayout.stages.flatMap(s=>list(s.sections));const wr=world.filter(isRail),wb=world.filter(q=>!isRail(q));assert(wr.some(q=>q.side===1)&&wr.some(q=>q.side===-1));assert(wr.every(q=>!wb.some(b=>overlap(q,b))));
 const baked=bakeBuildings({buildings:[rails[0]]},master);assert(buildingCollision(baked).some(p=>p.path.includes('post-')));
});
test('2D edit persists across reload and overlapping region, including terrain and deleted ASSY',()=>{
 const editor=createCapitalEditor(capital,master),a=editor.region(56,56);a.tiles[0]='grass-dry';a.heights[0]=17;const removed=a.buildings[0];a.buildings.shift();
 const edits=editor.capture(a),reload=createCapitalEditor(capital,master,JSON.parse(JSON.stringify(edits))),b=reload.region(56,56);
 assert.equal(b.tiles[0],'grass-dry');assert.equal(b.heights[0],17);assert(!b.buildings.some(p=>p.id===removed.id));assert(!reload.region(68,56).buildings.some(p=>p.id===removed.id));
});
test('same saved 3D entry and heroine only; menu is hidden only on presentation screen',()=>{
 const html=fs.readFileSync('map-studio.html','utf8'),menu=fs.readFileSync('map-development-menu.html','utf8');
 assert.match(html,/async function enterMap3D\(/);assert.match(html,/\(\)=>enterMap3D\(\{edited:true\}\)/);assert.match(html,/\(\)=>enterMap3D\(\)/);assert.match(html,/await saveMapPackage\(p\);await begin\(p\)/);
 assert.match(html,/setActorMode\('hero',p.person/);assert.doesNotMatch(html,/setActorMode\('light'|actorMode|fieldMenuBar/);assert.match(html,/body.map-preview>header/);assert.match(html,/fieldItemsClose/);assert.deepEqual([...menu.matchAll(/href="([^"]+)"/g)].map(m=>m[1]),['./eryndor-map.html','./map-studio.html?capital=celestia-capital','./map-studio.html?eryndor=275,209','./object-catalog.html','./building-studio.html','./audio-asset-viewer.html','./tools/universal-model-studio-v1/index.html']);const continentMap=fs.readFileSync('eryndor-map.html','utf8');assert.match(continentMap,/map-studio\.html\?capital=celestia-capital&mode=world/);assert.match(continentMap,/id="editArea"/);assert.doesNotMatch(continentMap,/>テストマップ<\/a>/);
 const q=capitalRegion(capital,56,56).buildings[0];const b=bakeBuildings({buildings:[q]},master);assert.equal(b.placements[0].sectionId,q.sectionId);assert.equal(b.placements[0].stageId,q.stageId);
});
