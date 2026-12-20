import {registeredBuildingDefinition,objectMasterRevision} from './object-registration-optimization.mjs';
import {createAssetCacheKey,createOptimizationCache} from './optimization-cache.mjs';
import {compileBuilding,createBuildingModel,disposeBuildingModel} from './building-compiler.mjs';
// Store one compiled definition per object ID and independent placement transforms.
const definitionCaches=new WeakMap();
function cachedBuildingDefinition(master,id){
 let cache=definitionCaches.get(master);
 if(!cache){cache=createOptimizationCache({maxEntries:128,maxBytes:32*1024*1024,dispose:()=>{}});definitionCaches.set(master,cache);}
 const revision=objectMasterRevision(master);
 const key=createAssetCacheKey({assetId:id,revision,lod:'shared',assetType:'building-definition'});
 const lease=cache.acquireSync(key,()=>{const value=registeredBuildingDefinition(master,id)||compileBuilding(master,id);return {value,bytes:JSON.stringify(value).length*2+key.length*2};});
 try{return structuredClone(lease.value);}finally{lease.release();}
}
// Terrain-conforming rail definition, shared by rendering and collision.
export function slopeRailDefinition(def,p,map){
 const w=map.width,h=map.height,t=map.tileSize??5,k=p.scale??1,yaw=p.yaw??0;
 if(!Number.isInteger(w)||!Number.isInteger(h)||w<1||h<1||!Number.isFinite(t)||t<=0||!Number.isFinite(k)||k<=0||!map.heights||map.heights.length!==(w+1)*(h+1))return def;
 const ground=x=>{const gx=Math.max(0,Math.min(w,(p.position[0]+Math.cos(yaw)*x*k)/t)),gz=Math.max(0,Math.min(h,(p.position[2]-Math.sin(yaw)*x*k)/t)),i=Math.min(w-1,Math.floor(gx)),j=Math.min(h-1,Math.floor(gz)),u=gx-i,v=gz-j,a=map.heights[j*(w+1)+i],b=map.heights[j*(w+1)+i+1],c=map.heights[(j+1)*(w+1)+i],d=map.heights[(j+1)*(w+1)+i+1];return ((u+v<=1?a+(b-a)*u+(c-a)*v:d+(c-d)*(1-u)+(b-d)*(1-v))-p.position[1])/k;};
 const out=structuredClone(def);
 if(!out.leaves.length)return def;
 for(const leaf of out.leaves){const m=leaf.matrix,x=m[12],name=leaf.path.split('/').at(-1),beam=/beam|rail/.test(name)&&Math.abs(m[0])>Math.abs(m[5]);if(beam){const half=Math.abs(m[0])/2,a=ground(x-half),b=ground(x+half);if(!Number.isFinite(a)||!Number.isFinite(b))return def;m[1]+=(b-a)*Math.sign(m[0]);m[13]+=(a+b)/2;}else {const y=ground(x);if(!Number.isFinite(y))return def;m[13]+=y;}
 leaf.corners=[-.5,.5].flatMap(x=>[0,1].flatMap(y=>[-.5,.5].map(z=>[m[0]*x+m[4]*y+m[8]*z+m[12],m[1]*x+m[5]*y+m[9]*z+m[13],m[2]*x+m[6]*y+m[10]*z+m[14]])));
 if(leaf.collider){leaf.collider.matrix=[...m];leaf.collider.bounds={min:[0,1,2].map(i=>Math.min(...leaf.corners.map(v=>v[i]))),max:[0,1,2].map(i=>Math.max(...leaf.corners.map(v=>v[i])))};}}
 out.bounds={min:[0,1,2].map(i=>Math.min(...out.leaves.flatMap(l=>l.corners.map(v=>v[i])))),max:[0,1,2].map(i=>Math.max(...out.leaves.flatMap(l=>l.corners.map(v=>v[i]))))};return out;
}
export function bakeBuildings(map,master){
 const definitions={},placements=[],ids=new Set();
 for(const p of map.buildings||[]){
  if(typeof p.id!=='string'||!p.id||ids.has(p.id)||typeof p.objectId!=='string'||!Array.isArray(p.position)||p.position.length!==3||!p.position.every(Number.isFinite)||!Number.isFinite(p.yaw??0)||!Number.isFinite(p.scale??1)||(p.scale??1)<=0)throw Error('Invalid building placement');
  ids.add(p.id);if(!Object.hasOwn(definitions,p.objectId))Object.defineProperty(definitions,p.objectId,{value:cachedBuildingDefinition(master,p.objectId),enumerable:true});
  if(p.bgmId!==undefined&&(typeof p.bgmId!=='string'||!/^bgm_[a-z0-9_]+$/.test(p.bgmId)))throw Error('Invalid building BGM reference');
  let objectId=p.objectId;
  if(/^arch-assembly-(guardrail-(wood|stone)|fence|capital-iron-fence)$/.test(objectId)&&map.heights){const base=definitions[objectId],sloped=slopeRailDefinition(base,p,map);if(sloped!==base&&sloped.leaves.some((l,i)=>l.matrix.some((v,j)=>Math.abs(v-base.leaves[i].matrix[j])>1e-6))){objectId=p.objectId+'@'+p.id;definitions[objectId]={...sloped,objectId};}}
  placements.push({id:p.id,objectId,position:p.position.slice(),yaw:p.yaw??0,scale:p.scale??1,...(p.bgmId?{bgmId:p.bgmId}:{}),...(p.stageId?{stageId:p.stageId}:{}),...(p.sectionId?{sectionId:p.sectionId}:{})});
 }
 const baked={version:1,definitions,placements,architectureMaterials:structuredClone(master.architectureMaterials||{})};
 baked.nearBucketIndex={version:1,definitions:Object.fromEntries(Object.keys(definitions).map(id=>{
 const groups=new Map();
 for(const [i,leaf] of definitions[id].leaves.entries()){
 const key=createAssetCacheKey({assetId:leaf.shape,revision:String(baked.version),lod:'shared',assetType:'building-instance-bucket',variant:leaf.material});
 if(!groups.has(key))groups.set(key,[]);
 groups.get(key).push(i);
 }
 return [id,[...groups]];
 }))};
 return baked;
}
// Shared placement transform; coordinates remain in metres, with scale applied once.
export function buildingPlacementTransform(p){
 const k=p.scale,c=Math.cos(p.yaw)*k,s=Math.sin(p.yaw)*k,[px,py,pz]=p.position;
 return (x,y,z,w=1)=>[c*x+s*z+px*w,k*y+py*w,-s*x+c*z+pz*w];
}
// Absolute hinge angle (radians), always evaluated from immutable closed leaves.
// Hinge coordinates are in compiled ASSY space; placement yaw/scale is applied once.
export function updateDoorGeometry(placement,closedLeaves,hinge,angle){
 if(!Array.isArray(hinge)||hinge.length!==3||!hinge.every(Number.isFinite)||!Number.isFinite(angle)||!Array.isArray(closedLeaves)||!closedLeaves.length)throw Error('Invalid door geometry');
 const c=Math.cos(angle),s=Math.sin(angle),[hx,,hz]=hinge;
 const rotate=(x,y,z,w=1)=>[c*(x-hx*w)+s*(z-hz*w)+hx*w,y,-s*(x-hx*w)+c*(z-hz*w)+hz*w];
 const leaves=closedLeaves.map(leaf=>{
  const matrix=leaf.matrix.slice();
  for(let j=0;j<16;j+=4){const [x,y,z]=rotate(matrix[j],matrix[j+1],matrix[j+2],matrix[j+3]);matrix[j]=x;matrix[j+1]=y;matrix[j+2]=z;}
  const corners=leaf.corners.map(v=>rotate(...v));
  const bounds={min:[0,1,2].map(i=>Math.min(...corners.map(v=>v[i]))),max:[0,1,2].map(i=>Math.max(...corners.map(v=>v[i])))};
  return {...leaf,matrix,corners,...(leaf.collider?{collider:{...leaf.collider,matrix:matrix.slice(),bounds}}:{})};
 });
 const baked={placements:[placement],definitions:{[placement.objectId]:{leaves}}};
 return {angle,leaves,groups:prepareBuildingInstanceGroups(baked),collision:buildingCollision(baked)};
}
// Sample the swept closing arc against actor capsules before accepting a pose.
export function advanceDoorGeometry(placement,closedLeaves,hinge,currentAngle,targetAngle,actors=[]){
 if(![currentAngle,targetAngle].every(Number.isFinite)||Math.abs(currentAngle)>Math.PI||Math.abs(targetAngle)>Math.PI||!Array.isArray(actors)||actors.some(a=>![a.x,a.z,a.feet,a.radius,a.height].every(Number.isFinite)||a.radius<=0||a.height<=0))throw Error('Invalid door motion');
 const reach=Math.max(.01,...closedLeaves.flatMap(l=>l.corners.map(v=>Math.hypot(v[0]-hinge[0],v[2]-hinge[2]))))*placement.scale;
 const count=Math.max(1,Math.ceil(Math.abs(targetAngle-currentAngle)*reach/.025));
 if(count>4096)throw Error('Door sweep exceeds safety budget');
 let pose=updateDoorGeometry(placement,closedLeaves,hinge,currentAngle);
 for(let i=1;i<=count;i++){
  const next=updateDoorGeometry(placement,closedLeaves,hinge,currentAngle+(targetAngle-currentAngle)*i/count);
  if(actors.some(a=>buildingBlocked(next.collision,a.x,a.z,a.feet,a.radius+.025,a.height)))return {...pose,blocked:true};
  pose=next;
 }
 return {...pose,blocked:false};
}
// Apply one accepted pose to existing instance slots and the live collision array.
// Roots must use the same coordinate space as prepareBuildingInstanceGroups.
export function applyDoorGeometry(T,root,pose,collisionParts){
 const matrices=new Map(pose.groups.flat().map(l=>[l.path,l.matrix]));
 const slots=[],found=new Set();
 root.traverse(node=>{if(!node.isInstancedMesh)return;
  for(const [slot,path] of (node.userData.paths||[]).entries()){
   if(!matrices.has(path))continue;
   slots.push({node,slot,matrix:new T.Matrix4().fromArray(matrices.get(path))});found.add(path);
  }
 });
 if(found.size!==matrices.size)return false;
 const replacements=new Map(pose.collision.map(p=>[p.path,p]));
 const indices=new Map(collisionParts.map((p,i)=>[p.path,i]));
 if([...replacements.keys()].some(path=>!indices.has(path)))return false;
 const changed=new Set();
 for(const {node,slot,matrix} of slots){node.setMatrixAt(slot,matrix);changed.add(node);}
 for(const node of changed){node.instanceMatrix.needsUpdate=true;node.computeBoundingBox?.();node.computeBoundingSphere?.();}
 // Destruction retains references to the original collider objects. Update them
 // in place after every render slot accepts the pose so rebuilding intact()
 // cannot restore closed-position collision or a stationary lift cabin.
 for(const [path,part] of replacements)Object.assign(collisionParts[indices.get(path)],part);
 return true;
}
// Actual compiled geometry envelope, including nested ASSY offsets and rotation.
// Keep authored placement and nominal dimensions unchanged.
export function buildingPlacementBounds(definition,placement){
 const transform=buildingPlacementTransform(placement);
 const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
 for(const leaf of definition.leaves)for(const corner of leaf.corners){
  const p=transform(...corner);
  for(let i=0;i<3;i++){min[i]=Math.min(min[i],p[i]);max[i]=Math.max(max[i],p[i]);}
 }
 if(![...min,...max].every(Number.isFinite))throw Error('Invalid compiled building bounds');
 return {min,max,dimensions:max.map((v,i)=>v-min[i])};
}
// CPU-only world transforms, shared by offline preparation and runtime.
export function prepareBuildingInstanceGroups(baked,placements=baked.placements,detail='near'){
 const buckets=new Map(),leafKeys=new WeakMap(),lodLeaves=new Map();
 for(const p of placements){
  const def=baked.definitions[p.objectId];if(!def)throw Error('Missing compiled building');
  const transform=buildingPlacementTransform(p);
  let filtered=lodLeaves.get(def);
  if(filtered===undefined){
   filtered=detail==='near'?def.leaves:def.leaves.filter(l=>{const m=l.matrix;const d=[Math.hypot(m[0],m[1],m[2]),Math.hypot(m[4],m[5],m[6]),Math.hypot(m[8],m[9],m[10])].sort((a,b)=>b-a);return detail==='far'?d[0]>=2.4&&d[1]>=1.2:d[0]>=1.2&&d[1]>=.65;});
   lodLeaves.set(def,filtered);
  }
  for(const leaf of filtered.length?filtered:def.leaves){
   let key=leafKeys.get(leaf);
   if(key===undefined){key=createAssetCacheKey({assetId:leaf.shape,revision:String(baked.version??1),lod:'shared',assetType:'building-instance-bucket',variant:leaf.material});leafKeys.set(leaf,key);}
   if(!buckets.has(key))buckets.set(key,[]);
   const m=leaf.matrix,a=new Array(16);
   for(let j=0;j<16;j+=4){const x=m[j],y=m[j+1],z=m[j+2],w=m[j+3];[a[j],a[j+1],a[j+2]]=transform(x,y,z,w);a[j+3]=w;}
   buckets.get(key).push({...leaf,path:p.id+'/'+leaf.path,matrix:a});
  }
 }
 return [...buckets.values()];
}
export function restorePreparedBuildingGroups(T,baked,groups){
 const group=new T.Group();
 if(groups.length)group.add(createBuildingModel(T,{architectureMaterials:baked.architectureMaterials},{objectId:'map-buildings',groups,stats:{drawCallsAfter:groups.length}},true));
 return group;
}
export function restoreBuildings(T,baked){
 return baked?restorePreparedBuildingGroups(T,baked,prepareBuildingInstanceGroups(baked)):new T.Group();
}
export function disposeMapBuildings(group){const targets=new Set(),images=new Set();group.traverse(o=>{if(o.userData.impostorTarget)targets.add(o.userData.impostorTarget);if(o.userData.impostorImage)images.add(o.userData.impostorImage)});for(const i of images)i.dispose();disposeBuildingModel(group);for(const t of targets)t.dispose()}

 // Conservative world-space part bounds; horizontal deck surfaces only.
