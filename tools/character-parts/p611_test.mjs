import assert from 'node:assert/strict';import fs from 'node:fs';import path from 'node:path';
import {parseGroom,buildGroom,DEFAULTS,GLOBAL_DEFAULTS,FRINGE_LOCKS,LOCK_DEFAULTS} from '../../p611-groom.mjs';
import {splineSample,resampleSpline} from '../../p611-spline.mjs';
import {measureForehead,fitForehead} from '../../p611-landmarks.mjs';
const controls=[[0,0,0],[.1,.2,0],[.25,.4,.1],[.5,.3,.2],[.55,.1,.2],[.6,0,.1]];const pathPoints=resampleSpline(controls,25);assert.deepEqual(pathPoints[0],controls[0]);assert(Math.hypot(...pathPoints.at(-1).map((x,k)=>x-controls.at(-1)[k]))<1e-8);for(let i=1;i<5;i++){const t=i/5,e=1e-5,p=splineSample(controls,t),l=splineSample(controls,t-e),r=splineSample(controls,t+e);assert(Math.hypot(...p.map((x,k)=>(x-l[k])-(r[k]-x)))/e<.01)}
const measure=measureForehead([0,1,2].map(i=>({hairline:[20+i*20,30],brow:[20+i*20,45]})),{scale:100,y:10});assert.equal(measure.ratio,.15);
const root=process.argv[2],reg=JSON.parse(fs.readFileSync(path.join(root,'manifest-p608.json'))),ab=b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
for(const id of ['lucia','altea']){
 const dir=path.join(root,reg.characters[id].model.groom),m=JSON.parse(fs.readFileSync(path.join(dir,'groom.json'))),d=parseGroom(m,ab(fs.readFileSync(path.join(dir,'groom.bin'))));
 const s=structuredClone(DEFAULTS);s.fringe.length=.4;s.rear.length=.8;s.side.braidSides=true;s.side.gather=.65;
 const g=buildGroom(d,s,0,12000,false,GLOBAL_DEFAULTS,true);
 assert.equal(Object.values(g).reduce((n,x)=>n+x.count,0),12000);
 for(const [k,p] of Object.entries(g)){assert(p.position.every(Number.isFinite),k);assert(p.index.every(i=>i<p.position.length/3),k)}
 assert(g.rear.count>1000&&g.rear.coverTiles>Math.floor(m.rings*.86)*m.azimuth_count*.24,'rear geometry and full rear roots');
 for(const k of FRINGE_LOCKS)assert(g[k].count>0,k+' absent');
 for(const k of FRINGE_LOCKS){const guide=g[k].guides[k];assert.equal(guide.control.length,6);assert.equal(guide.path.length,25);assert(guide.path.flat().every(Number.isFinite));const a=guide.path[0],b=guide.path.at(-1),p=guide.path[12];const u=b.map((v,i)=>v-a[i]),v=p.map((v,i)=>v-a[i]);assert(Math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])>m.head_height*m.head_height*.0001,'straight guide '+k)}
 const f=fitForehead(d,GLOBAL_DEFAULTS,measure);assert(Number.isFinite(f.error));
 const k=FRINGE_LOCKS[0],q=buildGroom(d,s,0,12000,false,{...GLOBAL_DEFAULTS,fringeLocks:{[k]:{...LOCK_DEFAULTS[k],tipCurve:.9,angle:25,taper:.99}}},true);
 assert.notDeepEqual(q[k].position,g[k].position);
 for(const other of FRINGE_LOCKS.filter(x=>x!==k))assert.deepEqual(q[other].position,g[other].position);
 const zero=buildGroom(d,s,0,12000,false,{...GLOBAL_DEFAULTS,fringeLocks:{[k]:{length:0}}},true);
 assert.equal(zero[k].position.length,0);assert(zero.rear.count===g.rear.count);
 const off=Array.from({length:6},()=>[0,0,0]);off[3]=[.09,0,0];const moved=buildGroom(d,s,0,12000,false,{...GLOBAL_DEFAULTS,guideOffsets:{[k]:off}},true);assert.notDeepEqual(moved[k].position,g[k].position);assert.deepEqual(moved[FRINGE_LOCKS[1]].position,g[FRINGE_LOCKS[1]].position);
 console.log('P611_TEST',id,JSON.stringify({rearStrands:g.rear.count,rearTiles:g.rear.coverTiles,fringe:Object.fromEntries(FRINGE_LOCKS.map(k=>[k,g[k].count])),visualApproved:false}));
}
