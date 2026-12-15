import test from 'node:test';
import assert from 'node:assert/strict';
import {groundSealRects,containsXZ,safeTravelPosition,basementPortalRect,repairSupport,basementSideClearance} from '../src/world-travel-safety.mjs';
test('castle seam fills all unprotected exterior and preserves overlapping floor and portal footprints',()=>{const area=[0,20,0,20],cuts=[[4,8,3,11],[6,14,8,14]],r=groundSealRects(area,cuts,3);for(let x=.25;x<20;x+=.5)for(let z=.25;z<20;z+=.5)assert.equal(r.some(a=>containsXZ(a,x,z)),!cuts.some(a=>containsXZ(a,x,z)));assert.ok(r.length<20);});
test('river remains open and town seams covered',()=>{const r=groundSealRects([-57,57,0,156],[[-57,57,60,66]],6);assert.ok(r.some(a=>containsXZ(a,40,59)));assert.ok(r.some(a=>containsXZ(a,40,67)));assert.ok(!r.some(a=>containsXZ(a,40,63)));});
test('warp searches only valid bounded destinations and refuses water or invalid coordinates',()=>{assert.deepEqual(safeTravelPosition(5,8,()=>2),{x:5,y:2,z:8});assert.deepEqual(safeTravelPosition(0,0,(x,z)=>x>2?3:null,4),{x:3,y:3,z:0});assert.equal(safeTravelPosition(0,0,()=>null,2),null);assert.equal(safeTravelPosition(NaN,0,()=>0),null);});

test('entire basement flight is excluded even when every lower step is below repair plane',()=>{
 const area=[0,20,0,20];
 const boxes=Array.from({length:24},(_,i)=>({min:{x:8,y:-.18*i-.2,z:2+i*.3},max:{x:10,y:-.18*i,z:2+(i+1)*.3}}));
 const portals=boxes.map(b=>basementPortalRect('stair_step',b));
 assert.ok(portals.every(Boolean));assert.equal(basementPortalRect('stone_floor',boxes[0]),null);
 const r=groundSealRects(area,portals,3);
 for(const b of boxes){const x=(b.min.x+b.max.x)/2,z=(b.min.z+b.max.z)/2;assert.ok(!r.some(a=>containsXZ(a,x,z)));assert.equal(repairSupport(r,portals,x,z,0),null);}
 assert.equal(repairSupport(r,portals,2,2,0),-.13);
 assert.equal(repairSupport(r,portals,2,2,-4),null);
 assert.ok(r.some(a=>containsXZ(a,2,2)));
});

test('basement stair side strip is cut from visible repair and collision support',()=>{
 const portal={name:'stair_step',rect:[8,10,4,12],y:-.5};
 const upper={name:'stair_step',rect:[2,3,2,3],y:5};
 const cuts=[portal.rect,...basementSideClearance([portal,upper])];
 const r=groundSealRects([0,20,0,20],cuts,3);
 for(const x of [7.3,8.5,10.7]){assert.equal(r.some(a=>containsXZ(a,x,8)),false);assert.equal(repairSupport(r,cuts,x,8,0),null);}
 assert.equal(repairSupport(r,cuts,6,8,0),-.13);
 assert.equal(basementSideClearance([upper]).length,0);
});
