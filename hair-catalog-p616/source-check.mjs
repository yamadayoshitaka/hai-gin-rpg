import fs from 'node:fs';import {analyze,build,quality,raster,meshCheck,meshInfo} from './p615-core.mjs';import {normalizeSource,rgb} from './geometry.mjs';
const [dir,raw]=process.argv.slice(2),path=dir+'/source-parts.json',d=JSON.parse(fs.readFileSync(path)),audit=[];
for(const t of d.parts){if(!t.geometryAvailable)continue;try{
 const n=t.p615Mode?768:384,original=new Uint8ClampedArray(fs.readFileSync(raw+'/'+t.id+'.rgba'));if(original.length!==n*n*4)throw Error('image size');
 let a,mesh;if(t.p615Mode){a=analyze({width:n,height:n,data:original},15);mesh=build(a,t.p615Part,t.p615Mode,t.p615Params)}else{
 const mask=new Uint8ClampedArray(original.length);for(let i=0;i<mask.length;i+=4){mask.set(original[i+3]>120?[215,175,120,255]:[150,150,150,255],i)}a=analyze({width:n,height:n,data:mask},15);a.data=original;for(let i=0;i<a.lum.length;i++)a.lum[i]=.2126*original[i*4]+.7152*original[i*4+1]+.0722*original[i*4+2];if(t.analysis?.sourceColor)a.color=rgb(t.analysis.sourceColor).map(x=>x*255);
 mesh=build(a,t.role==='braid'?'braid':t.role==='bun'?'bun':'fringe',t.role==='braid'?'braid':'relief',{grid:100,segments:64,sides:12,depth:.14,arch:.08,turns:4.5});}
 const q=meshCheck(mesh),fit=normalizeSource(mesh,t.role),nq=meshCheck(fit),score=quality(mesh,a,raster(mesh,a,t.p615Mode?512:256));if(!q.finite||!q.closedByEdges||q.degenerateTriangles||!nq.finite||!nq.closedByEdges||nq.degenerateTriangles||!Number.isFinite(score.geometry2D))throw Error('invalid topology or empty projection');
 t.meshAudit={projection:score.geometry2D,silhouette:score.silhouette,triangles:meshInfo(mesh).triangles,closedByEdges:true,independent3DFidelity:null,assemblyFit:null};
 audit.push({id:t.id,...t.meshAudit}); 
 }catch(e){if(t.p615Mode)throw e;t.geometryAvailable=false;t.rejection=e.message;d.blocked.push(t.id);audit.push({id:t.id,rejected:e.message})}}
d.summary.geometryCandidates=d.parts.filter(t=>t.geometryAvailable).length;d.summary.blockedMasks=d.parts.length-d.summary.geometryCandidates;fs.writeFileSync(path,JSON.stringify(d,null,2));fs.writeFileSync(dir+'/source-mesh-audit.json',JSON.stringify(audit,null,2));console.log('P616_SOURCE_MESH',d.summary);
