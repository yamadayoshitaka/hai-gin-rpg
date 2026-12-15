import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const viewer=readFileSync('stage-asset-viewer.html','utf8');
const studio=readFileSync('body-action-studio.html','utf8');
function between(a,b){const i=viewer.indexOf(a),j=viewer.indexOf(b,i);assert.ok(i>=0&&j>i,a);return viewer.slice(i,j);}
const plan=vm.runInNewContext(between('function castleSlabPlan','function carveCastleSlab')+';castleSlabPlan');
const route=vm.runInNewContext(between('function castleGridPath','let guardNavCache')+';castleGridPath');
const box=(x0,z0,x1,z1)=>({min:{x:x0,z:z0},max:{x:x1,z:z1}});
const area=p=>p.reduce((s,[x0,x1,z0,z1])=>s+(x1-x0)*(z1-z0),0);
for(const [hole,expected] of [[box(4,4,6,6),96],[box(-2,-2,2,2),96],[box(0,0,10,10),0],[box(0,0,5,10),50]]){
 const parts=plan(box(0,0,10,10),hole);assert.equal(area(parts),expected);
 for(const [x0,x1,z0,z1] of parts)assert.ok(x1>x0&&z1>z0);
}
assert.equal(plan(box(0,0,10,10),box(11,0,12,2)).length,0);
const p=route({x:0,z:0},{x:4,z:0},(x,z)=>x>=0&&x<=4&&z>=0&&z<=2&&!(x===2&&z<2));
assert.equal(p.length,8);assert.equal(p.at(-1).x,4);assert.equal(p.at(-1).z,0);assert.ok(p.every(q=>!(q.x===2&&q.z<2)));
assert.equal(route({x:0,z:0},{x:4,z:0},()=>false).length,0);
const direct=route({x:0,z:0},{x:3,z:0},()=>true);assert.equal(direct.length,3);
assert.ok(route({x:0,z:0},{x:100,z:0},()=>true,5).length<=5);
for(const s of ['cover_idle','cover_left','cover_right','cover_peek_left','cover_peek_right','crouch_idle','crouch_walk']){assert.ok(viewer.includes(s));assert.ok(studio.includes(s));}
for(const s of ['floorHoles','wallHoles','carveCastleFloor','carveCastleWall','stageStealthAudit','guardPathBudget=1','castle-player-motion-v2','stealthOccluders','playerActuallyMoving','peekHeld=false'])assert.ok(viewer.includes(s),s);
const pairs=vm.runInNewContext(between('function castleDebrisPairs','let lastDebrisSound')+';castleDebrisPairs');
const rate=vm.runInNewContext(between('function castleMotionRate','function castleFoot')+';castleMotionRate');
const points=[{x:-.01,y:0,z:0},{x:.08,y:0,z:0},{x:9,y:0,z:0},{x:9,y:.1,z:0}];
assert.equal(JSON.stringify(pairs(points)),JSON.stringify([[0,1],[2,3]]));
assert.equal(pairs([]).length,0);
assert.equal(rate(0,1,1),.45);assert.equal(rate(1,1,1),1);assert.equal(rate(10,1,1),1.65);
for(const s of ['stageQualityControl','originalStageLayers','castleSuspicionMeter','playerGroundSpeed','d.navRevision!==castleNavRevision','debrisFloorAt'])assert.ok(viewer.includes(s),s);
console.log('Castle runtime: slab area, bounded obstacle paths, debris pairs, locomotion rate and integration contracts passed.');
