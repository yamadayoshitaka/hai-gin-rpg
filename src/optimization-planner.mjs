import {selectOptimizationLOD,distanceToOptimizationBounds} from './optimization-lod.mjs';
export function planOptimization({x,z,groups,active=new Map()}){
 if(!Number.isFinite(x)||!Number.isFinite(z))throw new TypeError('Invalid frame position');
 const requests=[],retain=new Set(),release=[];
 for(const {profile,index} of groups){
  const r=profile.retainRadiusM;
  for(const p of index.query([x-r,z-r,x+r,z+r])){
   const key=JSON.stringify([profile.id,p.id]),old=active.get(key);
   const distance=distanceToOptimizationBounds(x,z,p.boundsM);
   if(distance>(old?profile.retainRadiusM:profile.loadRadiusM))continue;
   retain.add(key);
   const lod=selectOptimizationLOD(profile,distance,old?.lodId);
   if(old?.lodId!==lod.id||old?.revision!==p.revision)requests.push({key,priority:profile.priority-distance/Math.max(1,r),placement:p,profileId:profile.id,lodId:lod.id,assetRef:lod.assetRef});
  }
 }
 for(const key of active.keys())if(!retain.has(key))release.push(key);
 return {requests,retain,release};
}
