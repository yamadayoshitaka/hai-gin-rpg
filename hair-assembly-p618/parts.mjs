import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {PARTS,analyze,build,meshCheck,meshInfo,raster,quality} from '../hair-quality-p615/p615-core.mjs';
const [raw,out]=process.argv.slice(2), report=JSON.parse(fs.readFileSync(new URL('../hair-quality-p615/p615-fit-report.json',import.meta.url)));
fs.mkdirSync(out,{recursive:true});
const audit={source:'P615 original guide paths and calibrated parameters',parts:{}};
for(const part of PARTS.filter(p=>p.modes)){
 const stem=part.file.split('.')[0],meta=JSON.parse(fs.readFileSync(path.join(raw,stem+'.json'))),[width,height]=meta.analysis_size;
 const source=analyze({width,height,data:new Uint8ClampedArray(fs.readFileSync(path.join(raw,stem+'.rgba')))});
 const mode=part.id==='braid'?'braid':'locks',p=report.parts[part.id].modes[mode].params;
 const mesh=build(source,part.kind,mode,p),before=quality(mesh,source,raster(mesh,source,512)).silhouette;
 // Each existing authored lock is an independent closed ring tube. Preserve
 // every front vertex and XY projection; only round out its unobserved half.
 const back=new Float32Array(mesh.positions), groupRanges=[];
 for(const g of mesh.groups){
  const verts=[...new Set(mesh.indices.subarray(g.start,g.start+g.count))].sort((a,b)=>a-b);
  const rings=(verts.length-2)/p.sides;
  assert(Number.isInteger(rings)&&rings>=2,'unexpected tube layout: '+g.id);
  for(let j=0;j<rings;j++){
   const ring=verts.slice(j*p.sides,(j+1)*p.sides);
   const center=ring.reduce((s,i)=>s+mesh.positions[i*3+2],0)/ring.length;
   for(const i of ring){const z=mesh.positions[i*3+2];if(z<center-1e-7)back[i*3+2]=center+(z-center)*1.35;}
  }
  groupRanges.push({...g,first:verts[0],last:verts.at(-1),rings,sides:p.sides});
 }
 const improved={...mesh,positions:back};
 const topology=meshCheck(improved),after=quality(improved,source,raster(improved,source,512)).silhouette;
 assert(topology.finite&&topology.closedByEdges&&topology.degenerateTriangles===0);
 assert(Math.abs(before-after)<1e-5,'front silhouette changed');
 const pack={id:part.id,source:stem,sourceSHA:meta.source_sha256,color:source.color,positions:Array.from(back),indices:Array.from(mesh.indices),groups:groupRanges,projected:Array.from(mesh.projected),params:p};
 fs.writeFileSync(path.join(out,part.id+'.json'),JSON.stringify(pack));
 audit.parts[part.id]={source:stem,sourceSHA:meta.source_sha256,original:meshInfo(mesh),backRounded:meshInfo(improved),frontIoUBefore:before,frontIoUAfter:after,topology,backViewVerified:false};
}
fs.writeFileSync(path.join(out,'parts-audit.json'),JSON.stringify(audit,null,2));