export function buildingCollision(baked){
 const result=[];for(const p of baked?.placements||[]){const transform=buildingPlacementTransform(p);for(const leaf of baked.definitions[p.objectId].leaves){if(!leaf.collision)continue;const points=leaf.corners.map(([x,y,z])=>transform(x,y,z));const min=[0,1,2].map(i=>Math.min(...points.map(v=>v[i]))),max=[0,1,2].map(i=>Math.max(...points.map(v=>v[i])));const m=leaf.matrix,walkable=leaf.collision.walkable===true&&leaf.shape==='box';const [ux,uy,uz]=transform(m[0],m[1],m[2],0),[vx,vy,vz]=transform(m[8],m[9],m[10],0);const [tx,ty,tz]=transform(m[12]+m[4],m[13]+m[5],m[14]+m[6]),[fx,,fz]=transform(m[12],m[13],m[14]);const det=ux*vz-uz*vx;const top=walkable&&Math.abs(det)>1e-8?{x:tx,y:ty,z:tz,ux,uy,uz,vx,vy,vz,det}:null;const footprint=leaf.shape==='box'&&Math.abs(m[1])+Math.abs(m[9])+Math.abs(m[4])+Math.abs(m[6])<1e-8&&Math.abs(det)>1e-8&&Math.abs(ux*vx+uz*vz)<1e-6*Math.hypot(ux,uz)*Math.hypot(vx,vz)?{x:fx,z:fz,ux,uz,vx,vz}:null;result.push({min,max,walkable:!!top,top,footprint,path:p.id+'/'+leaf.path})}}return result;
}
function surfaceHeight(p,x,z){if(!p.top)return p.max[1];const t=p.top,dx=x-t.x,dz=z-t.z,u=(dx*t.vz-dz*t.vx)/t.det,v=(t.ux*dz-t.uz*dx)/t.det;return Math.abs(u)<=.500001&&Math.abs(v)<=.500001?t.y+u*t.uy+v*t.vy:-Infinity;}
export function buildingGround(parts,x,z,base,feet,step=.35){let y=base;for(const p of parts||[])if(p.walkable&&x>=p.min[0]&&x<=p.max[0]&&z>=p.min[2]&&z<=p.max[2]){const top=surfaceHeight(p,x,z);if(top<=feet+step+1e-5)y=Math.max(y,top);}return y}
function footprintDistance(p,x,z){const f=p.footprint;if(!f)return Math.hypot(Math.max(p.min[0]-x,0,x-p.max[0]),Math.max(p.min[2]-z,0,z-p.max[2]));const dx=x-f.x,dz=z-f.z,u=Math.hypot(f.ux,f.uz),v=Math.hypot(f.vx,f.vz);return Math.hypot(Math.max(0,Math.abs((dx*f.ux+dz*f.uz)/u)-u/2),Math.max(0,Math.abs((dx*f.vx+dz*f.vz)/v)-v/2));}
export function buildingBlocked(parts,x,z,feet,radius,height){
 const nearby=(parts||[]).filter(p=>p.max[1]>feet+1e-5&&p.min[1]<feet+height-.05&&footprintDistance(p,x,z)<radius);
 return nearby.some(p=>{
 const surface=p.walkable?surfaceHeight(p,x,z):-Infinity;
 const top=Number.isFinite(surface)?surface:p.max[1];
 if(top<=feet+(p.walkable?.35:0)+1e-5)return false;
 // Only bypass a future tread outside the actor centre when a reachable
 // intervening tread bridges the height and horizontal gap.
 if(p.walkable&&p.footprint&&!Number.isFinite(surface)&&p.min[1]<=feet+.35+1e-5&&nearby.some(q=>q!==p&&q.walkable&&q.footprint&&q.max[1]>feet+1e-5&&q.max[1]<=feet+.35+1e-5&&Math.abs(q.max[1]-p.min[1])<=.02&&[0,2].every(i=>q.max[i]>=p.min[i]-.02&&p.max[i]>=q.min[i]-.02)))return false;
 return true;
 });
}

 // Offline diagnostic: never alter authored geometry or mark an untested path passable.
