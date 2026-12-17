import {compileBuilding,createBuildingModel,disposeBuildingModel} from './building-compiler.mjs';
// Store one compiled definition per object ID and independent placement transforms.
export function bakeBuildings(map,master){
 const definitions={},placements=[],ids=new Set();
 for(const p of map.buildings||[]){
  if(typeof p.id!=='string'||!p.id||ids.has(p.id)||typeof p.objectId!=='string'||!Array.isArray(p.position)||p.position.length!==3||!p.position.every(Number.isFinite)||!Number.isFinite(p.yaw??0)||!Number.isFinite(p.scale??1)||(p.scale??1)<=0)throw Error('Invalid building placement');
  ids.add(p.id);if(!Object.hasOwn(definitions,p.objectId))Object.defineProperty(definitions,p.objectId,{value:compileBuilding(master,p.objectId),enumerable:true});
  placements.push({id:p.id,objectId:p.objectId,position:p.position.slice(),yaw:p.yaw??0,scale:p.scale??1});
 }
 return {version:1,definitions,placements,architectureMaterials:structuredClone(master.architectureMaterials||{})};
}
export function restoreBuildings(T,baked){
 const group=new T.Group();if(!baked)return group;
 const master={architectureMaterials:baked.architectureMaterials};
 // Combine instances of each material/shape across all placements.
 const buckets=new Map();
 for(const p of baked.placements){const def=baked.definitions[p.objectId];if(!def)throw Error('Missing compiled building');
 const transform=new T.Matrix4().compose(new T.Vector3(...p.position),new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),p.yaw),new T.Vector3().setScalar(p.scale));
 for(const leaf of def.leaves){const key=leaf.shape+'|'+leaf.material;if(!buckets.has(key))buckets.set(key,[]);buckets.get(key).push({...leaf,matrix:transform.clone().multiply(new T.Matrix4().fromArray(leaf.matrix)).toArray()})}}
 if(buckets.size)group.add(createBuildingModel(T,master,{objectId:'map-buildings',groups:[...buckets.values()],stats:{drawCallsAfter:buckets.size}},true));
 return group;
}
export {disposeBuildingModel};
