// Deterministic lightweight terrain interaction model. No full rigid-body solver.
// 2D height data remains authoritative and effects are serializable.
export const TERRAIN_STATES=['normal','frozen','burning','charred'];
export function applyTerrainImpact(map,{x,z,force=0,radius=1}={}){
 if(!Number.isInteger(x)||!Number.isInteger(z)||x<0||z<0||x>=map.width||z>=map.height)throw Error('invalid impact position');
 if(!Number.isFinite(force)||force<0||force>1000||!Number.isFinite(radius)||radius<=0||radius>32)throw Error('invalid impact');
 const changed=[];const depth=Math.min(4,force*.012);
 for(let j=Math.max(0,z-Math.ceil(radius));j<=Math.min(map.height-1,z+Math.ceil(radius));j++)
 for(let i=Math.max(0,x-Math.ceil(radius));i<=Math.min(map.width-1,x+Math.ceil(radius));i++){
  const dist=Math.hypot(i-x,j-z);if(dist>radius)continue;
  const index=j*map.width+i,cell=map.cells[index];if(cell.tile==='water')continue;
  const falloff=(1-dist/radius)**2,previous=cell.height;
  cell.height=Math.max(-20,Math.min(100,previous-depth*falloff));
  if(cell.height!==previous)changed.push(index);
 }
 return {changed,depth};
}
export function applyTerrainState(map,{x,z,state}={}){
 if(!Number.isInteger(x)||!Number.isInteger(z)||x<0||z<0||x>=map.width||z>=map.height)throw Error('invalid state position');
 if(!TERRAIN_STATES.includes(state))throw Error('invalid terrain state');
 const cell=map.cells[z*map.width+x];cell.effect=state;return cell;
}
export function stepTerrainEffects(map,{temperatureC=20,rain=false,seconds=1}={}){
 if(![temperatureC,seconds].every(Number.isFinite)||seconds<0||seconds>3600)throw Error('invalid environment');
 let changed=0;
 for(const cell of map.cells){
  const old=cell.effect||'normal';
  if(old==='frozen'&&temperatureC>1)cell.effect='normal';
  if(old==='burning'&&(rain||cell.tile==='water'))cell.effect='charred';
  if(old!==cell.effect)changed++;
 }
 return changed;
}
