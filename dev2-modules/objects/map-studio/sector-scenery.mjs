import {sectorLod} from './sector-lod.mjs';
export function sceneryManifest(sectors,centerId,options){
 const by=new Map(sectors.map(s=>[s.id,s]));
 return {version:1,centerId,entries:sectorLod(sectors,centerId,options).filter(s=>s.lod!=='unloaded').map(s=>({...s,assetKey:s.id+':'+(s.lod==='adjacent'?'near':s.lod),elevationM:by.get(s.id).elevationM}))};
}
export function scenicMesh(field,sector,step=10){
 if(!Number.isInteger(step)||step<=0||120%step||90%step)throw RangeError('step');
 const positions=[],indices=[],w=120/step+1;
 for(let z=0;z<=90;z+=step)for(let x=0;x<=120;x+=step)positions.push(x*4,field.vertex(sector.x*120+x,sector.z*90+z),z*4);
 for(let z=0;z<90/step;z++)for(let x=0;x<120/step;x++){const a=z*w+x;indices.push(a,a+w,a+1,a+1,a+w,a+w+1)}
 return {positions,indices,origin:[sector.x*480,0,sector.z*360],collision:false};
}
