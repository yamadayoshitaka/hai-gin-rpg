// DEV2 natural terrain ASSY three-layer contract, independent of the renderer.
// L1 shared-boundary geometry / riverbed / cliffs / collision
// L2 seamless PBR surface / water surface
// L3 independent instanced vegetation / rocks / foam / spray
export const NATURAL_ASSY_LAYERS=Object.freeze(['geometry','surface','detail']);
const isObject=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
export function validateNaturalAssy(assy){
 if(!isObject(assy)||typeof assy.id!=='string'||!assy.id.trim())throw Error('ASSY id required');
 if(!isObject(assy.layers))throw Error('three layers required');
 for(const name of NATURAL_ASSY_LAYERS)if(!isObject(assy.layers[name]))throw Error('missing '+name+' layer');
 if(Object.keys(assy.layers).some(x=>!NATURAL_ASSY_LAYERS.includes(x)))throw Error('unknown layer');
 const g=assy.layers.geometry,s=assy.layers.surface,d=assy.layers.detail;
 if(!g.sharedBoundaryId||typeof g.sharedBoundaryId!=='string')throw Error('shared boundary required');
 if(!g.heightfieldId||typeof g.heightfieldId!=='string')throw Error('heightfield required');
 if(g.collisionHeightfieldId!==g.heightfieldId)throw Error('collision must use visual heightfield');
 if(!Array.isArray(s.materials)||!s.materials.length)throw Error('PBR materials required');
 for(const m of s.materials){
  if(!isObject(m)||!m.assetId||!m.albedo||!m.normal||!m.roughness)throw Error('incomplete PBR material');
  if(m.seamless!==true)throw Error('surface must be seamless');
 }
 if(!Array.isArray(d.instances))throw Error('detail instances required');
 for(const i of d.instances){
  if(!isObject(i)||!i.assetId||!Number.isInteger(i.count)||i.count<0||!Array.isArray(i.lods)||i.lods.join(',')!=='near,mid,far')throw Error('invalid detail LOD instance');
  if(i.type==='grass'&&i.billboardOnly===true)throw Error('near grass must be 3D');
 }
 return {id:assy.id,layerOrder:[...NATURAL_ASSY_LAYERS],sharedBoundaryId:g.sharedBoundaryId,materialCount:s.materials.length,instanceCount:d.instances.reduce((n,i)=>n+i.count,0),status:'contract_valid_not_render_approved'};
}