// Coordinates are transformed by the same placement contract used by collision/rendering.
export function auditBuildingAccess(baked,{radius=.28,height=1.75,step=.35,span=.8}={}){
 if(![radius,height,step,span].every(Number.isFinite)||radius<=0||height<=0||step<0||span<=0)throw Error('Invalid access audit parameters');
 const rows=[];
 for(const p of baked?.placements??[]){
  const def=baked.definitions[p.objectId],parts=buildingCollision({definitions:baked.definitions,placements:[p]}),transform=buildingPlacementTransform(p);
  const inspect=(x,y,z)=>{
   const support=buildingGround(parts,x,z,-Infinity,y,step),supported=Number.isFinite(support)&&Math.abs(support-y)<=step+1e-5,feet=supported?support:y;
   const blocked=buildingBlocked(parts,x,z,feet,radius,height),blockers=blocked?parts.filter(part=>buildingBlocked([part],x,z,feet,radius,height)).map(part=>part.path):[];
   return {position:[x,y,z],support:Number.isFinite(support)?support:null,supported,blocked,blockers};
  };
  for(const feature of def.mapFeatures??[]){
   const pos=transform(...feature.position),center=inspect(...pos),crossings=[];
   if(['entrance','exit','door'].includes(feature.type)){
    for(const axis of [0,2]){const samples=[];for(let i=-4;i<=4;i++){const local=feature.position.slice();local[axis]+=span*i/(4*p.scale);samples.push(inspect(...transform(...local)));}crossings.push({axis,clear:samples.every(s=>!s.blocked),supported:samples.every(s=>s.supported),obstructions:samples.filter(s=>s.blocked).map(s=>({position:s.position,blockers:s.blockers}))});}
   }
   const status=center.blocked?'blocked-anchor':!center.supported?'needs-site-support':crossings.length&&!crossings.some(s=>s.clear)?'blocked-crossing':crossings.length&&!crossings.some(s=>s.clear&&s.supported)?'needs-site-support':'clear-anchor';
   rows.push({objectId:p.objectId,placementId:p.id,featureId:feature.id,type:feature.type,floor:feature.floor,status,center,crossings});
  }
 }
 return rows;
}

