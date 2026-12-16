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
