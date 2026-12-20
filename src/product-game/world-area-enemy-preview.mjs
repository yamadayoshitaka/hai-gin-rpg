import {availableCombatSkills,combatJobId} from './combat-action-spec.js';
import {planLocalRoute} from './architecture-navigation.mjs';
import {createOptimizationChunkIndex} from './optimization-chunk-index.mjs';

// Authored object placements only; no procedural grid.
export const ENEMY_PREVIEW=Object.freeze({modelRef:'commander-female',visibleRadiusM:65,maxVisible:12,detailEnterM:6.5,detailRetainM:8,updateMs:100});
export function planPreviewEnemies(map,p,{heightAt,canPlace=()=>true,density=1}={}){
 if(!p||typeof heightAt!=='function')return [];
 const t=p.tileSize,origin=map.continentOrigin||[0,0],result=[];
 for(const e of p.enemies||map.enemies||[]){const [x,,z]=e.position||[],y=heightAt(p,x/t,z/t);if(!Number.isFinite(y)||!enemyWalkable(p,x,z,y,canPlace))continue;
 result.push({...e,modelRef:e.modelRef||ENEMY_PREVIEW.modelRef,position:[x,y,z],home:[x,y,z],worldPosition:[x+origin[0],z+origin[1]],yaw:e.yaw||0,speed:0,phase:0,alertness:0,alertState:'unaware',lastKnownPlayerPosition:null,alertLostSeconds:0});}
 const originals=result.slice();const used=new Set(result.map(e=>e.id));for(const e of originals){for(let n=1;n<Math.min(3,density);n++){for(let k=0;k<8;k++){const angle=(k+n*2)*Math.PI/4,dist=4+n*2,x=e.home[0]+Math.cos(angle)*dist,z=e.home[2]+Math.sin(angle)*dist,y=heightAt(p,x/t,z/t);if(!Number.isFinite(y)||Math.abs(y-e.home[1])>1.2||!enemyWalkable(p,x,z,y,canPlace)||result.some(o=>Math.hypot(o.position[0]-x,o.position[2]-z)<3))continue;const id=e.id+'-reinforcement-'+n;if(used.has(id))break;used.add(id);result.push({...e,id,position:[x,y,z],home:[x,y,z],worldPosition:[x+origin[0],z+origin[1]],phase:n*2});break;}}}
 return result;
}
function enemyWalkable(p,x,z,y,canPlace){const t=p.tileSize,r=.35;return [[0,0],[-r,-r],[r,r],[-r,r],[r,-r]].every(([a,b])=>{const i=Math.floor((x+a)/t),j=Math.floor((z+b)/t);return i>=0&&j>=0&&i<p.width&&j<p.height&&!!p.collision[j*p.width+i]})&&canPlace(x,y,z,r);}
// Per-enemy perception; callers may supply geometry-aware visibility.
export const ENEMY_LEASH_M=14;
function returnHome(e){e.alertState='returning';e.alertness=0;e.lastKnownPlayerPosition=null;e.route=[];e.routeCooldown=0;}
export function updateEnemyAlert(e,px,pz,dt,{canSee=()=>true}={}){
 const [x,,z]=e.position,[hx,,hz]=e.home??e.position,dx=px-x,dz=pz-z,d=Math.hypot(dx,dz),step=Math.max(0,Math.min(.2,Number.isFinite(dt)?dt:0));
 if(e.alive===false){e.alertState='dead';return e.alertState;}
 if(e.alertState==='returning'){if(Math.hypot(x-hx,z-hz)>.15)return e.alertState;e.alertState='unaware';e.route=[];return e.alertState;}
 const facing=d<.01?1:(Math.sin(e.yaw||0)*dx+Math.cos(e.yaw||0)*dz)/d;
 const visible=d<=10&&Math.hypot(px-hx,pz-hz)<=ENEMY_LEASH_M&&(d<=1.5||facing>=.5)&&canSee(e,px,pz);
 if(!visible&&(e.alertState==='detected'||e.alertState==='suspicious')){returnHome(e);return e.alertState;}
 e.alertness=Math.max(0,Math.min(100,(e.alertness||0)+(visible?50:-20)*step));
 if(visible){e.lastKnownPlayerPosition=[px,pz];e.alertLostSeconds=0;}else e.alertLostSeconds=(e.alertLostSeconds||0)+step;
 const next=e.alertness>=100?'detected':e.alertness>0?'suspicious':'unaware';if(next!==e.alertState){e.route=[];e.routeCooldown=0;}e.alertState=next;return next;
}
export function tickPreviewEnemies(enemies,p,px,pz,dt,{heightAt,canPlace=()=>true,canSee=()=>true}){
 for(const e of enemies){updateEnemyAlert(e,px,pz,dt,{canSee});if(e.alive===false){e.speed=0;continue;}
 const [x,y,z]=e.position,[hx,,hz]=e.home,dist=Math.hypot(px-x,pz-z),returning=e.alertState==='returning';e.speed=0;if(dist>75&&!returning)continue;
 const radius=Math.max(1,Math.min(8,e.patrolRadius||3)),known=e.lastKnownPlayerPosition,investigate=!!known&&['detected','suspicious'].includes(e.alertState),chase=investigate&&e.alertState==='detected';
 if(!returning&&!investigate)e.phase+=dt*.7;
 const job=combatJobId(e.jobId??e.jobName),range=Math.max(0,...(job?availableCombatSkills(job,e.rarity??'N'):[]).filter(s=>s.kind==='damage'&&!s.mountedOnly).map(s=>s.range));
 const ranged=chase&&range>=6;if(ranged&&dist>=range*.55&&dist<=range*.9){e.yaw=Math.atan2(px-x,pz-z);e.route=[];continue;}
 const retreat=ranged&&dist<range*.55&&dist>.05;
 const desired=retreat?[x+(x-px)/dist*2,z+(z-pz)/dist*2]:returning?[hx,hz]:investigate?known:[hx+Math.cos(e.phase)*radius,hz+Math.sin(e.phase)*radius];let [tx,tz]=desired;if(retreat)e.route=[];
 e.routeCooldown=Math.max(0,(e.routeCooldown||0)-dt);
 if(e.route?.length){if(Math.hypot(e.route[0][0]-x,e.route[0][1]-z)<.25)e.route.shift();if(e.route.length)[tx,tz]=e.route[0];}
 const dx=tx-x,dz=tz-z,d=Math.hypot(dx,dz);if(d<(chase?1.6:.10))continue;
 const step=Math.min(d,(chase?1.75:returning?1.4:.85)*dt);
 const inside=(nx,nz)=>Math.hypot(nx-hx,nz-hz)<=ENEMY_LEASH_M+1e-6;
 for(const angle of [0,.65,-.65,1.2,-1.2]){const yaw=Math.atan2(dx,dz)+angle,nx=x+Math.sin(yaw)*step,nz=z+Math.cos(yaw)*step,ny=heightAt(p,nx/p.tileSize,nz/p.tileSize);
 if(!inside(nx,nz)||!Number.isFinite(ny)||Math.abs(ny-y)>.35||!enemyWalkable(p,nx,nz,ny,canPlace)||enemies.some(o=>o!==e&&o.alive!==false&&Math.hypot(o.position[0]-nx,o.position[2]-nz)<.75))continue;
 e.position=[nx,ny,nz];e.yaw=retreat?Math.atan2(px-nx,pz-nz):yaw;e.speed=step/Math.max(.001,dt);break;}
 if(e.speed===0&&e.routeCooldown===0){e.routeCooldown=2;e.route=planLocalRoute([x,z],desired,(a,b)=>{const h=heightAt(p,a/p.tileSize,b/p.tileSize);return inside(a,b)&&Number.isFinite(h)&&Math.abs(h-y)<=1.5&&enemyWalkable(p,a,b,h,canPlace);});}
 }
}
export function selectPreviewEnemies(placements,x,z,{previousDetail=null,quality=0,enabled=true}={}){
 if(!enabled)return {visible:[],detail:null};
 const sorted=placements.map(enemy=>({enemy,d:Math.hypot(enemy.position[0]-x,enemy.position[2]-z)})).filter(a=>a.d<=ENEMY_PREVIEW.visibleRadiusM).sort((a,b)=>a.d-b.d||a.enemy.id.localeCompare(b.enemy.id));
 const visible=sorted.slice(0,ENEMY_PREVIEW.maxVisible);
 const keep=sorted.find(a=>a.enemy.id===previousDetail&&a.d<=ENEMY_PREVIEW.detailRetainM);
 if(keep&&!visible.includes(keep)){visible[visible.length-1]=keep;}
 const candidate=keep||visible.find(a=>a.d<=ENEMY_PREVIEW.detailEnterM);
 return {visible:visible.map(a=>a.enemy),detail:quality>=3?null:candidate?.enemy??null};
}
export function worldCameraTarget({interior=false,nearBuilding=false,nearEnemy=false,moving=false}={}){
 if(interior)return nearEnemy?{distance:1.9,height:.35}:{distance:2.2,height:.25};
 if(nearEnemy)return {distance:5.5,height:2.6};
 return {distance:10.4,height:6.4};
}
export function smoothWorldCamera(previous,target,dt){const k=1-Math.exp(-Math.max(0,Math.min(.1,dt))*5);return previous?{distance:previous.distance+(target.distance-previous.distance)*k,height:previous.height+(target.height-previous.height)*k}:{...target};}

// Shared spatial index, built once per collision array. Never alter collision geometry.
const partIndexes=new WeakMap();
export function localBuildingParts(parts,x,z,radius=0){
 if(!parts?.length)return [];
 let index=partIndexes.get(parts);if(!index){index=createOptimizationChunkIndex(12);for(let i=0;i<parts.length;i++){const part=parts[i];index.upsert({id:String(i),boundsM:[part.min[0],part.min[2],part.max[0],part.max[2]],part});}partIndexes.set(parts,index);}
 return index.query([x-radius,z-radius,x+radius,z+radius]).map(q=>q.part);
}
export function pointBlocked(parts,x,y,z,radius=.2){return parts.some(p=>y+radius>=p.min[1]&&y-radius<=p.max[1]&&x+radius>=p.min[0]&&x-radius<=p.max[0]&&z+radius>=p.min[2]&&z-radius<=p.max[2]);}