// Spatially bounded LOD groups, preserving the same placement IDs.
// Group visible fallback placements without changing individual LOD state.
export function planBuildingFallbackBatches(fallbacks,chunkSize){
 if(!Number.isFinite(chunkSize)||chunkSize<=0)throw Error('Invalid building chunk size');
 const groups=new Map();
 for(const mesh of fallbacks.values()){
 const u=mesh.userData,p=u.lodPlacement;if(!mesh.visible||!p)continue;
 const tier=u.fallbackLOD==='far'?'far':'middle';
 const key=[Math.floor(p.position[0]/chunkSize),Math.floor(p.position[2]/chunkSize),tier].join(',');
 if(!groups.has(key))groups.set(key,{tier,placements:[]});
 groups.get(key).placements.push(p);
 }
 return groups;
}
// Map each placement to its instance slots, preserving original transforms.
export function indexFallbackBatch(T,mesh){
 const index=new Map();
 const ids=[...mesh.userData.placementIds].sort((a,b)=>b.length-a.length);
 mesh.traverse(node=>{if(!node.isInstancedMesh)return;
 for(const [slot,path] of (node.userData.paths||[]).entries()){
 const id=ids.find(id=>path.startsWith(id+'/'));if(!id)continue;
 const matrix=new T.Matrix4();node.getMatrixAt(slot,matrix);
 if(!index.has(id))index.set(id,[]);index.get(id).push({node,slot,matrix});
 }});
 return index;
}
// Hide individual placements without disposing shared resources.
export function setFallbackPlacementVisible(T,index,id,visible){
 const slots=index.get(id);if(!slots)return false;
 const hidden=new T.Matrix4().makeScale(0,0,0);
 const changed=new Set();
 for(const {node,slot,matrix} of slots){node.setMatrixAt(slot,visible?matrix:hidden);changed.add(node);}
 for(const node of changed)node.instanceMatrix.needsUpdate=true;
 return true;
}
const nearDefinitionBuckets=new WeakMap();
export function prepareNearDefinitionBuckets(baked,objectId){
 let cache=nearDefinitionBuckets.get(baked);
 if(!cache){cache=new Map();nearDefinitionBuckets.set(baked,cache);}
 if(cache.has(objectId))return cache.get(objectId);
 const def=baked.definitions[objectId];if(!def)throw Error('Missing building definition');
 const buckets=new Map();
 const saved=baked.nearBucketIndex?.version===1&&Object.hasOwn(baked.nearBucketIndex.definitions??{},objectId)?baked.nearBucketIndex.definitions[objectId]:null;
 if(Array.isArray(saved)){
 const seen=new Set();let valid=true;
 for(const entry of saved){
 if(!Array.isArray(entry)||entry.length!==2||typeof entry[0]!=='string'||!Array.isArray(entry[1])||buckets.has(entry[0])){valid=false;break;}
 const [key,indices]=entry;const leaves=[];
 for(const i of indices){if(!Number.isInteger(i)||i<0||i>=def.leaves.length||seen.has(i)){valid=false;break;}const leaf=def.leaves[i];const expected=createAssetCacheKey({assetId:leaf.shape,revision:String(baked.version??1),lod:'shared',assetType:'building-instance-bucket',variant:leaf.material});if(expected!==key){valid=false;break;}seen.add(i);leaves.push(leaf);}
 if(!valid)break;
 buckets.set(key,{...def,leaves});
 }
 if(valid&&seen.size===def.leaves.length){cache.set(objectId,buckets);return buckets;}
 buckets.clear();
 }
 for(const leaf of def.leaves){
 const key=createAssetCacheKey({assetId:leaf.shape,revision:String(baked.version??1),lod:'shared',assetType:'building-instance-bucket',variant:leaf.material});
 if(!buckets.has(key))buckets.set(key,{...def,leaves:[]});
 buckets.get(key).leaves.push(leaf);
 }
 cache.set(objectId,buckets);return buckets;
}
export async function prewarmNearDefinitionBuckets(baked,{yieldTurn=()=>new Promise(resolve=>setTimeout(resolve,0)),isCurrent=()=>true}={}){
 if(!baked)return 0;
 const ids=new Set(baked.placements.map(p=>p.objectId));
 let count=0;
 for(const id of ids){
 await yieldTurn();if(!isCurrent())break;
 prepareNearDefinitionBuckets(baked,id);count++;
 }
 return count;
}
export async function buildNearBuildingBatchIncremental(T,baked,plan,{yieldTurn=()=>new Promise(resolve=>setTimeout(resolve,0)),isCurrent=()=>true}={}){
 const group=new T.Group(),buckets=new Map();
 try{
 const seen=new Set();
 for(const p of plan.placements){
 if(seen.has(p.objectId))continue;
 seen.add(p.objectId);
 await yieldTurn();if(!isCurrent())throw Error('Stale near building batch');
 for(const [key,def] of prepareNearDefinitionBuckets(baked,p.objectId)){
 if(!buckets.has(key))buckets.set(key,Object.create(null));
 buckets.get(key)[p.objectId]=def;
 }
 }
 for(const defs of buckets.values()){
 await yieldTurn();if(!isCurrent())throw Error('Stale near building batch');
 const part=restoreBuildings(T,{...baked,definitions:defs,placements:plan.placements.filter(p=>Object.hasOwn(defs,p.objectId))});
 for(const child of [...part.children])group.add(child);
 }
 group.userData.fallbackLOD='near';group.userData.placementIds=plan.placements.map(p=>p.id);group.userData.placementIndex=indexFallbackBatch(T,group);
 return group;
 }catch(error){disposeMapBuildings(group);throw error;}
}
export function planNearBuildingBatches(placements,chunkSize){
 if(!Number.isFinite(chunkSize)||chunkSize<=0)throw Error('Invalid building chunk size');
 const groups=new Map();
 for(const p of placements){const key=[Math.floor(p.position[0]/chunkSize),Math.floor(p.position[2]/chunkSize),'near'].join(',');if(!groups.has(key))groups.set(key,{tier:'near',placements:[]});groups.get(key).placements.push(p);}
 return groups;
}
export function buildFallbackBatch(T,baked,plan){
 const mesh=restoreDeferredBuildingBatch(T,baked,plan.placements,plan.tier);
 mesh.userData.fallbackBatch=true;
 mesh.userData.fallbackLOD=plan.tier;
 mesh.userData.placementIds=plan.placements.map(p=>p.id);
 mesh.userData.placementIndex=indexFallbackBatch(T,mesh);
 return mesh;
}
export function restoreDeferredBuildingBatch(T,baked,placements,detail='near'){
 return restorePreparedBuildingGroups(T,baked,prepareBuildingInstanceGroups(baked,placements,detail));
}
export function restoreDeferredBuilding(T,baked,placement,detail='near'){
 return restoreDeferredBuildingBatch(T,baked,[placement],detail);
}
// Preserve shape/material instancing while yielding between complete buckets.
export async function restoreDeferredBuildingIncremental(T,baked,placement,{yieldTurn=()=>new Promise(resolve=>setTimeout(resolve,0))}={}){
 const def=baked.definitions[placement.objectId];if(!def)throw Error('Missing building definition');
 const group=new T.Group(),buckets=prepareNearDefinitionBuckets(baked,placement.objectId),startedAt=performance.now();let maxBucketMs=0,totalBuildMs=0;
 try{for(const {leaves} of buckets.values()){await yieldTurn();const at=performance.now();const part=restoreBuildings(T,{...baked,placements:[placement],definitions:{[placement.objectId]:{...def,leaves}}});for(const child of [...part.children])group.add(child);const elapsed=performance.now()-at;maxBucketMs=Math.max(maxBucketMs,elapsed);totalBuildMs+=elapsed;}group.userData.incrementalBuildTiming={bucketCount:buckets.size,maxBucketMs,totalBuildMs,wallMs:performance.now()-startedAt};return group;}catch(error){disposeMapBuildings(group);throw error;}
}
export async function restoreBuildingChunks(T,baked,chunkSize=80,renderer=null,options={}){
 const root=new T.Group();if(!baked)return root;const chunks=new Map(),textures=new Map();
 for(const p of baked.placements){const key=Math.floor(p.position[0]/chunkSize)+','+Math.floor(p.position[2]/chunkSize);if(!chunks.has(key))chunks.set(key,[]);chunks.get(key).push(p)}
 for(const placements of chunks.values()){
 const near=options.deferNear?new T.Group():restoreBuildings(T,{...baked,placements}),far=new T.Group();
 const bounds=new T.Box3().setFromObject(near),center=bounds.getCenter(new T.Vector3());
 far.add(restoreDeferredBuildingBatch(T,baked,placements,'middle'));
 if(options.deferNear){root.add(far);continue;}const distant=new T.Group();if(renderer){for(const p of placements){const def=baked.definitions[p.objectId];if(!textures.has(p.objectId)){const model=createBuildingModel(T,{architectureMaterials:baked.architectureMaterials},def,true),scene=new T.Scene();scene.add(model,new T.HemisphereLight(0xffffff,0x777777,2));const light=new T.DirectionalLight(0xffffff,2);light.position.set(4,8,5);scene.add(light);const b=new T.Box3().setFromObject(model),mid=b.getCenter(new T.Vector3()),extent=b.getSize(new T.Vector3()),span=Math.max(extent.x,extent.y,extent.z)*1.65,cam=new T.OrthographicCamera(-span/2,span/2,span/2,-span/2,.01,span*8);cam.position.copy(mid).add(new T.Vector3(1,.45,1).normalize().multiplyScalar(span*3));cam.lookAt(mid);const cacheKey='sr:building-impostor:v2:'+p.objectId+':'+impostorHash(JSON.stringify([def.leaves,baked.architectureMaterials]));let bytes=null;try{const raw=localStorage.getItem(cacheKey);if(raw){const data=Uint8Array.from(atob(raw),c=>c.charCodeAt(0));if(data.length===65536)bytes=data}}catch{}
 if(!bytes){const target=new T.WebGLRenderTarget(128,128),old=renderer.getRenderTarget(),color=renderer.getClearColor(new T.Color()),alpha=renderer.getClearAlpha();try{renderer.setRenderTarget(target);renderer.setClearColor(0,0);renderer.clear();renderer.render(scene,cam);bytes=new Uint8Array(65536);renderer.readRenderTargetPixels(target,0,0,128,128,bytes);try{let raw='';for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192));localStorage.setItem(cacheKey,btoa(raw))}catch{}}finally{renderer.setRenderTarget(old);renderer.setClearColor(color,alpha);target.dispose();disposeBuildingModel(model)}}else disposeBuildingModel(model);
 const image=new T.DataTexture(bytes,128,128);image.magFilter=T.LinearFilter;image.minFilter=T.LinearFilter;image.needsUpdate=true;textures.set(p.objectId,{image,span,mid})}
 const {image,span,mid}=textures.get(p.objectId),sprite=new T.Sprite(new T.SpriteMaterial({map:image,transparent:true,depthWrite:false,alphaTest:.15}));sprite.position.set(...p.position);sprite.position.y+=mid.y*p.scale;sprite.scale.set(span*p.scale,span*p.scale,1);sprite.userData.impostorImage=image;distant.add(sprite)}}const lod=new T.LOD();lod.position.copy(center);near.position.copy(center).negate();far.position.copy(center).negate();lod.addLevel(near,0);lod.addLevel(far,100,.22);distant.position.copy(center).negate();if(distant.children.length)lod.addLevel(distant,155,.22);root.add(lod);
 }return root;
}

