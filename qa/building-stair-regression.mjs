import assert from 'node:assert/strict';
import {buildingGround,buildingBlocked,buildingCollision} from '../src/map-studio-buildings.mjs';
const stairs=Array.from({length:8},(_,i)=>({min:[i*.4,0,-1],max:[(i+1)*.4,(i+1)*.2,1],walkable:true}));
let feet=0;
for(let i=0;i<8;i++){const x=i*.4+.2;const y=buildingGround(stairs,x,0,0,feet);assert.ok(Math.abs(y-(i+1)*.2)<1e-8);assert.equal(buildingBlocked(stairs,x,0,y,.1,1.7),false);feet=y;}
for(let i=7;i>=0;i--){const y=buildingGround(stairs,i*.4+.2,0,0,feet);assert.ok(Math.abs(y-(i+1)*.2)<1e-8);feet=y;}
const ramp={min:[0,0,-1],max:[4,1,1],walkable:true,top:{x:2,y:.5,z:0,ux:4,uy:1,uz:0,vx:0,vy:0,vz:2,det:8}};
feet=0;
for(let x=.1;x<4;x+=.1){const y=buildingGround([ramp],x,0,0,feet);assert.ok(Math.abs(y-x/4)<1e-8);assert.equal(buildingBlocked([ramp],x,0,y,.1,1.7),false);feet=y;}
assert.equal(buildingBlocked([{min:[0,0,-1],max:[1,.2,1],walkable:false}],.5,0,0,.1,1.7),true);
console.log('Stair and slope surface regression passed');

const corners=[];for(const x of [-2,2])for(const y of [0,2])for(const z of [-.1,.1])corners.push([x,y,z]);
const wall=buildingCollision({placements:[{id:'wall',objectId:'wall',position:[0,0,0],yaw:Math.PI/4,scale:1}],definitions:{wall:{leaves:[{shape:'box',path:'body',collision:{walkable:false},corners,matrix:[4,0,0,0,0,2,0,0,0,0,.2,0,0,1,0,1]}]}}});
assert.ok(wall[0].footprint);
assert.equal(buildingBlocked(wall,1,1,0,.2,1.7),false);
assert.equal(buildingBlocked(wall,1,-1,0,.2,1.7),true);
console.log('Rotated wall collision regression passed');
