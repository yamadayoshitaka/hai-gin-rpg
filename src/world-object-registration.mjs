import {designRegisteredAsset} from './world-object-design.mjs';
// Reuse existing authored regional layouts; registration is a candidate until GLB and gameplay QA pass.
const aliases=Object.freeze({'inn-review':'inn_001','weapon_shop-review':'weapon_shop_001','item_shop-review':'item_shop_001','church-review':'church_001','manor-review':'manor_noble_001','house-review':'town_house_001','crate-review':'town_crate_001','barrel-review':'cottage_barrel_001','tree-review':'tree_deciduous_001'});
export function validateObjectAudioReferences(assets,audioMaster){
 const ids=new Set((audioMaster?.assets??[]).map(a=>a.audioId));
 const errors=[];
 for(const asset of assets)for(const [event,id] of Object.entries(asset.audio??{})){
  if(id!==null&&(typeof id!=='string'||!ids.has(id)))errors.push({objectId:asset.id,event,audioId:id});
 }
 return {valid:errors.length===0,errors};
}
export function buildWorldObjectRegistration(sites,catalog={}){
 const assets=new Map(),placements=[];
 function add(id,record){if(!assets.has(id))assets.set(id,{id,status:'candidate',...record});}
 for(const s of sites){
  const id='regional_'+s.id;
  add(id,{name:s.name,category:'地域建造物',kind:s.type,theme:s.theme,size:s.size,exterior:{theme:s.theme,footprint:s.size,source:s.asset},interior:{floors:s.floors??[],buildings:s.buildings??[]},sourceAsset:s.asset,qa:['geometry','materials','navigation','collision','lod']});
  placements.push({assetId:id,siteId:s.id,position:s.position,baseHeight:s.baseHeight,entry:s.entry});
  for(const b of s.buildings??[]){const key=aliases[b.assetId]??b.assetId;add(key,{name:catalog[key]?.name??key,kind:'building',sourceAsset:b.assetId,reuse:!!catalog[key]});placements.push({assetId:key,siteId:s.id,localPosition:[b.x,0,b.z],yaw:b.yaw});}
  for(const p of s.props??[]){const key=aliases[p]??p;add(key,{name:catalog[key]?.name??key,kind:'prop',sourceAsset:p,reuse:!!catalog[key]});}
 }
 return {version:1,status:'candidate',assets:[...assets.values()].map(a=>({...designRegisteredAsset(a,catalog),audio:{collision:null,interact:null,open:null,close:null,destroy:null,motion:null,ambient:null,bgm:null,...catalog[a.id]?.audio,...a.audio}})),placements};
}
