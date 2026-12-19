import {COMBO_TECHNIQUES,LEVEL_LABELS,MAX_CHAIN,enqueueAttack,recognizeTechnique,techniqueDamage} from './arena-techniques.mjs';
import {CombatActionRuntime} from './combat-action-runtime.js';
import {availableCombatSkills,combatJobId} from './combat-action-spec.js';
// Coordinates use metres (one existing battle cell = one metre), never five metre map chips.
export function createFieldCombat({width,height,playerHp=100,playerMp=100,enemyStates=new Map(),playerJobId='sword',playerRarity='N'}){
 const runtime=new CombatActionRuntime({width,height}),player={id:0,team:0,jobId:combatJobId(playerJobId)??'sword',rarity:playerRarity,alive:playerHp>0,hp:playerHp,maxHp:100,mp:playerMp,maxMp:100,x:0,z:0,height:0};
 const skillsFor=u=>availableCombatSkills(u.jobId,u.rarity),basicSkill=u=>skillsFor(u).find(s=>s.kind==='damage'),skill=basicSkill(player),units=[player],byId=new Map();let active=false,target=null,weaponDrawn=false,lockedKey=null;let lastAction=null;let actionSerial=0;let chain=[],chainAt=-Infinity,chainTarget=null,buffer=[];
 const distance=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
 function bind(placements,origin=[0,0]){units.length=1;byId.clear();for(const p of placements){const key=p.id;let state=enemyStates.get(key);if(!state){state={hp:100,alive:true};enemyStates.set(key,state);}const u={id:units.length,team:1,jobId:combatJobId(p.jobId??p.jobName)??'sword',rarity:p.rarity??'N',maxHp:100,mp:100,maxMp:100,...state,x:p.position[0],z:p.position[2],height:p.position[1],placement:p,key};units.push(u);byId.set(key,u);p.alive=u.alive;p.hp=u.hp;}target=null;active=false;weaponDrawn=false;lockedKey=null;chain=[];chainTarget=null;chainAt=-Infinity;buffer.length=0;}
 function sync(){for(const u of units.slice(1)){const p=u.placement;u.x=p.position[0];u.z=p.position[2];u.height=p.position[1];p.hp=u.hp;p.alive=u.alive;}}
 function syncStates(){for(const u of units.slice(1)){u.placement.hp=u.hp;u.placement.mp=u.mp;u.placement.alive=u.alive;u.placement.action=u.combatPoseUntil>runtime.time?'attack':u.hp<=0?'dead':null;enemyStates.set(u.key,{hp:u.hp,mp:u.mp,alive:u.alive});}}
 function tick(dt,x,y,z,{canHit=()=>true,hp=player.hp}={}){
  player.x=x;player.z=z;player.height=y;player.hp=Math.min(hp,100);player.alive=player.hp>0;sync();
  runtime.beginTick(dt,units);const candidates=units.slice(1).filter(u=>u.alive&&u.hp>0&&(u.placement.alertState===undefined||u.placement.alertState==='detected')&&Math.abs(u.height-y)<1.8&&canHit(player,u)).sort((a,b)=>distance(a,player)-distance(b,player));
  const locked=lockedKey===null?null:candidates.find(u=>u.key===lockedKey&&distance(u,player)<8);if(!locked)lockedKey=null;target=locked??candidates[0]??null;const d=target?distance(target,player):Infinity;active=player.alive&&d<(active?8:6.5);if(!active)lockedKey=null;if(active)weaponDrawn=true;else if(!player.alive)weaponDrawn=false;
  if(active)for(const u of candidates){const skill=basicSkill(u);if(!skill||distance(u,player)>skill.range||runtime.time<(u._skillNext?.[skill.id]||0))continue;if(runtime.fireSkill(u,skill,player,units))u.combatPoseUntil=runtime.time+.55;}
  if(!active||buffer.some(c=>c.target!==target?.key))buffer.length=0;else if(buffer.length&&runtime.time>=(player._skillNext?.[skill?.id]||0)){const command=buffer.shift();if(runtime.time-command.at<=2)attack({canHit,level:command.level,buffered:true});}syncStates();return {active,target:active?target:null,hp:player.hp,mp:player.mp};
 }
 function attack({canHit=()=>true,level=null,buffered=false}={}){
  if(!skill)return false;
  const {power,mp,cooldown,range}=skill;
  if(!active||!target?.alive||!player.alive||!canHit(player,target)||distance(player,target)>range||player.mp<mp)return false;
  if(runtime.time<(player._skillNext?.[skill.id]||0)){if(!buffered&&player.jobId==='sword'&&Object.hasOwn(LEVEL_LABELS,level))enqueueAttack(buffer,{level,target:target.key,at:runtime.time},chain.length);return false;}
  const comboEnabled=player.jobId==='sword'&&Object.hasOwn(LEVEL_LABELS,level);const previous=comboEnabled&&chainTarget===target.key&&runtime.time-chainAt<=Math.max(1.5,cooldown+.5)&&chain.length<MAX_CHAIN?chain:[];const commands=comboEnabled?[...previous,level]:[];const technique=recognizeTechnique(commands);const hit=runtime.fireSkill(player,{...skill,power:techniqueDamage(power,technique),mp,cooldown,range},target,units);if(hit){chain=technique?[]:commands;chainAt=runtime.time;chainTarget=target.key;lastAction={serial:++actionSerial,targetId:target.id,id:technique?.id??skill.id,animation:technique?.clip??skill.animation,effect:skill.effect};player.combatPoseUntil=runtime.time+.6;syncStates();}return hit;
 }
 function useSkill(id,{canHit=()=>true}={}){
  const selected=skillsFor(player).find(s=>s.id===id);if(!selected||!active||!player.alive)return false;
  const self=['heal','restore','buff'].includes(selected.kind);if(!self&&selected.kind!=='damage')return false;
  const victim=self?player:target;if(!victim?.alive||(!self&&(!canHit(player,victim)||distance(player,victim)>selected.range)))return false;
  if(player.mp<selected.mp||runtime.time<(player._skillNext?.[id]||0))return false;
  const ok=runtime.fireSkill(player,selected,victim,units);if(ok){lastAction={serial:++actionSerial,targetId:victim.id,id:selected.id,animation:selected.animation,effect:selected.effect};player.combatPoseUntil=runtime.time+.6;syncStates();}return ok;
 }
 function stealthTarget({canHit=()=>true}={}){
  if(active||!player.alive)return null;
  return units.slice(1).filter(u=>{if(!u.alive||u.hp<=0||u.placement.alertState!=='unaware'||Math.abs(u.height-player.height)>=1.2)return false;const dx=player.x-u.x,dz=player.z-u.z,d=Math.hypot(dx,dz),yaw=u.placement.yaw||0;return d>.05&&d<=1.8&&(Math.sin(yaw)*dx+Math.cos(yaw)*dz)/d<=-.5&&canHit(player,u);}).sort((a,b)=>distance(a,player)-distance(b,player))[0]??null;
 }
 function stealthKill({canHit=()=>true}={}){
  sync();const victim=stealthTarget({canHit});if(!victim)return false;
  weaponDrawn=true;victim.hp=0;victim.alive=false;victim.placement.alertState='dead';lastAction={serial:++actionSerial,targetId:victim.id,id:'stealth-kill',animation:skill?.animation,effect:skill?.effect};player.combatPoseUntil=runtime.time+.6;syncStates();return true;
 }
 function toggleLock(){if(lockedKey!==null){lockedKey=null;return false;}if(!active||!target?.alive)return false;lockedKey=target.key;return true;}
 function cycleLock({canHit=()=>true}={}){if(!active)return false;const choices=units.slice(1).filter(u=>u.alive&&u.hp>0&&(u.placement.alertState===undefined||u.placement.alertState==='detected')&&distance(u,player)<8&&Math.abs(u.height-player.height)<1.8&&canHit(player,u)).sort((a,b)=>distance(a,player)-distance(b,player)||a.id-b.id);if(!choices.length){lockedKey=null;return false;}const index=choices.findIndex(u=>u.key===(lockedKey??target?.key));target=choices[(index+1)%choices.length];lockedKey=target.key;return true;}
 function setWeaponDrawn(drawn){if(!player.alive||(!drawn&&active))return false;weaponDrawn=!!drawn;return true;}
 function guard(){if(!active||!player.alive)return false;player.guardUntil=runtime.time+.9;return true;}
 return {bind,tick,attack,guard,useSkill,stealthTarget,stealthKill,toggleLock,cycleLock,get lockedTarget(){return lockedKey===null?null:byId.get(lockedKey)??null;},setWeaponDrawn,get weaponDrawn(){return weaponDrawn;},get skills(){return skillsFor(player);},get techniques(){return player.jobId==='sword'?COMBO_TECHNIQUES:[];},runtime,player,get units(){return units.slice();},get active(){return active;},get target(){return target;},get actionSpec(){return player.combatPoseUntil>runtime.time?lastAction:null;},get action(){return player.combatPoseUntil>runtime.time?'attack':player.guardUntil>runtime.time?'guard':null;}};
}
