import assert from 'node:assert/strict';import fs from 'node:fs';import path from 'node:path';
import {parseGroom,buildGroom,DEFAULTS,GLOBAL_DEFAULTS,FRINGE_LOCKS,LOCK_DEFAULTS} from '../../p610-groom.mjs';
const root=process.argv[2],reg=JSON.parse(fs.readFileSync(path.join(root,'manifest-p608.json'))),ab=b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
for(const id of ['lucia','altea']){
 const dir=path.join(root,reg.characters[id].model.groom),m=JSON.parse(fs.readFileSync(path.join(dir,'groom.json'))),d=parseGroom(m,ab(fs.readFileSync(path.join(dir,'groom.bin'))));
 const s=structuredClone(DEFAULTS);s.fringe.length=.4;s.rear.length=.8;s.side.braidSides=true;s.side.gather=.65;
 const g=buildGroom(d,s,0,12000,false,GLOBAL_DEFAULTS,true);
 assert.equal(Object.values(g).reduce((n,x)=>n+x.count,0),12000);
 for(const [k,p] of Object.entries(g)){assert(p.position.every(Number.isFinite),k);assert(p.index.every(i=>i<p.position.length/3),k)}
 assert(g.rear.count>1000&&g.rear.coverTiles>Math.floor(m.rings*.86)*m.azimuth_count*.24,'rear geometry and full rear roots');
 for(const k of FRINGE_LOCKS)assert(g[k].count>0,k+' absent');
 const k=FRINGE_LOCKS[0],q=buildGroom(d,s,0,12000,false,{...GLOBAL_DEFAULTS,fringeLocks:{[k]:{...LOCK_DEFAULTS[k],tipCurve:.9,angle:25,taper:.99}}},true);
 assert.notDeepEqual(q[k].position,g[k].position);
 for(const other of FRINGE_LOCKS.filter(x=>x!==k))assert.deepEqual(q[other].position,g[other].position);
 const zero=buildGroom(d,s,0,12000,false,{...GLOBAL_DEFAULTS,fringeLocks:{[k]:{length:0}}},true);
 assert.equal(zero[k].position.length,0);assert(zero.rear.count===g.rear.count);
 console.log('P610_TEST',id,JSON.stringify({rearStrands:g.rear.count,rearTiles:g.rear.coverTiles,fringe:Object.fromEntries(FRINGE_LOCKS.map(k=>[k,g[k].count])),visualApproved:false}));
}