function impostorHash(s){let h=2166136261;for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619);return (h>>>0).toString(16)}

// Per-placement door state. Geometry remains immutable until a pose is accepted
// by both the renderer and the live collision array.
export function createDoorState(placement,closedLeaves,hinge,{openAngle=Math.PI/2,speed=Math.PI}={}){
 if(!Number.isFinite(openAngle)||Math.abs(openAngle)>Math.PI||openAngle===0||!Number.isFinite(speed)||speed<=0)throw Error('Invalid door state settings');
 const p=structuredClone(placement),leaves=structuredClone(closedLeaves),pivot=structuredClone(hinge);
 updateDoorGeometry(p,leaves,pivot,0);
 let angle=0,target=0,blocked=false;
 return {
  get angle(){return angle;},get target(){return target;},get blocked(){return blocked;},
  toggle(){target=target===0?openAngle:0;blocked=false;},
  pose(){return updateDoorGeometry(p,leaves,pivot,angle);},
  tick(dt,actors,apply){
   if(!Number.isFinite(dt)||dt<0||typeof apply!=='function')throw Error('Invalid door state tick');
   if(dt===0||angle===target)return false;
   const next=angle+Math.sign(target-angle)*Math.min(Math.abs(target-angle),speed*Math.min(dt,.1));
   const pose=advanceDoorGeometry(p,leaves,pivot,angle,next,actors);
   blocked=pose.blocked;
   if(pose.angle===angle)return false;
   if(apply(pose)!==true)return false;
   angle=pose.angle;return true;
  }
 };
}


