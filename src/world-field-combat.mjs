import {CombatActionRuntime} from './combat-action-runtime.js';
import {availableCombatSkills} from './combat-action-spec.js';
// Coordinates use metres (one existing battle cell = one metre), never five metre map chips.
export function createFieldCombat({width,height,playerHp=100,playerMp=100,enemyStates=new Map()}){
 const runtime=new CombatActionRuntime({width,height}),player={id:0,team:0,jobId:'sword',rarity:'N',alive:playerHp>0,hp:playerHp,maxHp:100,mp:playerMp,maxMp:100,x:0,z:0,height:0};
 const skill=availableCombatSkills('sword','N').find(s=>s.id==='sword_slash'),units=[player],byId=new Map();let active=false,target=null;
 const distance=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
 function bind(placements,origin=[0,0]){units.length=1;byId.clear();for(const p of placements){const key=p.id;let state=enemyStates.get(key);if(!state){state={hp:100,alive:true};enemyStates.set(key,state);}const u={id:units.length,team:1,jobId:'sword',rarity:'N',maxHp:100,mp:100,maxMp:100,...state,x:p.position[0],z:p.position[2],height:p.position[1],placement:p,key};units.push(u);byId.set(key,u);p.alive=u.alive;p.hp=u.hp;}target=null;active=false;}
 function sync(){for(const u of units.slice(1)){const p=u.placement;u.x=p.position[0];u.z=p.position[2];u.height=p.position[1];p.hp=u.hp;p.alive=u.alive;}}
 function syncStates(){for(const u of units.slice(1)){u.placement.hp=u.hp;u.placement.alive=u.alive;u.placement.action=u.combatPoseUntil>runtime.time?'attack':u.hp<=0?'dead':null;enemyStates.set(u.key,{hp:u.hp,alive:u.alive});}}
 function tick(dt,x,y,z,{canHit=()=>true,hp=player.hp}={}){
  player.x=x;player.z=z;player.height=y;player.hp=Math.min(hp,100);player.alive=player.hp>0;sync();
  runtime.beginTick(dt,units);const candidates=units.slice(1).filter(u=>u.alive&&u.hp>0&&Math.abs(u.height-y)<1.8&&canHit(player,u)).sort((a,b)=>distance(a,player)-distance(b,player));
  target=candidates[0]??null;const d=target?distance(target,player):Infinity;active=player.alive&&d<(active?8:6.5);
  if(active)for(const u of candidates){if(distance(u,player)>skill.range||runtime.time<(u._skillNext?.[skill.id]||0))continue;if(runtime.fireSkill(u,skill,player,units))u.combatPoseUntil=runtime.time+.55;}
  syncStates();return {active,target:active?target:null,hp:player.hp,mp:player.mp};
 }
 function attack({power=skill.power,mp=0,cooldown=skill.cooldown,range=skill.range,canHit=()=>true}={}){
  if(!active||!target?.alive||!player.alive||!canHit(player,target)||distance(player,target)>range||runtime.time<(player._skillNext?.[skill.id]||0)||player.mp<mp)return false;
  const hit=runtime.fireSkill(player,{...skill,power,mp,cooldown,range},target,units);if(hit){player.combatPoseUntil=runtime.time+.6;syncStates();}return hit;
 }
 function guard(){if(!active||!player.alive)return false;player.guardUntil=runtime.time+.9;return true;}
 return {bind,tick,attack,guard,runtime,player,get active(){return active;},get target(){return target;},get action(){return player.combatPoseUntil>runtime.time?'attack':player.guardUntil>runtime.time?'guard':null;}};
}
