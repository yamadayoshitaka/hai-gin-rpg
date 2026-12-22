// Y-up metres. Tile surface geometry; no GLB replacement.
export function terrainMesh(tile,height=0,size=2){
 if(!Number.isFinite(height)||!Number.isFinite(size)||size<=0)throw Error('invalid terrain dimensions');
 const h=size/2,vertices=[],indices=[];
 const quad=(a,b,c,d)=>{const i=vertices.length/3;vertices.push(...a,...b,...c,...d);indices.push(i,i+1,i+2,i,i+2,i+3)};
 const surface=(z0,z1,y0,y1)=>quad([-h,y0,z0],[-h,y1,z1],[h,y1,z1],[h,y0,z0]);
 if(tile.shape==='slope')surface(-h,h,height,height+1);
 else if(tile.shape==='steps'){for(let i=0;i<4;i++){const z=-h+i*size/4,y=height+i*.25;surface(z,z+size/4,y,y);if(i)quad([-h,y-.25,z],[-h,y,z],[h,y,z],[h,y-.25,z]);}}
 else if(tile.shape==='cliff'){surface(-h,h,height+2,height+2);quad([-h,height,-h],[-h,height+2,-h],[h,height+2,-h],[h,height,-h]);}
 else surface(-h,h,height,height);
 return {vertices,indices,walkable:tile.walkable};
}
export function placementTransform(p,map){const c=map.cells[p.z*map.width+p.x];return {position:[(p.x+.5)*map.cellSizeM,c.height,(p.z+.5)*map.cellSizeM],rotationY:-p.rotation*Math.PI/180};}