// Select the closest interactive door on the actor's current floor.
export function findInteractiveDoor(doors,actor,{range=1.8,verticalTolerance=.8}={}){
 if(![actor?.x,actor?.z,actor?.feet,range,verticalTolerance].every(Number.isFinite)||range<=0||verticalTolerance<0)return null;
 let best=null,distance=range;
 for(const door of doors??[]){
  if(door.disabled||!door.state||!Array.isArray(door.anchor)||door.anchor.length!==3||!door.anchor.every(Number.isFinite))continue;
  const [x,y,z]=door.anchor;
  const actorHeight=Number.isFinite(actor.height)&&actor.height>0?actor.height:0;
  if(y<actor.feet-verticalTolerance||y>actor.feet+actorHeight+verticalTolerance)continue;
  const d=Math.hypot(x-actor.x,z-actor.z);
  if(d<=distance&&(!best||d<distance)){best=door;distance=d;}
 }
 return best;
}
export function interactWithDoor(doors,actor,options){
 const door=findInteractiveDoor(doors,actor,options);
 if(!door)return null;
 door.state.toggle();
 return door;
}


// Bind authored ASSY leaf paths to independent placement door states.
// No geometry is invented: the hinge and moving parts must be authored.
export function bindBuildingDoor(baked,placementId,{id,leafPaths,hinge,anchor=hinge,openAngle,speed}){
 const p=baked.placements.find(p=>p.id===placementId);
 if(!p||typeof id!=='string'||!id||!Array.isArray(leafPaths)||!leafPaths.length||new Set(leafPaths).size!==leafPaths.length||!Array.isArray(anchor)||anchor.length!==3||!anchor.every(Number.isFinite))throw Error('Invalid ASSY door binding');
 const def=baked.definitions[p.objectId];
 const leaves=leafPaths.map(path=>def.leaves.find(l=>l.path===path));
 if(leaves.some(l=>!l)||!leaves.some(l=>l.collision))throw Error('Missing ASSY door leaf or collider');
 return {id:p.id+'/'+id,placementId:p.id,anchor:buildingPlacementTransform(p)(...anchor),state:createDoorState(p,leaves,hinge,{openAngle,speed})};
}


