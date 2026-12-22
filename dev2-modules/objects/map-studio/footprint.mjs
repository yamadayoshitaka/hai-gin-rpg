// Provisional dimensions from BUILDING_REF_001, not measured GLB bounds.
export function footprint(p,cellSize=2){
 const building=p.assetId==='BUILDING_DETAILED_001',swap=p.rotation%180!==0;
 const w=building?(swap?8:6):cellSize,d=building?(swap?6:8):cellSize;
 const x=(p.x+.5)*cellSize,z=(p.z+.5)*cellSize;
 return {minX:x-w/2,maxX:x+w/2,minZ:z-d/2,maxZ:z+d/2};
}
export function canPlace(map,p,ignore=null){
 const a=footprint(p,map.cellSizeM);
 if(a.minX<0||a.minZ<0||a.maxX>map.width*map.cellSizeM||a.maxZ>map.height*map.cellSizeM)return false;
 return !map.instances.some(q=>{if(q===ignore)return false;const b=footprint(q,map.cellSizeM);return a.minX<b.maxX&&a.maxX>b.minX&&a.minZ<b.maxZ&&a.maxZ>b.minZ});
}
