// Existing fountain ASSY owns geometry. Derive the water origin from its
// compiled bowl; no separate solid object or collision, no per-frame assets.
import {buildingPlacementTransform} from './map-studio-buildings.mjs';
export function collectFountainSources(baked){
 const sources=[];
 for(const p of baked?.placements??[]){
  const def=baked.definitions[p.objectId];if(!def)continue;
  const bowls=def.leaves.filter(l=>l.objectId==='arch-part-fountain-basin');
  if(!bowls.length)continue;
  const transform=buildingPlacementTransform(p);
  for(const l of bowls){
   const corners=l.corners.map(v=>transform(...v)), min=[0,1,2].map(i=>Math.min(...corners.map(v=>v[i]))),max=[0,1,2].map(i=>Math.max(...corners.map(v=>v[i])));
   const radius=Math.min(max[0]-min[0],max[2]-min[2])*.5;
   if(![...min,...max,radius].every(Number.isFinite)||radius<=0)continue;
   const prefix=l.path.slice(0,l.path.lastIndexOf('/'));const bottom=def.leaves.find(v=>v.path===prefix+'/part-0');
   const base=bottom?Math.max(...bottom.corners.map(v=>transform(...v)[1])):max[1]-2.3*p.scale;
   sources.push({path:p.id+'/'+l.path,basePath:bottom?p.id+'/'+bottom.path:null,x:(min[0]+max[0])*.5,z:(min[2]+max[2])*.5,y:max[1],base:base+.25*p.scale,radius,scale:p.scale});
  }
 }
 return sources;
}
export function writeFountainParticles(out,sources,x,z,time,{limit=4,range=35,particles=64,hidden=new Set()}={}){
 const selected=sources.filter(s=>!hidden.has(s.path)&&!hidden.has(s.basePath)&&Math.hypot(s.x-x,s.z-z)<=range).sort((a,b)=>Math.hypot(a.x-x,a.z-z)-Math.hypot(b.x-x,b.z-z)).slice(0,limit);
 let n=0;
 for(const s of selected)for(let i=0;i<particles&&n+3<=out.length;i++){
  const a=i*2.39996323,t=((time*(i<16?.9:.65)+i*.61803398875)%1+1)%1;
  const r=i<16?s.radius*.24*t:s.radius*(.88+.65*t);
  const h=i<16?s.y+4*t*(1-t)*s.scale*.65:s.y+(s.base-s.y)*t*t;
  out[n++]=s.x+Math.cos(a)*r;out[n++]=h;out[n++]=s.z+Math.sin(a)*r;
 }
 return n/3;
}
export function createFountainFlow(T,scene){
 const positions=new Float32Array(4*64*3),geometry=new T.BufferGeometry(),attribute=new T.BufferAttribute(positions,3);
 attribute.setUsage(T.DynamicDrawUsage);geometry.setAttribute('position',attribute);geometry.setDrawRange(0,0);
 const material=new T.PointsMaterial({color:0xb8e5fa,size:.07,transparent:true,opacity:.85,depthWrite:false}),mesh=new T.Points(geometry,material);
 mesh.frustumCulled=false;mesh.visible=false;scene.add(mesh);
 let current=null,sources=[],hidden=new Set(),last=-Infinity;
 function sync(pkg){if(pkg!==current){current=pkg;sources=collectFountainSources(pkg?.buildings);hidden=new Set();last=-Infinity;}}
 return {hide(pkg,paths){sync(pkg);for(const path of paths??[])hidden.add(path);last=-Infinity;},
 update(pkg,x,z,now){sync(pkg);if(now-last<33)return;last=now;const n=writeFountainParticles(positions,sources,x,z,now*.001,{hidden});geometry.setDrawRange(0,n);mesh.visible=n>0;if(n)attribute.needsUpdate=true;}};
}
