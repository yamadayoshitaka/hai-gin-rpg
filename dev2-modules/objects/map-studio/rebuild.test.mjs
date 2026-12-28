import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {mapPreviewObjects} from '../object-graph.mjs';
import {compilePlacements} from './compile.mjs';
import {groundAt,moveWalker} from './walk.mjs';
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
 assert(registry.items.filter(x=>x.generationRecipeKey&&!x.qualityReview?.photorealistic&&!x.temporaryApproval).every(x=>!approved.has(x.id)));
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

test('DEV2 provisional grass composite GLBs are committed and never escalate formal approval',()=>{
 const fs=requireFile=>readFileSync(new URL(requireFile,import.meta.url));
 const grass=registry.items.find(x=>x.id==='P1_GRASS_SOIL_V1');
 const water=registry.items.find(x=>x.id==='P1_SOIL_WATER_V1');
 assert(grass&&water);
 assert.equal(grass.temporaryApproval,true);
 assert.equal(grass.approved,false);
 assert.equal(grass.photorealApproved,false);
 assert.equal(grass.collision.walkable,true);
 assert.equal(water.activeModel,'dev2-modules/objects/map-tiles/temporary-glb/P1_SOIL_WATER_V2_REDESIGN_near.glb');
 for(const lod of ['near','mid','far']){
  const path=grass.lodModels[lod].repoPath;
  assert.equal(path,'dev2-modules/objects/map-tiles/common-terrain-candidates/20261228/grass/composite-'+lod+'.glb');
  const bytes=fs('../map-tiles/common-terrain-candidates/20261228/grass/composite-'+lod+'.glb');
  assert.equal(bytes.toString('ascii',0,4),'glTF');
  assert.equal(bytes.readUInt32LE(4),2);
  assert.equal(bytes.readUInt32LE(8),bytes.length);
 }
});
