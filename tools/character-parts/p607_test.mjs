import assert from 'node:assert/strict';import fs from 'node:fs';import path from 'node:path';
import {parseGroom,buildGroom,DEFAULTS,PARTS} from '../../p607-groom.mjs';
import {analyzeHair,initialFromViews} from '../../p607-auto-analysis.mjs';
const root=process.argv[2],raw=process.argv[3],m=JSON.parse(fs.readFileSync(path.join(root,'manifest-p607.json')));const ab=b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
for(const id of ['lucia','altea']){
 const e=m.characters[id],dir=path.join(root,e.model.groom),meta=JSON.parse(fs.readFileSync(path.join(dir,'groom.json')));assert.equal(meta.character,id);
 const d=parseGroom(meta,ab(fs.readFileSync(path.join(dir,'groom.bin')))),analysis={};
 for(const v of ['front','left','right','back']){
  assert.equal(e.hair.views[v].source_kind,'assy');assert.equal(e.hair.views[v].sha256,e.face.slots[e.hair.views[v].source_slot].sha256);
  const a=new Uint8ClampedArray(fs.readFileSync(path.join(raw,id+'-'+v+'.rgba'))),mask=new Uint8Array(fs.readFileSync(path.join(raw,id+'-'+v+'.mask')));
  const q=analyzeHair({data:a,width:128,height:128},mask,true);assert.deepEqual(q.mask,mask);assert(q.bounds.n>128*128*.07&&q.bounds.y1-q.bounds.y0>128*.23,id+' '+v+' incomplete hair mask');analysis[v]=q;
 }
 const init=initialFromViews(analysis,meta,DEFAULTS,{},id),st=init.settings;
 st.side.length=Math.max(.35,st.side.length);Object.assign(st.side,{braidSides:true,gather:.76,braidWidth:.045,braidPitch:7,braidStart:.35,braidHeight:.68,tieY:.58,tieX:0,arrange:'loose',cut:'natural'});
 const a=buildGroom(d,st,0,12000,false),b=buildGroom(d,{...st,side:{...st.side,braidSides:false,gather:0}},0,12000,false);
 assert(a.side.braidLeft>0&&a.side.braidRight>0&&a.side.gathered>0);
 assert.notDeepEqual(a.side.position,b.side.position);
 for(const k of PARTS){assert(a[k].position.every(Number.isFinite));assert(a[k].index.every(i=>i<a[k].position.length/3));if(k!=='side')assert.deepEqual(a[k].position,b[k].position)}
 const t=buildGroom(d,{...st,side:{...st.side,tieY:.7}},0,12000,false);assert.notDeepEqual(t.side.position,a.side.position);
 console.log('P607_TEST',id,JSON.stringify({left:a.side.braidLeft,right:a.side.braidRight,gathered:a.side.gathered,source:'assy',visualApproved:false}));
}
