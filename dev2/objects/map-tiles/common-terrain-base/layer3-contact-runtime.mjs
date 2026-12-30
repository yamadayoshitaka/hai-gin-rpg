// Base-owned derived layer-3 contact index. Transitional circular trunk collision; not full mesh collision.
const identityKeys=['baseId','placementId','componentId','materialId'];
function validIdentity(identity){return !!identity&&identityKeys.every(k=>typeof identity[k]==='string'&&identity[k].length>0);}
export function createLayer3ContactRuntime(){
const forestColliderGrid=new Map(),forestColliderCell=12;
let maxColliderRadius=0;
function registerForestTrunk(x,z,radius,identity=null){
 // A malformed collider must never expand the spatial search to an unbounded grid.
 if(![x,z,radius].every(Number.isFinite)||radius<=0||radius>100)throw Error('invalid layer3 collider');
 if(identity!==null&&!validIdentity(identity))throw Error('Invalid component identity');
 maxColliderRadius=Math.max(maxColliderRadius,radius);
 const cx=Math.floor(x/forestColliderCell),cz=Math.floor(z/forestColliderCell),key=cx+':'+cz;
 if(!forestColliderGrid.has(key))forestColliderGrid.set(key,[]);
 forestColliderGrid.get(key).push({x,z,radius,identity:identity===null?null:Object.freeze({...identity})});
}
function resolveForestTrunks(startX,startZ,targetX,targetZ){
 if(![startX,startZ,targetX,targetZ].every(Number.isFinite))throw Error('Invalid layer3 sweep coordinates');
 const dist=Math.hypot(targetX-startX,targetZ-startZ);
 // Reject unbounded sweeps before allocating iterations; callers must subdivide long moves.
 if(!Number.isFinite(dist)||dist>100)throw Error('Layer3 sweep exceeds safe movement distance');
 const steps=Math.max(1,Math.ceil(dist/.45));
 let px=startX,pz=startZ,contacted=false;
 for(let step=1;step<=steps;step++){
  let nx=px+(targetX-startX)/steps,nz=pz+(targetZ-startZ)/steps;
  for(let iteration=0;iteration<2;iteration++){
   const cx=Math.floor(nx/forestColliderCell),cz=Math.floor(nz/forestColliderCell);
   const reach=Math.max(1,Math.ceil((maxColliderRadius+.35)/forestColliderCell));
   for(let gx=cx-reach;gx<=cx+reach;gx++)for(let gz=cz-reach;gz<=cz+reach;gz++){
    for(const trunk of forestColliderGrid.get(gx+':'+gz)||[]){
     const dx=nx-trunk.x,dz=nz-trunk.z,min=trunk.radius+.35,dsq=dx*dx+dz*dz;
     if(dsq>=min*min)continue;
     contacted=true;
     const d=Math.sqrt(dsq),ux=d>1e-5?dx/d:1,uz=d>1e-5?dz/d:0;
     nx=trunk.x+ux*min;nz=trunk.z+uz*min;
    }
   }
  }
  px=nx;pz=nz;
 }
 return contacted?{x:px,z:pz}:{x:targetX,z:targetZ};
}


function registerTree({item,x,z,scale,identity=null}){
 const diameter=item?.dimensions?.trunk_diameter_m;
 if(!item?.id||!item.placementReady||!Number.isFinite(diameter)||diameter<=0||!Number.isFinite(scale)||scale<=0)throw Error('Missing registered tree collision dimensions');
 registerForestTrunk(x,z,diameter*scale/2,identity);
}
function removeComponent(identity){
 if(!validIdentity(identity))throw Error('Invalid component identity');
 let removed=0;
 let remainingMaxRadius=0;
 for(const [key,entries] of forestColliderGrid){
  const kept=entries.filter(entry=>!entry.identity||!identityKeys.every(k=>entry.identity[k]===identity[k]));
  removed+=entries.length-kept.length;
  if(kept.length){forestColliderGrid.set(key,kept);for(const entry of kept)remainingMaxRadius=Math.max(remainingMaxRadius,entry.radius);}else forestColliderGrid.delete(key);
 }
 maxColliderRadius=remainingMaxRadius;
 return removed;
}
function nearestAttackTarget(x,z,forwardX,forwardZ,reach=3){
 if(![x,z,forwardX,forwardZ,reach].every(Number.isFinite)||reach<=0||reach>20)throw Error('Invalid attack query');
 const length=Math.hypot(forwardX,forwardZ);
 if(length<1e-6)return null;
 const ux=forwardX/length,uz=forwardZ/length;
 const cellReach=Math.ceil((reach+maxColliderRadius)/forestColliderCell)+1;
 const cx=Math.floor(x/forestColliderCell),cz=Math.floor(z/forestColliderCell);
 let best=null,bestDistance=Infinity;
 for(let gx=cx-cellReach;gx<=cx+cellReach;gx++)for(let gz=cz-cellReach;gz<=cz+cellReach;gz++){
  for(const trunk of forestColliderGrid.get(gx+':'+gz)||[]){
   if(!trunk.identity)continue;
   const dx=trunk.x-x,dz=trunk.z-z;
   const along=dx*ux+dz*uz,side=Math.abs(dx*uz-dz*ux);
   if(along<-.1||along>reach+trunk.radius||side>trunk.radius+.6)continue;
   const distance=Math.max(0,along-trunk.radius);
   if(distance<bestDistance){bestDistance=distance;best={identity:trunk.identity,distance,x:trunk.x,z:trunk.z,radius:trunk.radius};}
  }
 }
 return best;
}
return {register:registerForestTrunk,registerTree,removeComponent,sweep:resolveForestTrunks,nearestAttackTarget};
}
