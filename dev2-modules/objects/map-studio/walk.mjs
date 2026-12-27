import {canonicalRelief,reliefHeight} from './terrain-relief.mjs';
import {rockTerrainRise} from './terrain.mjs';
// Build the actual browser collision map from the compiler's exact rendered surface.
export function buildWalkMap(compiled){
 return {width:compiled.width,height:compiled.height,cellSizeM:compiled.cellSizeM,cells:compiled.walkCells.map(c=>({...c,tile:c.tile||c.shape+':'+c.walkable,effect:c.effect||'normal',surfaceRelief:freezeRelief(c.surfaceRelief)}))};
}
const canonicalCache=new WeakMap();
function freezeRelief(profile){const p=canonicalRelief(profile);if(p){Object.freeze(p);canonicalCache.set(p,p);}return p;}
function collisionRelief(profile){
 if(!Array.isArray(profile))return null;
 // Only immutable compiler snapshots are cached; external mutable callers remain validated.
 if(!Object.isFrozen(profile))return canonicalRelief(profile);
 if(!canonicalCache.has(profile))canonicalCache.set(profile,canonicalRelief(profile));
 return canonicalCache.get(profile);
}
export function groundAt(map,tiles,x,z){
 const s=map.cellSizeM,i=Math.floor(x/s),j=Math.floor(z/s);
 if(i<0||j<0||i>=map.width||j>=map.height)return null;
 const c=map.cells[j*map.width+i],t=tiles.get(c.tile);if(c.walkable===false||c.walkable!==true&&!t?.walkable)return null;
 const f=z/s-j;
 if(Array.isArray(c.heightCorners)&&c.heightCorners.length===4){
  return reliefHeight(c.heightCorners,collisionRelief(c.surfaceRelief),x/s-i,f);
 }
 if(t?.shape==='steps'||t?.shape==='cliff'||t.shape==='water')return c.height+(t.shape==='steps'?Math.floor(f*4)*.25:t.shape==='cliff'?2:0);
 const corner=(cx,cz)=>{let sum=0,n=0;for(let dz=-1;dz<=0;dz++)for(let dx=-1;dx<=0;dx++){let ax=cx+dx,az=cz+dz;if(ax<0||az<0||ax>=map.width||az>=map.height)continue;const q=map.cells[az*map.width+ax],shape=tiles.get(q.tile)?.shape;if(['cliff','steps','water'].includes(shape))continue;sum+=q.height+(shape==='slope'?.5:0);n++}return n?sum/n:0};
 const u=x/s-i,a=corner(i,j),b=corner(i+1,j),d=corner(i,j+1),e=corner(i+1,j+1);
 // Match the two rendered triangles [a,d,e] and [a,e,b], split at u=f.
 const base=u<=f ? a*(1-f)+d*(f-u)+e*u : a*(1-u)+e*f+b*(u-f);
 if(c.tile!=='rock'&&!map.cells.some((v,k)=>v.tile==='rock'&&Math.abs(k%map.width-i)<=3&&Math.abs(Math.floor(k/map.width)-j)<=3))return base;
 // Rock geometry uses bilinear corner interpolation plus the same sampled rise.
 const bilinear=a*(1-u)*(1-f)+b*u*(1-f)+d*(1-u)*f+e*u*f;
 return bilinear+rockTerrainRise(map,x/s,z/s);
}
// Substeps prevent fast movement from tunnelling through walls and blocked tiles.
export function moveWalker(map,tiles,obstacles,p,dx,dz){
 if(!Number.isFinite(dx)||!Number.isFinite(dz))return {...p};
 const steps=Math.max(1,Math.ceil(Math.max(Math.abs(dx),Math.abs(dz))/(map.cellSizeM/8)));
 const sx=dx/steps,sz=dz/steps;let q={...p};
 for(let n=0;n<steps;n++){
  for(const [a,b] of [[sx,0],[0,sz]]){
   if(a===0&&b===0)continue;
   const x=q.x+a,z=q.z+b,base=groundAt(map,tiles,x,z);
   if(base===null)continue;
   // Natural slopes steeper than 40 degrees are not traversable; explicit steps remain step-height governed.
   const tile=tiles.get(map.cells[Math.floor(z/map.cellSizeM)*map.width+Math.floor(x/map.cellSizeM)].tile);
   if(!['steps','cliff'].includes(tile?.shape)){
    const probe=Math.min(.25,map.cellSizeM/8),samples=[[probe,0],[-probe,0],[0,probe],[0,-probe]];
    const heights=samples.map(([px,pz])=>groundAt(map,tiles,x+px,z+pz));
    const gx=heights[0]!==null&&heights[1]!==null?(heights[0]-heights[1])/(2*probe):0;
    const gz=heights[2]!==null&&heights[3]!==null?(heights[2]-heights[3])/(2*probe):0;
    if(Math.hypot(gx,gz)>Math.tan(40*Math.PI/180))continue;
   }
   const surfaces=obstacles.filter(o=>o.walkSurface&&x>=o.minX&&x<=o.maxX&&z>=o.minZ&&z<=o.maxZ).map(o=>o.maxY);
   surfaces.push(base);
   const y=surfaces.filter(h=>Math.abs(h-q.y)<=.35).sort((a,b)=>b-a)[0];
   if(y===undefined)continue;
   // Shared shell clearance, independent of object ID. Check a body-radius footprint.
   const obstructed=[[0,0],[.25,0],[-.25,0],[0,.25],[0,-.25]].some(([dx,dz])=>{const X=(x+dx)/map.cellSizeM,Z=(z+dz)/map.cellSizeM,i=Math.floor(X),j=Math.floor(Z);if(i<0||i>=map.width||j<0||j>=map.height)return true;return (map.cells[j*map.width+i].shells||[]).some(([a,b,d,e])=>{const u=X-i,f=Z-j,h=u<=f?a*(1-f)+d*(f-u)+e*u:a*(1-u)+e*f+b*(u-f);return h>=y-.15&&h<y+1.8;});});if(obstructed)continue;
   if(obstacles.some(o=>x>o.minX-.25&&x<o.maxX+.25&&z>o.minZ-.25&&z<o.maxZ+.25&&y<o.maxY-1e-5&&y+1.7>o.minY))continue;
   q={x,y,z};
  }
 }
 return q;
}
