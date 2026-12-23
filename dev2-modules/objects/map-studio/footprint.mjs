// Placement dimensions are in map cells; legacy BUILDING_DETAILED_001 retains its bounds.
export function footprint(p,cellSize=2){
 const swap=(p.rotation||0)%180!==0;
 const legacy=p.assetId==='BUILDING_DETAILED_001';
 const widthCells=Number.isInteger(p.widthCells)&&p.widthCells>=1&&p.widthCells<=32?p.widthCells:(legacy?3:1);
 const depthCells=Number.isInteger(p.depthCells)&&p.depthCells>=1&&p.depthCells<=32?p.depthCells:(legacy?4:1);
 const w=(swap?depthCells:widthCells)*cellSize,d=(swap?widthCells:depthCells)*cellSize;
 const x=(p.x+.5)*cellSize,z=(p.z+.5)*cellSize;
 return {minX:x-w/2,maxX:x+w/2,minZ:z-d/2,maxZ:z+d/2};
}
export function canPlace(map,p,ignore=null){
 const a=footprint(p,map.cellSizeM);
 if(a.minX<0||a.minZ<0||a.maxX>map.width*map.cellSizeM||a.maxZ>map.height*map.cellSizeM)return false;
 return !map.instances.some(q=>{if(q===ignore)return false;const b=footprint(q,map.cellSizeM);return a.minX<b.maxX&&a.maxX>b.minX&&a.minZ<b.maxZ&&a.maxZ>b.minZ});
}
