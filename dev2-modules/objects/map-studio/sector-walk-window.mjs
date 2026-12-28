// Read-only seam window: expose neighboring cell/obstacle data in one coordinate frame.
// The caller must supply authoritative compiled maps, not scenery LOD meshes.
export function createSectorWalkWindow(sectors,centerId,getData){
 const center=sectors.find(s=>s.id===centerId);
 if(!center)throw Error('unknown sector');
 const width=120,height=90,cellSizeM=4;
 const cells=Array.from({length:width*height*9},()=>({walkable:false,tile:null,height:0}));
 const obstacles=[],tiles=new Map();
 for(const s of sectors){
  const dx=s.x-center.x,dz=s.z-center.z;
  if(Math.abs(dx)>1||Math.abs(dz)>1)continue;
  const data=getData(s.id);if(!data||data.collisionReady===false)continue;
  for(const [key,value] of data.tiles||[])tiles.set(key,value);
  const m=data.map;
  if(m.width!==width||m.height!==height||m.cellSizeM!==cellSizeM||m.cells.length!==width*height)throw Error('invalid sector map');
  for(let z=0;z<height;z++)for(let x=0;x<width;x++)
   cells[((dz+1)*height+z)*width*3+(dx+1)*width+x]=m.cells[z*width+x];
  const ox=(dx+1)*480,oz=(dz+1)*360;
  for(const o of data.obstacles||[])obstacles.push({...o,minX:o.minX+ox,maxX:o.maxX+ox,minZ:o.minZ+oz,maxZ:o.maxZ+oz});
 }
 return {map:{width:width*3,height:height*3,cellSizeM,cells},obstacles,tiles,
  toWindow:p=>({...p,x:p.x+480,z:p.z+360}),
  fromWindow:p=>({...p,x:p.x-480,z:p.z-360})};
}