// Construct the live registry from explicit compiled ASSY bindings.
export function createBuildingDoorRegistry(baked,bindings=baked.placements.flatMap(p=>(baked.definitions[p.objectId].doorBindings??[]).filter(d=>!isLiftCabinLeafPath(d.id)).map(d=>({...d,placementId:p.id})))){
 if(!Array.isArray(bindings))throw Error('Invalid ASSY door registry');
 const ids=new Set(),paths=new Set();
 return bindings.map(binding=>{
  const door=bindBuildingDoor(baked,binding.placementId,binding);
  if(ids.has(door.id))throw Error('Duplicate ASSY door ID '+door.id);
  ids.add(door.id);
  for(const path of binding.leafPaths){
   const key=binding.placementId+'/'+path;
   if(paths.has(key))throw Error('ASSY leaf assigned to multiple doors '+key);
   paths.add(key);
  }
  return door;
 });
}


// Advance registered doors only when their live render slots and colliders
// accept the same pose. Missing LOD slots leave the state unchanged.
export function tickBuildingDoors(T,root,doors,collisionParts,dt,actors=[]){
 let changed=0;
 const intact=new Set(collisionParts.map(p=>p.path));
 for(const door of doors){
  if(door.disabled)continue;
  const pose=door.state.pose();
  if(pose.collision.some(p=>!intact.has(p.path))){door.disabled=true;continue;}
  if(pose.angle!==0&&!applyDoorGeometry(T,root,pose,collisionParts))continue;
  if(door.state.tick(dt,actors,next=>applyDoorGeometry(T,root,next,collisionParts)))changed++;
 }
 return changed;
}

