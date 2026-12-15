import assert from 'node:assert/strict';
import fs from 'node:fs';import path from 'node:path';
import {analyzeHair,initialFromViews} from '../../p606-auto-analysis.mjs';
import {DEFAULTS,GLOBAL_DEFAULTS,PARTS,parseGroom,buildGroom} from '../../p604-groom.mjs';
import {verifyGLB,sha256} from '../../p606-hair-registry.mjs';
const root=process.argv[2],raw=process.argv[3],reg=JSON.parse(fs.readFileSync(path.join(root,'manifest.json')));
const buf=a=>a.buffer.slice(a.byteOffset,a.byteOffset+a.byteLength);
const w=128,h=128,p=new Uint8ClampedArray(w*h*4);let trueMask=0;
for(let y=0;y<h;y++)for(let x=0;x<w;x++){const i=(y*w+x)*4,inside=((x-64)/44)**2+((y-55)/47)**2<1&&!(y>51&&Math.abs(x-64)<17);const v=inside?165+24*Math.sin(x*1.7+y*.2):50;trueMask+=inside?1:0;p.set([v,v*.95,v*.84,255],i)}
const s=analyzeHair({data:p,width:w,height:h});assert(s.bounds.n>trueMask*.7&&s.bounds.n<trueMask*1.2);assert.equal(s.mask[75*w+64],0);
let checked=0;
for(const [id,e] of Object.entries(reg.characters)){
 if(!e.model?.groom)continue;
 const dir=path.join(root,e.model.groom),meta=JSON.parse(fs.readFileSync(path.join(dir,'groom.json')));assert.equal(meta.character,id);
 const head=buf(fs.readFileSync(path.join(root,e.model.skinhead)));verifyGLB(head);assert.match(await sha256(head),/^[0-9a-f]{64}$/);
 const d=parseGroom(meta,buf(fs.readFileSync(path.join(dir,'groom.bin')))),analysis={};
 for(const view of ['front','left','right','back']){
  const a=new Uint8ClampedArray(fs.readFileSync(path.join(raw,id+'-'+view+'.rgba'))),prior=new Uint8Array(fs.readFileSync(path.join(raw,id+'-'+view+'.mask')));
  const q=analyzeHair({data:a,width:128,height:128},prior);
  assert(q.mask.reduce((x,y)=>x+y,0)>20);analysis[view]=q;
 }
 const init=initialFromViews(analysis,meta,DEFAULTS,GLOBAL_DEFAULTS,id);
 for(const v of Object.values(init.cal))assert(Number.isFinite(v.scale)&&v.scale>=25);
 const g=buildGroom(d,init.settings,init.parting,1800,false,init.global);
 assert.equal(PARTS.reduce((n,k)=>n+g[k].count,0),1800);
 for(const k of PARTS){assert(g[k].position.every(Number.isFinite));assert(g[k].index.every(i=>i<g[k].position.length/3))}
 console.log('P606_SOURCE_TEST',id,JSON.stringify({masks:Object.fromEntries(Object.entries(analysis).map(([k,v])=>[k,v.bounds])),lengths:Object.fromEntries(PARTS.map(k=>[k,init.settings[k].length])),likelyTie:init.likelyTie}));checked++;
}
assert(checked>=2,'Both Lucia and Altea must have original head/groom');
console.log('P606 tests passed; no visual approval');
