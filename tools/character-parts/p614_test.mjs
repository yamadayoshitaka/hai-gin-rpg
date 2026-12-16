import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {recognizeReviewed,segmentReviewed,measurements,sourceTopology,applyReviewed,reviewedConstraint,reviewedGuides,reviewedCalibration,longPartGuides,applySourceLengths,VIEWS} from '../../p614-part-analysis.mjs';
import {compareParts} from '../../p614-part-score.mjs';
import {buildGroom,parseGroom,DEFAULTS,GLOBAL_DEFAULTS} from '../../p614-groom.mjs';
import {analyzeHair,initialFromViews} from '../../p608-auto-analysis.mjs';
import {validTopology,topologyScore} from '../../p613-topology.mjs';
const directory=process.argv[2],root=process.argv[3];
const ab=b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
const read=(c,v)=>{const p=path.join(directory,c+'-'+v);return {high:{width:512,height:512,data:new Uint8ClampedArray(fs.readFileSync(p+'.rgba'))},highRect:JSON.parse(fs.readFileSync(p+'.json')),highMask:new Uint8Array(fs.readFileSync(p+'.mask'))}};
const refs=Object.fromEntries(['lucia','altea'].map(id=>[id,Object.fromEntries(VIEWS.map(v=>[v,read(id,v)]))]));
assert.equal(recognizeReviewed({...refs.lucia,back:refs.altea.back}).verified,false,'mixed sources must not pass');
assert.equal(recognizeReviewed({...refs.lucia,back:null}).verified,false);
const originalOrientation=recognizeReviewed(refs.altea);const reversedOrientation=recognizeReviewed({...refs.altea,left:refs.altea.right,right:refs.altea.left});assert(originalOrientation.verified&&reversedOrientation.verified);assert.notEqual(reversedOrientation.viewMap.left,originalOrientation.viewMap.left,'swapping sides must invert the matched view');
for(const id of ['lucia','altea']){
 const match=recognizeReviewed(refs[id]);console.log('P614_SOURCE',id,JSON.stringify(match.distances));assert.equal(match.profile?.id,id,'source content mismatch');
 const profile=match.profile,hi=Object.fromEntries(VIEWS.map(v=>[v,{width:512,height:512,mask:refs[id][v].highMask}]));
 const parts=segmentReviewed(profile,refs[id],hi,match.viewMap),m=measurements(parts);console.log('P614_PARTS',id,JSON.stringify(m));
 for(const k of ['fringe','antenna','braid','bun','accessory'])assert(VIEWS.some(v=>m[v][k].pixels>100),id+' missing '+k);
 if(id==='lucia')assert(m.back.rearFree.pixels>100);
 assert.equal(profile.mode,id==='lucia'?'half':'bun');assert.equal(profile.fringe,id==='lucia'?'flat':'center');
 if(!root)continue;
 const registry=JSON.parse(fs.readFileSync(path.join(root,'manifest-p608.json'))),dir=path.join(root,registry.characters[id].model.groom),meta=JSON.parse(fs.readFileSync(path.join(dir,'groom.json'))),d=parseGroom(meta,ab(fs.readFileSync(path.join(dir,'groom.bin'))));
 // Actual source-derived analysis, not fixed all-white fixtures.
 const low=Object.fromEntries(VIEWS.map(v=>{const r=refs[id][v],a=new Uint8ClampedArray(128*128*4),p=new Uint8Array(128*128);for(let y=0;y<128;y++)for(let x=0;x<128;x++){const i=(y*128+x),k=(y*4*512+x*4);a.set(r.high.data.slice(k*4,k*4+4),i*4);p[i]=r.highMask[k]}return [v,analyzeHair({data:a,width:128,height:128},p,true)]}));
 const init=initialFromViews(low,meta,DEFAULTS,GLOBAL_DEFAULTS,id);init.cal=reviewedCalibration(profile,refs[id],match.viewMap);const topo=sourceTopology(profile,init.settings,init.global,parts,init.cal,refs[id]);
 applySourceLengths(profile,init.settings,parts,init.cal);applyReviewed(profile,init.settings,init.global,topo);
 init.global.sourceGuides={...reviewedGuides(profile,refs[id].front.highRect,init.cal.front,meta,parts,init.cal,match.sourceViewSwap),...longPartGuides(parts,init.cal,match.sourceViewSwap)};assert(init.global.sourceGuides.antennaLeft&&init.global.sourceGuides.antennaRight);if(id==='lucia')assert(init.global.sourceGuides.rearFreeLeft&&init.global.sourceGuides.rearFreeRight);
 assert(reviewedConstraint(profile,init.settings,init.global));assert(validTopology(init.settings,init.global,topo));
 const wrong=structuredClone(init.settings);wrong.fringe.fringeStyle=id==='lucia'?'center':'flat';assert(!reviewedConstraint(profile,wrong,init.global));
 wrong.fringe.fringeStyle=profile.fringe;wrong.rear.arrange='loose';assert(!reviewedConstraint(profile,wrong,init.global));
 const gen=buildGroom(d,init.settings,init.parting,2400,true,init.global);
 const ts=topologyScore(gen,topo.mode);console.log('P614_GEOMETRY',id,JSON.stringify(ts));assert(ts.valid);
 assert(gen.rear.strandParts.includes('bun'));assert.equal(gen.rear.strandParts.includes('rearFree'),id==='lucia');
 assert(gen.side.strandParts.includes('braid'));for(const g of Object.values(gen)){assert.equal(g.strandParts.length,g.count);assert(g.position.every(Number.isFinite))}
 if(id==='lucia'){for(let i=0;i<110;i++){const x=buildGroom(d,init.settings,init.parting,100,true,{...init.global,bunRadius:.1+.005*(i%10)});for(const g of Object.values(x))assert(g.position.every(Number.isFinite),'candidate '+i)}}
 const score=compareParts(gen,meta,init.cal,parts,match.sourceViewSwap);assert(Number.isFinite(score.mean));assert(score.measuredPartViews>=4);console.log('P614_COMPARE',id,JSON.stringify(score));
}