// Translate an authored lift cabin from its original stop without accumulating drift.
// Reuse the same world-transform and atomic render/collider update as doors.
// Compiled ASSY paths contain the root asset ID. Do not mistake an authored
// local part ID for the compiled leaf path; isolate the lift from swing doors.
export function isLiftCabinLeafPath(path){return typeof path==='string'&&/(?:^|\/)lift-cabin\//.test(path);}
export function liftCabinFloor(parts,placementId){
 return parts.find(p=>p.walkable&&p.path.startsWith(placementId+'/')&&isLiftCabinLeafPath(p.path)&&p.path.endsWith('/lift-cabin/p0'))??null;
}
export function liftCabinPose(baked,placementId,worldOffsetY,doorOpen=false){
 if(!Number.isFinite(worldOffsetY))throw Error('Invalid lift offset');
 const p=baked.placements.find(p=>p.id===placementId);
 if(!p) return null;
 const leaves=baked.definitions[p.objectId].leaves.filter(l=>isLiftCabinLeafPath(l.path));
 if(!leaves.length)return null;
 const moved={...p,position:[p.position[0],p.position[1]+worldOffsetY,p.position[2]]};
 const cabinLeaves=doorOpen?leaves.map(l=>{if(!/(?:^|\/)lift-cabin\/cabin-door\//.test(l.path))return l;const matrix=l.matrix.slice();matrix[12]+=1.5;const corners=l.corners.map(v=>[v[0]+1.5,v[1],v[2]]);const bounds={min:[0,1,2].map(i=>Math.min(...corners.map(v=>v[i]))),max:[0,1,2].map(i=>Math.max(...corners.map(v=>v[i])))};return {...l,matrix,corners,...(l.collider?{collider:{...l.collider,matrix:matrix.slice(),bounds}}:{})};}):leaves;
 const subset={placements:[moved],definitions:{[p.objectId]:{leaves:cabinLeaves}}};
 const groups=prepareBuildingInstanceGroups(subset),collision=buildingCollision(subset);
 // Separate landing grilles remain at their authored floor, not on the cabin.
 // Lift only the grille at the stopped cabin; all other floors remain closed.
 const def=baked.definitions[p.objectId],stops=(def.mapFeatures??[]).filter(f=>f.type==='lift'),base=stops.find(f=>f.floor===1);
 const open=doorOpen&&base?stops.find(f=>Math.abs((f.position[1]-base.position[1])*p.scale-worldOffsetY)<.08):null;
 const gates=def.leaves.filter(l=>/(?:^|\/)lift-landing-gate-(-?\d+)\//.test(l.path)).map(l=>{
  const floor=Number(l.path.match(/(?:^|\/)lift-landing-gate-(-?\d+)\//)[1]);
  if(open?.floor!==floor)return l;
  const matrix=l.matrix.slice();matrix[13]+=2.3;
  const corners=l.corners.map(v=>[v[0],v[1]+2.3,v[2]]);
  const bounds={min:[0,1,2].map(i=>Math.min(...corners.map(v=>v[i]))),max:[0,1,2].map(i=>Math.max(...corners.map(v=>v[i])))};
  return {...l,matrix,corners,...(l.collider?{collider:{...l.collider,matrix:matrix.slice(),bounds}}:{})};
 });
 if(gates.length){const gateSubset={placements:[p],definitions:{[p.objectId]:{leaves:gates}}};groups.push(...prepareBuildingInstanceGroups(gateSubset));collision.push(...buildingCollision(gateSubset));}
 return {groups,collision};
}
export function applyLiftCabinPose(T,root,baked,placementId,worldOffsetY,collisionParts,doorOpen=false){
 const pose=liftCabinPose(baked,placementId,worldOffsetY,doorOpen);
 return pose!==null&&applyDoorGeometry(T,root,pose,collisionParts);
}

// Prevent entering an unsupported lift platform footprint at a landing.
// Use compiled collision geometry rather than nominal ASSY dimensions.
export function liftShaftEntryBlocked(baseParts, currentParts, placementId, x, z, feet, landingY, step=.35){
 const base=liftCabinFloor(baseParts,placementId);
 if(!base||Math.abs(feet-landingY)>step)return false;
 if(x<base.min[0]||x>base.max[0]||z<base.min[2]||z>base.max[2]||!Number.isFinite(surfaceHeight(base,x,z)))return false;
 const current=liftCabinFloor(currentParts,placementId);
 const top=current?surfaceHeight(current,x,z):-Infinity;
 return !Number.isFinite(top)||Math.abs(top-landingY)>step;
}
