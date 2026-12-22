export function groundAt(map,tiles,x,z){
 const s=map.cellSizeM,i=Math.floor(x/s),j=Math.floor(z/s);
 if(i<0||j<0||i>=map.width||j>=map.height)return null;
 const c=map.cells[j*map.width+i],t=tiles.get(c.tile);if(!t?.walkable)return null;
 const f=z/s-j;return c.height+(t.shape==='slope'?f:t.shape==='steps'?Math.floor(f*4)*.25:0);
}
export function moveWalker(map,tiles,obstacles,p,dx,dz){
 let q={...p};for(const [a,b] of [[dx,0],[0,dz]]){const x=q.x+a,z=q.z+b,y=groundAt(map,tiles,x,z);if(y===null||Math.abs(y-q.y)>.35)continue;
 if(obstacles.some(o=>x>o.minX-.25&&x<o.maxX+.25&&z>o.minZ-.25&&z<o.maxZ+.25&&y<o.maxY&&y+1.7>o.minY))continue;
 q={x,y,z};}return q;
}
