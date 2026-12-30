// Base-owned derived layer-3 contact index. Transitional circular trunk collision; not full mesh collision.
export function createLayer3ContactRuntime(){
const forestColliderGrid=new Map(),forestColliderCell=12;
function registerForestTrunk(x,z,radius){
 if(![x,z,radius].every(Number.isFinite)||radius<=0)throw Error('invalid layer3 collider');
 const cx=Math.floor(x/forestColliderCell),cz=Math.floor(z/forestColliderCell),key=cx+':'+cz;
 if(!forestColliderGrid.has(key))forestColliderGrid.set(key,[]);
 forestColliderGrid.get(key).push({x,z,radius});
}
function resolveForestTrunks(startX,startZ,targetX,targetZ){
 const dist=Math.hypot(targetX-startX,targetZ-startZ),steps=Math.max(1,Math.ceil(dist/.45));
 let px=startX,pz=startZ;
 for(let step=1;step<=steps;step++){
  let nx=px+(targetX-startX)/steps,nz=pz+(targetZ-startZ)/steps;
  for(let iteration=0;iteration<2;iteration++){
   const cx=Math.floor(nx/forestColliderCell),cz=Math.floor(nz/forestColliderCell);
   for(let gx=cx-1;gx<=cx+1;gx++)for(let gz=cz-1;gz<=cz+1;gz++){
    for(const trunk of forestColliderGrid.get(gx+':'+gz)||[]){
     const dx=nx-trunk.x,dz=nz-trunk.z,min=trunk.radius+.35,dsq=dx*dx+dz*dz;
     if(dsq>=min*min)continue;
     const d=Math.sqrt(dsq),ux=d>1e-5?dx/d:1,uz=d>1e-5?dz/d:0;
     nx=trunk.x+ux*min;nz=trunk.z+uz*min;
    }
   }
  }
  px=nx;pz=nz;
 }
 return {x:px,z:pz};
}


function registerTree({item,x,z,scale}){
 const diameter=item?.dimensions?.trunk_diameter_m;
 if(!item?.id||!item.placementReady||!Number.isFinite(diameter)||diameter<=0||!Number.isFinite(scale)||scale<=0)throw Error('Missing registered tree collision dimensions');
 registerForestTrunk(x,z,diameter*scale/2);
}
return {register:registerForestTrunk,registerTree,sweep:resolveForestTrunks};
}
