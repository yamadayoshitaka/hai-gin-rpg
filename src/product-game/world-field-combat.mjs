export const ATTACK_STRENGTHS=Object.freeze({weak:{power:.65,cooldown:.65,duration:1.45,clip:'slash_diag'},medium:{power:1,cooldown:1,duration:1.65,clip:'slash_down'},strong:{power:1.55,cooldown:1.45,duration:1.78,clip:'high_heavy'}});
import {COMBO_TECHNIQUES,MAX_CHAIN,STRENGTH_LABELS,recognizeTechnique,enqueueAttack,techniqueDamage} from './field-combos.mjs';
import {updateStagger} from './actor-impact.mjs';
import {CombatActionRuntime} from './combat-action-runtime.js';
import {availableCombatSkills,combatJobId} from './combat-action-spec.js';
// Coordinates use metres (one existing battle cell = one metre), never five metre map chips.
export function createFieldCombat({width,height,playerHp=100,playerMp=100,enemyStates=new Map(),playerJobId='sword',playerRarity='N',actionDuration=()=>null}){
 const runtime=new CombatActionRuntime({width,height}),player={id:0,team:0,jobId:combatJobId(playerJobId)??'sword',rarity:playerRarity,alive:playerHp>0,hp:playerHp,maxHp:100,mp:playerMp,maxMp:100,x:0,z:0,height:0};
 const skillsFor=u=>availableCombatSkills(u.jobId,u.rarity),basicSkill=u=>skillsFor(u).find(s=>s.kind==='damage'&&s.mp===0)??skillsFor(u).find(s=>s.kind==='damage'),skill=basicSkill(player),units=[player],byId=new Map();let disengageAt=null;let active=false,target=null,weaponDrawn=false,lockedKey=null,lockEnabled=false,autoSheathe=false;let pendingHit=null;let lastAction=null;let actionSerial=0;let chain=[],chainAt=-Infinity,chainTarget=null,buffer=[];const resetCombo=()=>{chain=[];chainAt=-Infinity;chainTarget=null;buffer.length=0;};const readyAt=()=>Math.max(player._skillNext?.[skill?.id]||0,player.combatPoseUntil||0);const clipTime=(clip,fallback)=>{const t=Number(actionDuration(clip));return Number.isFinite(t)&&t>0?t:fallback;};
 const specials=()=>{const options=skillsFor(player).filter(s=>s.mp>0&&['damage','heal','restore','buff'].includes(s.kind)&&!s.mountedOnly);if(player.jobId==='sword')options.unshift({id:'field-sword-special',name:'渾身の一撃',kind:'damage',mp:20,cooldown:7,range:2.6,power:60,animation:'step_slash',effect:'heavy'});return options;};
 const distance=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
 // Skill reach is measured to the target body surface, not its centre.
 const reach=s=>s.range+(player.jobId==='sword'?.35:0);
 function bind(placements,origin=[0,0]){pendingHit=null;units.length=1;byId.clear();for(const p of placements){const key=p.id;let state=enemyStates.get(key);if(!state){state={hp:100,alive:true};enemyStates.set(key,state);}const u={id:units.length,team:1,jobId:combatJobId(p.jobId??p.jobName)??'sword',rarity:p.rarity??'N',maxHp:100,mp:100,maxMp:100,...state,x:p.position[0],z:p.position[2],height:p.position[1],placement:p,key};units.push(u);byId.set(key,u);p.alive=u.alive;p.hp=u.hp;}target=null;active=false;disengageAt=null;weaponDrawn=false;lockedKey=null;lockEnabled=false;resetCombo();}
 function sync(){for(const u of units.slice(1)){const p=u.placement;u.x=p.position[0];u.z=p.position[2];u.height=p.position[1];p.hp=u.hp;p.alive=u.alive;}}
 function syncStates(){for(const u of units.slice(1)){u.placement.hp=u.hp;u.placement.mp=u.mp;u.placement.alive=u.alive;u.placement.impactDisabled=!!(u.impact?.down||u.impact?.recovering);u.placement.action=u.hp<=0?'dead':u.impact?.down?'down':u.impact?.recovering?'get-up':u.combatPoseUntil>runtime.time?'attack':null;enemyStates.set(u.key,{hp:u.hp,mp:u.mp,alive:u.alive});}}
 function tick(dt,x,y,z,{canHit=()=>true,hp=player.hp}={}){
  player.x=x;player.z=z;player.height=y;player.hp=Math.min(hp,100);player.alive=player.hp>0;sync();
  runtime.beginTick(dt,units);if(pendingHit&&runtime.time>=pendingHit.at){const p=pendingHit;pendingHit=null;if(player.alive&&!player.impact?.down&&p.victim.alive&&Math.abs(p.victim.height-player.height)<1.8&&canHit(player,p.victim)&&distance(player,p.victim)<=p.spec.range){if(p.stealth){if(p.victim.placement.alertState==='unaware'){runtime.damageUnit(p.victim,p.victim.hp*10,player,'physical',true);if(p.victim.hp<=0)p.victim.placement.alertState='dead';}}else {const before=p.victim.hp;if(runtime.fireSkill(player,p.spec,p.victim,units)&&p.victim.hp<before)p.onHit(canHit);}}}for(const u of units){const previous=u._impactHp??u.hp;const wasDown=u.impact?.down;u.impact=updateStagger(u.impact??{},runtime.time,{hit:Math.max(0,previous-u.hp)*2.5,guard:(u.guardUntil??0)>runtime.time});if(wasDown&&!u.impact.down)u.recoverUntil=runtime.time+.8;u.impact.recovering=(u.recoverUntil??0)>runtime.time;u._impactHp=u.hp;}const candidates=units.slice(1).filter(u=>u.alive&&u.hp>0&&(u.placement.alertState===undefined||u.placement.alertState==='detected'||(active&&u===target))&&((active&&u===target)||(Math.abs(u.height-y)<1.8&&canHit(player,u)))).sort((a,b)=>distance(a,player)-distance(b,player));
  const locked=lockEnabled?candidates.find(u=>u.key===lockedKey&&distance(u,player)<12):null;target=locked??candidates[0]??null;const d=target?Math.hypot(distance(target,player),target.height-y):Infinity;const wasActive=active;if(d<(wasActive?12:6.5))disengageAt=null;else if(disengageAt===null)disengageAt=runtime.time;active=player.alive&&!!target&&(d<6.5||(wasActive&&(disengageAt===null||runtime.time-disengageAt<3)));if(!active){lockedKey=null;lockEnabled=false;if(wasActive||lastAction?.id==='stealth-kill')autoSheathe=true;if(autoSheathe&&runtime.time>=(player.combatPoseUntil||0)){weaponDrawn=false;autoSheathe=false;if(lastAction?.id==='stealth-kill')lastAction=null;}}else {autoSheathe=false;weaponDrawn=true;if(!wasActive)lockEnabled=true;if(lockEnabled)lockedKey=target.key;}
  if(active)for(const u of candidates){if(u.impact?.down||u.impact?.recovering)continue;const skill=basicSkill(u);if(!skill||Math.abs(u.height-y)>=1.8||!canHit(u,player)||distance(u,player)>skill.range||runtime.time<(u._skillNext?.[skill.id]||0))continue;if(runtime.fireSkill(u,skill,player,units))u.combatPoseUntil=runtime.time+.55;}
  if(!active||!player.alive||!target?.alive||(chainTarget!==null&&chainTarget!==target.key)||buffer.some(c=>c.target!==target.key))resetCombo();
  else if(buffer.length&&runtime.time-buffer[0].at>12)resetCombo();
  else if(buffer.length&&runtime.time>=readyAt()&&Math.abs(target.height-player.height)<1.8&&canHit(player,target)&&distance(player,target)<=(skill?reach(skill):0)){const command=buffer.shift();if(runtime.time-command.at<=12)attack({canHit,strength:command.strength,buffered:true});else resetCombo();}
  else if(!buffer.length&&runtime.time-Math.max(chainAt,readyAt())>1.6)resetCombo();
  syncStates();return {active,target:active?target:null,hp:player.hp,mp:player.mp};
 }
 function pushTarget(victim,amount,canHit){if(!victim.alive||!victim.placement)return;const dx=victim.x-player.x,dz=victim.z-player.z,d=Math.hypot(dx,dz);if(d<.001)return;for(const fraction of [1,.75,.5,.25]){const nx=victim.x+dx/d*amount*fraction,nz=victim.z+dz/d*amount*fraction;if(nx<0||nz<0||nx>=width||nz>=height||!canHit(victim,{...victim,x:nx,z:nz}))continue;victim.x=nx;victim.z=nz;victim.placement.position[0]=nx;victim.placement.position[2]=nz;return;}}
 function attack({canHit=()=>true,strength='medium',buffered=false}={}){
  const grade=ATTACK_STRENGTHS[strength];if(!skill||!grade)return false;
  if(!active||!target?.alive||!player.alive||(player.impact?.down||player.impact?.recovering)||player.mp<skill.mp)return false;
  const comboEnabled=player.jobId==='sword'&&Object.hasOwn(STRENGTH_LABELS,strength);
  if(chainTarget!==null&&chainTarget!==target.key)resetCombo();
  if(runtime.time<readyAt()){if(!buffered&&comboEnabled)enqueueAttack(buffer,{strength,target:target.key,at:runtime.time},chain.length);return false;}
  if(Math.abs(target.height-player.height)>=1.8||!canHit(player,target)||distance(player,target)>reach(skill)){if(!buffered&&comboEnabled)enqueueAttack(buffer,{strength,target:target.key,at:runtime.time},chain.length);return false;}
  const previous=comboEnabled&&chainTarget===target.key&&(buffered||runtime.time-Math.max(chainAt,readyAt())<=1.6)&&chain.length<MAX_CHAIN?chain:[];
  let commands=comboEnabled?[...previous,strength]:[],technique=recognizeTechnique(commands);
  if(!technique&&commands.length>1&&!COMBO_TECHNIQUES.some(t=>commands.every((c,i)=>c===t.strengths[i]))){commands=[strength];}
  const clip=technique?.clip??(player.jobId==='sword'?grade.clip:skill.animation),duration=clipTime(clip,grade.duration);
  const power=techniqueDamage(Math.max(1,Math.round(skill.power*grade.power)),technique),cooldown=Math.max(duration,skill.cooldown*grade.cooldown);
  const spec={...skill,range:reach(skill),power,cooldown};const victim=target;const hit=player.jobId==='sword'?!pendingHit:runtime.fireSkill(player,spec,victim,units);
  if(hit){if(player.jobId==="sword"){pendingHit={at:runtime.time+duration*.4,victim,spec,onHit:(canHit)=>{const recoil=strength==="strong"?.65:strength==="medium"?.3:.12;const continuing=!technique&&COMBO_TECHNIQUES.some(t=>commands.length<t.strengths.length&&commands.every((v,i)=>v===t.strengths[i]));const room=Math.max(0,reach(skill)-distance(player,victim)-.05);pushTarget(victim,technique?Math.max(recoil,.85):continuing?Math.min(recoil,room):recoil,canHit);}};}chain=technique?[]:commands;chainAt=runtime.time;chainTarget=target.key;lastAction={serial:++actionSerial,targetId:target.id,id:technique?.id??'basic-'+strength,animation:clip,effect:skill.effect,strength,technique:technique?.name??null,comboLength:technique?commands.length:chain.length};player.combatPoseUntil=runtime.time+duration;syncStates();}
  return hit;
 }
 function useSkill(id,{canHit=()=>true}={}){
  const selected=specials().find(s=>s.id===id);if(!selected||!active||!player.alive||(player.impact?.down||player.impact?.recovering))return false;
  const self=['heal','restore','buff'].includes(selected.kind);if(!self&&selected.kind!=='damage')return false;
  const victim=self?player:target;if(!victim?.alive||(!self&&(Math.abs(victim.height-player.height)>=1.8||!canHit(player,victim)||distance(player,victim)>selected.range)))return false;
  if(player.mp<selected.mp||runtime.time<(player._skillNext?.[id]||0))return false;
  const ok=runtime.fireSkill(player,selected,victim,units);if(ok){resetCombo();lastAction={serial:++actionSerial,targetId:victim.id,id:selected.id,animation:selected.animation,effect:selected.effect};player.combatPoseUntil=runtime.time+clipTime(selected.animation,1.62);syncStates();}return ok;
 }
 function stealthTarget({canHit=()=>true}={}){
  if(active||!player.alive||pendingHit)return null;
  return units.slice(1).filter(u=>{if(!u.alive||u.hp<=0||u.placement.alertState!=='unaware'||Math.abs(u.height-player.height)>=1.2)return false;const dx=player.x-u.x,dz=player.z-u.z,d=Math.hypot(dx,dz),yaw=u.placement.yaw||0;return d>.05&&d<=2.15&&(Math.sin(yaw)*dx+Math.cos(yaw)*dz)/d<=-.5&&canHit(player,u);}).sort((a,b)=>distance(a,player)-distance(b,player))[0]??null;
 }
 function stealthKill({canHit=()=>true}={}){
  sync();const victim=stealthTarget({canHit});if(!victim)return false;
  weaponDrawn=true;pendingHit={stealth:true,at:runtime.time+clipTime('slash_diag',1.45)*.4,victim,spec:{range:2.15}};lastAction={serial:++actionSerial,targetId:victim.id,id:'stealth-kill',animation:'slash_diag',effect:skill?.effect};player.combatPoseUntil=runtime.time+clipTime('slash_diag',1.45);syncStates();return true;
 }
 function toggleLock(){if(lockEnabled){lockedKey=null;lockEnabled=false;return false;}if(!active||!target?.alive)return false;lockEnabled=true;lockedKey=target.key;return true;}
 function setWeaponDrawn(drawn){if(!player.alive||(!drawn&&active))return false;weaponDrawn=!!drawn;return true;}
 function guard(){if(!active||!player.alive)return false;pendingHit=null;resetCombo();lastAction=null;player.combatPoseUntil=runtime.time;player.guardUntil=runtime.time+.9;return true;}
 return {bind,tick,attack,guard,useSkill,stealthTarget,stealthKill,toggleLock,get lockedTarget(){return lockedKey===null?null:byId.get(lockedKey)??null;},setWeaponDrawn,get weaponDrawn(){return weaponDrawn;},get skills(){return skillsFor(player);},get specials(){return specials();},get techniques(){return player.jobId==='sword'?COMBO_TECHNIQUES:[];},get combo(){return {count:lastAction?.technique&&player.combatPoseUntil>runtime.time?lastAction.comboLength:chain.length,queued:buffer.length,technique:lastAction?.technique&&player.combatPoseUntil>runtime.time?lastAction.technique:null};},runtime,player,get units(){return units.slice();},get active(){return active;},get target(){return target;},get actionSpec(){return player.combatPoseUntil>runtime.time?lastAction:null;},get action(){return player.combatPoseUntil>runtime.time?'attack':player.guardUntil>runtime.time?'guard':null;}};
}
