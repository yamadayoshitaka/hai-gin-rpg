import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {planPreviewEnemies,selectPreviewEnemies,worldCameraTarget,smoothWorldCamera,localBuildingParts,pointBlocked,ENEMY_PREVIEW} from '../src/world-area-enemy-preview.mjs';
import {regionMap,dungeonMap} from '../src/map-studio-eryndor.mjs';
const flat=(ox,oz)=>({continentOrigin:[ox,oz],width:24,height:24,tiles:Array(576).fill('grass')});
const pkg=m=>({width:m.width,height:m.height,tileSize:5,collision:m.tiles.map(()=>1)});
const plan=m=>planPreviewEnemies(m,pkg(m),{heightAt:()=>0});
test('stable world coordinates and ids across overlapping regions; no duplicate or invented model',()=>{
 const a=plan(flat(-60,-60)),b=plan(flat(0,-60)),byId=new Map(b.map(e=>[e.id,e]));
 let common=0;for(const e of a){assert.equal(e.modelRef,'commander-female');const other=byId.get(e.id);if(other){assert.deepEqual(e.worldPosition,other.worldPosition);assert(Math.abs(e.position[0]-60-other.position[0])<1e-8);common++;}}
 assert(common>0);assert.equal(new Set(a.map(x=>x.id)).size,a.length);
});
test('collision, slope and radius validation prevent occupied/invalid spawn',()=>{
 const m=flat(0,0),p=pkg(m);p.collision.fill(0);assert.equal(planPreviewEnemies(m,p,{heightAt:()=>0}).length,0);
 p.collision.fill(1);assert.equal(planPreviewEnemies(m,p,{heightAt:(_,x)=>x*10}).length,0);
 assert.equal(planPreviewEnemies(m,p,{heightAt:()=>0,canPlace:()=>false}).length,0);
});
test('visible cap, detail pool, distance hysteresis and low quality policy',()=>{
 const p=Array.from({length:30},(_,i)=>({id:String(i),position:[i*1.1,0,0]}));
 const a=selectPreviewEnemies(p,0,0);assert.equal(a.visible.length,ENEMY_PREVIEW.maxVisible);assert.equal(a.detail.id,'0');
 assert.equal(selectPreviewEnemies(p,7.5,0,{previousDetail:'0'}).detail.id,'0');
 assert.notEqual(selectPreviewEnemies(p,8.5,0,{previousDetail:'0'}).detail.id,'0');
 assert.equal(selectPreviewEnemies(p,0,0,{quality:3}).detail,null);
 assert.equal(selectPreviewEnemies(p,0,0,{enabled:false}).visible.length,0);
});
test('camera target changes gradually and retains indoor range',()=>{
 const outside=worldCameraTarget(),inside=worldCameraTarget({interior:true}),near=worldCameraTarget({nearEnemy:true});
 assert.equal(inside.distance,3.2);assert(outside.distance<12&&near.distance<outside.distance);
 const a=smoothWorldCamera(outside,near,1/60);assert(a.distance<outside.distance&&a.distance>near.distance);
});
test('indexed collision parts match linear overlap and retain original geometry',()=>{
 const p=[{min:[0,0,0],max:[5,3,5]},{min:[40,0,40],max:[42,3,44]}];
 assert.deepEqual(localBuildingParts(p,1,1,.5),[p[0]]);
 assert(pointBlocked(localBuildingParts(p,1,1,.5),1,1,1));
 assert(!pointBlocked(localBuildingParts(p,1,1,.5),1,5,1));
 assert.deepEqual(localBuildingParts(p,41,41),[p[1]]);
});
test('authoritative Eryndor start and dungeon floor contain valid DEV enemies',()=>{
 const read=n=>JSON.parse(readFileSync(new URL('../data/map-studio/'+n+'.json',import.meta.url),'utf8'));
 const d=read('chapter-01-eryndor-map2d'),t=read('chapter-01-eryndor-terrain'),defs=new Map(read('tiles').tiles.map(p=>[p.id,p]));
 const heightAt=(m,x,z)=>{let i=Math.floor(x),j=Math.floor(z),u=x-i,v=z-j,k=j*(m.width+1)+i,a=m.heights[k],b=m.heights[k+1],c=m.heights[k+m.width+1],e=m.heights[k+m.width+2];return u+v<=1?a+(b-a)*u+(c-a)*v:e+(c-e)*(1-u)+(b-e)*(1-v);};
 for(const m of [regionMap(d,t,275,209),dungeonMap({destinationId:'celestia-dungeon',type:'dungeon',name:'DEV'},1)]){
  const p={...m,tileSize:5,collision:m.tiles.map(id=>defs.get(id)?.walkable?1:0)};
  const e=planPreviewEnemies(m,p,{heightAt});
  assert(e.length>0,'No valid previews');for(const a of e){const [x,y,z]=a.position;assert(Number.isFinite(y));assert(p.collision[Math.floor(z/5)*p.width+Math.floor(x/5)]);}
  console.log('Placed on '+(m.interior?.id||'Eryndor spawn')+': '+e.length);
 }
});
