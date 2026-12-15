import assert from 'node:assert/strict';import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
import {parseGroom,buildGroom,DEFAULTS,GLOBAL_DEFAULTS,PARTS} from '../../p609-groom.mjs';
import {shapeScalp,baseGeometry,shortGeometry,BASE_FIELDS} from '../../p609-base.mjs';
const root=process.argv[2],out=process.argv[3],reg=JSON.parse(fs.readFileSync(path.join(root,'manifest-p608.json'))),ab=b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
fs.mkdirSync(out,{recursive:true});
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
function glb(name,g,c){
 const p=Buffer.from(g.position.buffer,g.position.byteOffset,g.position.byteLength),i=Buffer.from(g.index.buffer,g.index.byteOffset,g.index.byteLength),n=g.position.length/3,lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];for(let k=0;k<g.position.length;k++){lo[k%3]=Math.min(lo[k%3],g.position[k]);hi[k%3]=Math.max(hi[k%3],g.position[k])}
 const doc={asset:{version:'2.0',generator:'P609'},scene:0,scenes:[{nodes:[0]}],nodes:[{name,mesh:0}],meshes:[{primitives:[{attributes:{POSITION:0},indices:1,material:0}]}],materials:[{doubleSided:true,pbrMetallicRoughness:{baseColorFactor:c,metallicFactor:0,roughnessFactor:1},extensions:{KHR_materials_unlit:{}}}],extensionsUsed:['KHR_materials_unlit'],accessors:[{bufferView:0,componentType:5126,count:n,type:'VEC3',min:lo,max:hi},{bufferView:1,componentType:5125,count:g.index.length,type:'SCALAR'}],bufferViews:[{buffer:0,byteOffset:0,byteLength:p.length,target:34962},{buffer:0,byteOffset:p.length,byteLength:i.length,target:34963}],buffers:[{byteLength:p.length+i.length}]};
 let j=Buffer.from(JSON.stringify(doc));j=Buffer.concat([j,Buffer.alloc((4-j.length%4)%4,32)]);const a=Buffer.alloc(20),b=Buffer.alloc(8);a.write('glTF');a.writeUInt32LE(2,4);a.writeUInt32LE(28+j.length+p.length+i.length,8);a.writeUInt32LE(j.length,12);a.write('JSON',16);b.writeUInt32LE(p.length+i.length,0);b.write('BIN\0',4);fs.writeFileSync(path.join(out,name+'.glb'),Buffer.concat([a,j,b,p,i]));
}
for(const id of ['lucia','altea']){
 const e=reg.characters[id],dir=path.join(root,e.model.groom),head=path.join(root,e.model.skinhead),sha=hash(head),m=JSON.parse(fs.readFileSync(path.join(dir,'groom.json'))),d=parseGroom(m,ab(fs.readFileSync(path.join(dir,'groom.bin'))));assert.equal(m.character,id);
 const settings=structuredClone(DEFAULTS);settings.fringe.length=.4;settings.side.braidSides=true;settings.side.gather=.65;settings.side.braidStart=.35;settings.side.cut='natural';
 const g0=structuredClone(GLOBAL_DEFAULTS),base=shapeScalp(d,g0,12000),geom=baseGeometry(base),H=m.head_height,R=m.rings,A=m.azimuth_count,edge=3*(1+(R-1)*A),oldCrown=d.surface[1],newCrown=base.surface[1],oldEdge=d.surface[edge+1],newEdge=base.surface[edge+1];
 assert(geom.position.every(Number.isFinite)&&geom.index.every(x=>x<geom.position.length/3));assert.equal(geom.position.length,7681*3);assert.equal(geom.index.length/3,15200);
 assert(newEdge>oldEdge+.012*H,'forehead did not rise '+id);
 if(id==='altea')assert(newCrown>oldCrown+.07*H,'rounded cap too low');
 const raised=shapeScalp(d,{...g0,forehead:1,hairlineHeight:1},12000);assert(raised.surface[edge+1]>newEdge+.015*H);
 const short=shortGeometry(base,12000);assert(short.position.every(Number.isFinite)&&short.index.every(i=>i<short.position.length/3));
 const g=buildGroom(d,settings,0,12000,false,g0,true);const count=Object.values(g).reduce((n,p)=>n+p.count,0);assert.equal(count,12000);
 for(const [k,p] of Object.entries(g)){assert(p.count>0,k+' missing');assert(p.position.every(Number.isFinite),k);assert(p.index.every(i=>i<p.position.length/3),k)}
 const independent=(key,value,part,other)=>{const q=buildGroom(d,settings,0,12000,false,{...g0,[key]:value},true);assert.notDeepEqual(q[part].position,g[part].position,key);assert.deepEqual(q[other].position,g[other].position,key+' changed other side')};
 independent('fringeLeftAngle',-60,'fringeLeftTop','fringeRightTop');independent('fringeRightCurve',-.8,'fringeRightTop','fringeLeftTop');independent('braidLeftWidth',.08,'braidLeft','braidRight');independent('braidRightPitch',3,'braidRight','braidLeft');
 const zero=buildGroom(d,settings,0,12000,false,{...g0,fringeLeftLength:0},true);assert.equal(zero.fringeLeftTop.position.length,0);assert(zero.fringeRightTop.count>0);
 const off=buildGroom(d,settings,0,12000,false,{...g0,braidLeftEnabled:false},true);assert.equal(off.braidLeft.count,0);assert(off.braidRight.count>0);
 assert.equal(hash(head),sha);
 const c=id==='lucia'?[.68,.72,.78,1]:[.56,.38,.25,1];glb(id+'_P609_base',geom,c);
 const audit={id,headSHA:sha,headUnchanged:true,baseVertices:geom.position.length/3,baseTriangles:geom.index.length/3,crownLiftH:(newCrown-oldCrown)/H,foreheadLiftH:(newEdge-oldEdge)/H,counts:Object.fromEntries(Object.entries(g).map(([k,p])=>[k,p.count])),independentGeometry:true,visualApproved:false};fs.writeFileSync(path.join(out,id+'-audit.json'),JSON.stringify(audit,null,2));console.log('P609_TEST',JSON.stringify(audit));
}
