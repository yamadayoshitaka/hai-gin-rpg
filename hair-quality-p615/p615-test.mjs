import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {PARTS,DEFAULTS,analyze,evaluate,candidateList,meshInfo,meshCheck} from './p615-core.mjs';
const folder=process.argv[2]||'test', out=process.argv[3]||'p615-fit-report.json';
const report={schema:'p615-quality-1',note:'Single-reference projection metrics only. Source-projected color is not independent material accuracy. Full 3D fidelity not measurable without independent calibrated views.',parts:{}};
const scalar=q=>Object.fromEntries(Object.entries(q).filter(([k,v])=>!ArrayBuffer.isView(v)));
for(const part of PARTS.filter(p=>p.modes)){
 const stem=part.file.split('.')[0],meta=JSON.parse(fs.readFileSync(path.join(folder,stem+'.json'))),[width,height]=meta.analysis_size,data=new Uint8ClampedArray(fs.readFileSync(path.join(folder,stem+'.rgba'))),a=analyze({width,height,data},DEFAULTS.threshold);
 assert(a.mask.reduce((s,v)=>s+v,0)>1000);assert(a.mask.reduce((s,v)=>s+v,0)<width*height*.85);
 const modes={};for(const mode of part.modes){
  const base=evaluate(a,part.kind,mode,DEFAULTS,256);let best=base,trial=0;
  for(let round=0;round<2;round++){const seed=round?best.params:DEFAULTS;for(const p of candidateList(part.kind,mode,seed)){const r=evaluate(a,part.kind,mode,p,256);trial++;if(r.metrics.geometry2D>best.metrics.geometry2D+1e-6)best=r}}
  const final=evaluate(a,part.kind,mode,best.params,512);assert(final.mesh.positions.every(Number.isFinite));assert(final.mesh.indices.every(i=>i<final.mesh.positions.length/3));assert(meshInfo(final.mesh).depth>.01);assert(final.metrics.overall===null);assert(final.metrics.unseen3D===null);const qc=meshCheck(final.mesh);assert(qc.closedByEdges&&qc.finite&&qc.degenerateTriangles===0,part.id+' '+mode+' mesh topology '+JSON.stringify(qc));
  if(mode==='braid')assert.equal(final.mesh.groups.length,3);if(mode==='locks')assert(final.mesh.groups.length>=6);
  modes[mode]={initial:scalar(base.metrics),fit:scalar(best.metrics),final:scalar(final.metrics),params:best.params,trials:trial,mesh:meshInfo(final.mesh),topology:meshCheck(final.mesh)};console.log('P615',part.id,mode,'initial',base.metrics.geometry2D.toFixed(4),'fit',best.metrics.geometry2D.toFixed(4),'final512',final.metrics.geometry2D.toFixed(4),'IoU',final.metrics.silhouette.toFixed(4),'flow',final.metrics.flow?.toFixed(4),JSON.stringify(meshInfo(final.mesh)));
  // Retain actual triangle render for visual review (RGBA, no input image copied over background).
  fs.writeFileSync(path.join(folder,part.id+'-'+mode+'.rgba'),final.render.rgba);
 }
 report.parts[part.id]={source:meta,modes,qualityScope:'visible reference direction only'};
}
fs.writeFileSync(out,JSON.stringify(report,null,2));
