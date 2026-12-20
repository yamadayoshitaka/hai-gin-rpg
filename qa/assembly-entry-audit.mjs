import {readFileSync} from 'node:fs';
const {objects}=JSON.parse(readFileSync(new URL('../data/map-studio/objects.json',import.meta.url),'utf8'));
const findings=[],missingEntrances=[];
let checked=0;
for(const o of objects){
 const d=o.design;if(!d?.parts)continue;if(/house|castle|tower/i.test(o.id)&&!(d.mapFeatures??[]).some(f=>f.type==='entrance'))missingEntrances.push(o.id);
 for(const f of d.mapFeatures??[]){
  if(f.type!=='entrance'||!Array.isArray(f.position))continue;
  checked++;
  const [x,y,z]=f.position;
  for(const p of d.parts){
   if(!/post|pillar|column|beam|wall|timber|plaster|stone-block/i.test(p.id+' '+p.objectId)||!p.position||!p.scale)continue;
   const [a,b,c]=p.position,[w,h,l]=p.scale;
   if(![a,b,c,w,h,l].every(Number.isFinite))continue;
   const yaw=(p.rotation?.[1]??0)*Math.PI/180;for(const [ox,oz] of [[0,0],[.3,0],[-.3,0],[0,.5],[0,-.5],[0,1],[0,-1]]){const dx=x+ox-a,dz=z+oz-c,u=dx*Math.cos(yaw)-dz*Math.sin(yaw),v=dx*Math.sin(yaw)+dz*Math.cos(yaw);if(Math.abs(u)<w/2+.38&&Math.abs(v)<l/2+.38&&b<y+1.8&&b+h>y+.15){findings.push({assembly:o.id,entrance:f.id,part:p.id,position:p.position,sample:[x+ox,y,z+oz]});break;}}
  }
 }
}
console.log(JSON.stringify({checked,findings,missingEntrances,mode:'diagnostic-local-entrance-neighborhood'},null,2));
if(process.argv.includes('--strict')&&findings.length)process.exitCode=1;
