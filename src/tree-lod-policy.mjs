export const TREE_LOD_TARGETS=Object.freeze([1,.2,.05]);
export const TREE_SPECIES=Object.freeze(['oak','pine','birch','cedar','willow']);
export function treeLODEntry(entry,level){
 if(level===0)return entry.url??entry.glb;
 const variant=entry.lod_variants?.['lod-'+level];
 if(!variant||variant.source_id!==entry.id)return null;
 return variant.url??variant.glb??null;
}
export function auditTreeLOD(base,lod,level){
 const target=TREE_LOD_TARGETS[level];
 if(!target||!base.triangles||!base.bounds||!lod.bounds)return {pass:false};
 const ratio=lod.triangles/base.triangles;
 const dimensions=b=>b.max.map((v,i)=>v-b.min[i]);
 const a=dimensions(base.bounds),b=dimensions(lod.bounds);
 const boundsError=Math.max(...a.map((v,i)=>Math.abs(b[i]-v)/Math.max(v,.001)));
 return {ratio,boundsError,pass:ratio<=target&&boundsError<=.05&&base.source_id===lod.source_id};
}

export async function loadApprovedTreeLODs(baseURL=new URL('tree-output/runtime-manifest.json',location.href)){
 try{
 const response=await fetch(baseURL,{cache:'no-cache'});
 if(!response.ok)return new Map();
 const manifest=await response.json(),approved=new Map();
 for(const type of TREE_SPECIES){
 const entry=manifest[type];if(!entry?.source_id)continue;
 const levels=new Map();
 for(const level of [1,2]){
 const v=entry.lod_variants?.['lod-'+level];
 if(v?.audit?.pass===true&&v.source_id===entry.source_id&&v.url)levels.set(level,new URL(v.url,baseURL).href);
 }
 if(levels.size===2)approved.set(type,{sourceId:entry.source_id,levels});
 }
 return approved;
 }catch(e){console.warn('Tree LOD manifest unavailable',e);return new Map();}
}
