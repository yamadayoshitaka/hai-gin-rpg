// Read-only validation of the persisted 2D base; shared by both existing views.
import {validateLayer3Placement} from '../layer3-placement-gate.mjs';
const blocked=new Set(['deleted','disabled','retired','rejected']);
const finite=n=>typeof n==='number'&&Number.isFinite(n);
const validId=s=>typeof s==='string'&&s.trim().length>0;
export function validateBasePlacements(bases,registry,{production=false,motionRegistry=[],actionRegistry=[]}={}){
 if(!Array.isArray(bases?.basePlacements)||!Array.isArray(registry?.items))throw Error('Invalid base or registry');
 const index=new Map();
 for(const item of registry.items){
  if(!validId(item.id)||index.has(item.id))throw Error('Invalid or duplicate registry ID');
  index.set(item.id,item);
 }
 const baseIds=new Set(),placementIds=new Set();
 let count=0,candidates=0;
 for(const base of bases.basePlacements){
  if(!validId(base.basePlacementId)||baseIds.has(base.basePlacementId))throw Error('Invalid or duplicate base ID');
  baseIds.add(base.basePlacementId);
  // The legacy artificial array must not silently bypass the layer-3 source.
  if(base.artificialPlacements!=null&&(!Array.isArray(base.artificialPlacements)||base.artificialPlacements.length))throw Error('Noncanonical artificialPlacements: '+base.basePlacementId);
  if(!Array.isArray(base.surfaceObjectPlacements))throw Error('Missing canonical layer3 array: '+base.basePlacementId);
  const [sx,sz]=base.geometry?.gridIndex??[],[w,h]=base.geometry?.sizeM??[];
  if(!Number.isInteger(sx)||!Number.isInteger(sz)||sx<0||sz<0||!finite(w)||w<=0||!finite(h)||h<=0)throw Error('Invalid base coordinates: '+base.basePlacementId);
  for(const site of base.surfaceObjectPlacements){
   if(!validId(site.placementId)||placementIds.has(site.placementId))throw Error('Invalid or duplicate placement ID');
   placementIds.add(site.placementId);
   const item=index.get(site.assetId);
   if(!item||blocked.has(item.status)||item.placementReady!==true||item.materialOnly)throw Error('Unregistered or non-object layer3 asset: '+site.assetId);
   const formal=item.approved===true&&item.active===true;
   if(!formal&&item.temporaryApproval!==true)throw Error('Layer3 approval missing: '+site.assetId);
   if(!['provisional','formal','approved'].includes(site.approval)||((production||site.approval!=='provisional')&&!formal)||production&&site.approval==='provisional')throw Error('Layer3 placement approval mismatch: '+site.placementId);
   const n=site.countCandidates??1;
   if(!Number.isInteger(n)||n<1||n>10000)throw Error('Invalid layer3 candidate count: '+site.placementId);
   const region=site.placementRegionUV;
   if(region!=null&&(!Array.isArray(region)||region.length!==4||region.some(v=>!finite(v)||v<0||v>1)||region[0]>region[2]||region[1]>region[3]))throw Error('Invalid layer3 region: '+site.placementId);
   let x=site.x??site.position?.x,z=site.z??site.position?.z;
   if(x==null&&z==null&&region){x=(sx+(region[0]+region[2])/2)*w;z=(sz+(region[1]+region[3])/2)*h;}
   if(!finite(x)||!finite(z)||x<sx*w||x>(sx+1)*w||z<sz*h||z>(sz+1)*h)throw Error('Invalid or out-of-base layer3 anchor: '+site.placementId);
   if(site.scale!=null&&(!finite(site.scale)||site.scale<=0))throw Error('Invalid layer3 scale: '+site.placementId);
   if(site.rotationY!=null&&!finite(site.rotationY))throw Error('Invalid layer3 rotation: '+site.placementId);
   validateLayer3Placement({placement:{objectId:site.assetId,x,z,actionIds:site.actionIds},objectRegistry:registry.items,motionRegistry,actionRegistry,production});
   count++;candidates+=n;
  }
 }
 return {bases:baseIds.size,layer3Placements:count,layer3Candidates:candidates};
}
