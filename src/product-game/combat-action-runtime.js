import {strengthFromHp} from './battle-command-doctrine.js';
/** Deterministic, renderer-independent job actions and battlefield objects. */
import { COMBAT_OBJECT_SPECS, COMBAT_RULES, availableCombatSkills, combatJobId } from './combat-action-spec.js?v=4.6.51';
import { elevatedRangedStats } from './elevation-combat.js';
import {defensiveDamageMultiplier} from './battle-defensive-doctrine.js';
import { CREATURE_PERFORMANCE, FLYING_CREATURE_ATTACK_RATE, mountableCreature } from './combat-creature-performance.js?v=4.6.39';
import {SUMMON_SUPPORT_PROFILES,DRAGON_LORD_STARFLARE,
 selectSummonHealTarget,selectSummonReviveTarget}
 from './summon-battle-doctrine.js?v=support-first-starflare-v1-20261121';

const distance = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
/** Closest distance to an actual footprint, not merely its centre tile. */
const structureDistance = (o,x,z) => o.bounds ? Math.hypot(
  Math.max(o.bounds.minX-x,0,x-o.bounds.maxX),
  Math.max(o.bounds.minZ-z,0,z-o.bounds.maxZ)) : distance(o,{x,z});
const isAlive = u => u?.alive !== false && (u?.hp ?? 0) > 0;
/** Long chants create an interruptible window before the skill's real impact. */
export const LONG_CAST_SECONDS=Object.freeze({mage:4.0,priest:5.0,summoner:6.0});
// Story sorties may have sparse soldier IDs, while mass battle IDs are dense.
const unitById = (units, id) => units?.[id]?.id === id ? units[id] : units?.find(u => u.id === id);

export class CombatActionRuntime {
  constructor({ width = 232, height = 232, walkable = null, mountForbidden = null } = {}) {
    this.width = width; this.height = height; this.walkable = walkable;
    this.mountForbidden = mountForbidden instanceof Uint8Array && mountForbidden.length === width*height ? mountForbidden : null;
    this.objects = [];
    this.events = [];
    this._unitHitEvents = 0;
    this._unitHitSlots = [];
    this.nextObjectId = 1;
    this.time = 0;
    this.castCount = 0;
    this.objectDamage = 0;
    this._sectors = new Map();
    this._occupancy = null;
    this.onDeath = null;
    this.onRevive = null;
    this.onRelocate = null;
    this.onNavigationChange = null;
  }

  /** Register a map building/door/bridge once, with its real collision cell. */
  registerStructure({ id, x, z, type = 'building', hp = 120, lockLevel = 0,
    walkableWhenOpened = true, bounds = null, blocking = true,
    team = -1, buildingId = null, roofLevel = 0, locked = null,
    height = 0,
    fireDamagePerSecond = 8, burnSeconds = 30 }) {
    if (!Number.isInteger(x) || !Number.isInteger(z)) throw Error('建物座標はマス単位で指定してください');
    if (this.objects.some(o => o.id === id)) throw Error('オブジェクトID重複: ' + id);
    if (bounds && (!['minX','maxX','minZ','maxZ'].every(k=>Number.isFinite(bounds[k])) ||
      bounds.minX>bounds.maxX || bounds.minZ>bounds.maxZ)) throw Error('建物の占有範囲が不正です');
    const o = { id, x, z, type, category: 'structure', team, hp, maxHp: hp,
      lockLevel, buildingId, roofLevel,
      locked: locked == null ? lockLevel > 0 : Boolean(locked),
      opened: false, alive: true, walkableWhenOpened,
      bounds, blocking, fireDamagePerSecond, burnSeconds, burningUntil: 0,
      burnStartedAt: 0, burnAccumulator: 0,
      height: Math.max(0,height), createdAt: this.time, expiresAt: Infinity };
    this.objects.push(o); return o;
  }

  beginTick(dt, units, { occupancy = null, sectors = null, walkable = null } = {}) {
    this.time += dt;
    this.events.length = 0;
    this._unitHitEvents = 0;
    this._unitHitSlots = [];
    this._occupancy = occupancy;
    this._units = units;
    // One O(n) cover index per tick rather than scanning 2000 soldiers per hit.
    this._guardCoverIndex=new Map();
    for(const u of units){
      if(!isAlive(u)||u.jobId!=='shield'||!(Number(u.guardCoverUntil)>this.time)||
         u.guardCoverTargetSquadId==null)continue;
      const key=u.team+':'+String(u.guardCoverTargetSquadId);
      const guards=this._guardCoverIndex.get(key)??[];
      guards.push(u);this._guardCoverIndex.set(key,guards);
    }
    this._sectors = sectors ?? new Map();
    if (walkable) this.walkable = walkable;
    for (const u of units) {
      if (!isAlive(u)) continue;
      if (u.mountId && !this.objects.some(o => o.alive && o.id === u.mountId && o.mountedBy === u.id)) u.mountId = null;
      u.mp ??= COMBAT_RULES.maxMp;
      u.maxMp ??= COMBAT_RULES.maxMp;
      u.rarity ??= 'N';
      u.mp = Math.min(u.maxMp, u.mp + COMBAT_RULES.mpRecoveryPerSecond * dt);
      if ((u.burningUntil || 0) > this.time) {
        u.burnAccum = (u.burnAccum || 0) + dt;
        if (u.burnAccum >= 1) { u.burnAccum -= 1; this.damageUnit(u, 3, null, 'fire'); }
      }
    }
    // Existing objects are updated independently of all soldier animation.
    for (const o of this.objects) {
      if (!o.alive) continue;
      if (o.category === 'structure') {
        if (o.burningUntil > 0) {
          const activeSeconds = Math.max(0, Math.min(this.time, o.burningUntil) -
            Math.max(this.time - dt, o.burnStartedAt));
          o.burnAccumulator += activeSeconds;
          const seconds = Math.floor(o.burnAccumulator);
          if (seconds > 0) {
            o.burnAccumulator -= seconds;
            this.hitStructure(o, seconds * o.fireDamagePerSecond, 'fire');
          }
          if (o.alive && this.time >= o.burningUntil) {
            o.burningUntil = 0; o.burnAccumulator = 0;
            this.event('structureFireEnded', { objectId:o.id });
          }
        }
        continue;
      }
      if (o.mountedBy != null && mountableCreature(o)) {
        const rider = unitById(units, o.mountedBy);
        if (rider && isAlive(rider) && rider.mountId === o.id) { o.x = rider.x; o.z = rider.z; }
        else {
          o.mountedBy = null;
          o.blocking = !o.flying;
        }
      }
      // A living passenger keeps the summoning contract active. If rider
      // death or an external command detaches them, resume the saved timer.
      if (o.category === 'summon' && o.mountedBy == null &&
          o.expiresAt === Infinity && Number.isFinite(o.pausedLifetimeRemaining)) {
        o.expiresAt = this.time + Math.max(8, o.pausedLifetimeRemaining);
        o.pausedLifetimeRemaining = null;
      }
      if (o.category === 'hazard' && this.time >= o.expiresAt - (o.spec.duration - o.spec.fuse)) this.explode(o, units);
      else if (this.time >= o.expiresAt) this.removeObject(o, 'expire');
    }
    // Riders and their creatures share a cell; neither becomes an extra unit.
    if (occupancy) for (const o of this.objects) {
      if (o.alive && o.blocking && o.mountedBy == null && this.inside(o.x, o.z)) {
        const i = o.z * this.width + o.x;
        if (occupancy[i] === -1) occupancy[i] = -2;
      }
    }
    this.tickSummons(dt, units);
    if (this.objects.length > 180) for (let i = this.objects.length - 1; i >= 0; i--)
      if (!this.objects[i].alive && this.time - (this.objects[i].removedAt || 0) > 1) this.objects.splice(i, 1);
  }

  inside(x, z) { return x >= 0 && z >= 0 && x < this.width && z < this.height; }
  groundMountAllowed(x,z){return this.inside(x,z)&&!(this.mountForbidden?.[z*this.width+x]);}
  free(x, z, flying = false) {
    if (!this.inside(x, z)) return false;
    const i = z * this.width + x;
    return (flying || !this.walkable || this.walkable[i] === 1) &&
      (flying || !this._occupancy || this._occupancy[i] === -1);
  }

  /** Flying summons share a separate air lane, independent of ground walls. */
  airspaceClear(source,x,z){
    if(!this.inside(x,z))return false;
    return !this.objects.some(other=>other!==source&&other.alive&&other.flying&&
      Math.abs(other.x-x)<=1&&Math.abs(other.z-z)<=1&&
      Math.abs((other.height||3)-(source?.height||3))<2);
  }
  flightRoofHeight(x,z){
    let roof=2.6;
    for(const o of this.objects){
      if(!o.alive||o.category!=='structure'||o.type!=='building'||!o.bounds)continue;
      if(x>=o.bounds.minX-1&&x<=o.bounds.maxX+1&&
        z>=o.bounds.minZ-1&&z<=o.bounds.maxZ+1)roof=Math.max(roof,o.height+1.5);
    }
    return roof;
  }
  event(type, data) {
    const entry={type,time:this.time,...data};
    if(this.events.length<256){this.events.push(entry);return;}
    // In a 2,000-soldier battle cosmetic events can fill the budget. Never
    // lose a structural collapse: it must also clear world collision and AI.
    if(type.startsWith('structure')||(type==='despawn'&&data.reason==='destroyed')){
      const index=this.events.findIndex(e=>!e.type.startsWith('structure')&&
        !(e.type==='despawn'&&e.reason==='destroyed'));
      if(index>=0)this.events[index]=entry;
    }
  }
  damageUnit(target, amount, attacker, element = 'physical', linked = false, execution = false, attackLevel = null, hitEffect = null) {
    if (target?.category) return this.damageObject(target, amount, attacker, element);
    if (!isAlive(target)) return 0;
    // Commander orders are modifiers on the same hit pipeline used by skills
    // and normal attacks; status effects are applied after the order bonus.
    // A mounted rider hits three times harder. The horse has a SEPARATE
    // health pool and no mirrored damage link to its rider.
    const validMount=attacker?.mountId&&this.objects.some(o=>o.alive&&o.id===attacker.mountId&&o.mountedBy===attacker.id);
    const mountPower=validMount?COMBAT_RULES.mountedDamageMultiplier:1;
    let damage = amount > 0 ? Math.max(1, Math.round(amount*(linked&&element!=='fall'?1:.5)*mountPower *
      (1 + (attacker?.attackBonus || 0)) * (1 + (attacker?.strategistAttackBonus || 0)) *
      (1 + (attacker?.itemAttackBonus || 0)) *
      (attacker?strengthFromHp(attacker.hp,attacker.maxHp):1) *
      (1 - (target.defenseBonus || 0)) * (1 - (target.itemDefenseBonus || 0)) *
      (target.strategistDefenseMultiplier ?? 1))) : 0;
    if ((target.fireWardUntil || 0) > this.time && element === 'fire') damage = 0;
    // One defensive multiplier applies to physical strikes, spells and fire
    // across both the main thread and the AI Worker.
    damage *= defensiveDamageMultiplier(target,element);
    if ((target.guardUntil || 0) > this.time && !execution) {target.guardLevel=attackLevel??target.guardLevel??'mid';const parry=element==='physical'&&attacker&&attacker.team!==target.team&&this.time-(target.guardStartedAt??-Infinity)<=.2;if(parry){damage=0;attacker.parriedUntil=this.time+1.2;attacker.parriedBy=target.id;this.event('parry',{targetId:target.id,sourceId:attacker.id});}else damage*=.1;this.event('guardHit',{targetId:target.id,sourceId:attacker?.id,level:target.guardLevel});}
    if (!execution && (target.absorbUntil || 0) > this.time) { target.hp = Math.min(target.maxHp, target.hp + damage * .25); damage *= .5; }
    damage = execution ? target.hp : Math.max(0, Math.round(damage));
    // Shield knights protect one nominated allied squad by physically absorbing
    // most incoming hostile damage while within eight battle cells. A redirected
    // hit is linked, so it cannot trigger another shield or recurse.
    if(!linked&&damage>0&&attacker&&attacker.team!==target.team&&
       target.squadId!=null&&this._guardCoverIndex?.size){
      const pos=u=>({x:Number(u?.x??u?.cell?.x),z:Number(u?.z??u?.cell?.z)});
      const victim=pos(target);
      const guards=this._guardCoverIndex.get(target.team+':'+String(target.squadId))??[];
      let cover=null,nearest=Infinity;
      for(const u of guards){
        if(u===target||!isAlive(u)||!(Number(u.guardCoverUntil)>this.time))continue;
        const spot=pos(u),distance=Math.hypot(spot.x-victim.x,spot.z-victim.z);
        if(distance<=8&&distance<nearest){cover=u;nearest=distance;}
      }
      if(cover){
        const redirected=Math.max(1,Math.round(damage*.65));
        damage-=redirected;
        this.damageUnit(cover,redirected,null,element,true);
        this.event('shieldCover',{guardId:cover.id,targetId:target.id,
          protectedSquadId:String(target.squadId),absorbed:redirected,
          x:victim.x,z:victim.z});
      }
    }
    const lostHp=Math.min(target.hp,damage);
    target.hp = Math.max(0, target.hp - damage);
    target.hitFlash = .22;
    // Every real HP loss is eligible for visual feedback. A deterministic
    // reservoir spreads the 112 bounded hit events across BOTH armies, rather
    // than discarding all distant/later IDs or sampling only 1 in 5 attacks.
    // This leaves at least 144 of the 256 event slots for skills/structures.
    if(damage>0){
      const seen=++this._unitHitEvents,budget=112;
      const payload={targetId:target.id,sourceId:attacker?.id??null,
        team:target.team,x:target.x,z:target.z,sourceX:attacker?.x,sourceZ:attacker?.z,
        damage,effect:hitEffect??element,element,remainingHp:target.hp,maxHp:target.maxHp};
      if(this._unitHitSlots.length<budget){
        const index=this.events.length;
        this.event('unitHit',payload);
        if(this.events.length>index)this._unitHitSlots.push(index);
      }else{
        const hash=(Math.imul((Number(target.id)||seen)+1,0x9e3779b1)+
          Math.imul(seen,0x85ebca6b)+Math.floor(this.time*1000))>>>0;
        const chosen=hash%seen;
        if(chosen<budget){
          const index=this._unitHitSlots[chosen];
          // A later structure-collapse event may have replaced this slot.
          if(this.events[index]?.type==='unitHit')
            this.events[index]={type:'unitHit',time:this.time,...payload};
        }
      }
    }
    if (!linked && damage > 0 && combatJobId(target.jobId || target.jobName || target.job?.id || target.job?.name) === 'summoner') {
      const summon = this.summonOf(target)[0];
      if (summon) this.damageObject(summon, lostHp * (summon.mountedBy != null ?
        COMBAT_RULES.mountedSummonDamageLinkRatio : COMBAT_RULES.summonDamageLinkRatio), null, element, true);
    }
    if (attacker && (target.reflectUntil || 0) > this.time && isAlive(attacker) && attacker !== target) {
      attacker.hp = Math.max(0, attacker.hp - Math.round(damage * .3));
      if (attacker.hp === 0) { if (this.onDeath) this.onDeath(attacker); else attacker.alive = false; }
    }
    if (target.hp === 0) {
      if (this.onDeath) this.onDeath(target);
      else target.alive = false;
      this.event('death', { targetId: target.id, team: target.team, x: target.x, z: target.z });
    }
    return damage;
  }
  damageObject(o, amount, attacker = null, element = 'physical', linked = false) {
    if (!o?.alive || o.category === 'structure' && o.opened) return 0;
    const buffedAmount = amount * (1 + (attacker?.attackBonus || 0)) *
      (1 + (attacker?.strategistAttackBonus || 0)) *
      (1 + (attacker?.itemAttackBonus || 0));
    const damage = Math.max(0, Math.round(buffedAmount * (linked?1:.5)));
    if (o.category === 'structure') {
      if (element === 'fire') this.igniteStructure(o.id);
      // hitStructure is the single global 50% reduction point for world geometry.
      return this.hitStructure(o, buffedAmount, element);
    }
    const lostHp=Math.min(o.hp,damage);
    o.hp = Math.max(0, o.hp - damage);
    if(damage>0){o.poseAction='hit';o.poseStartedAt=this.time;}
    this.event('objectHit', { objectId: o.id, x: o.x, z: o.z, damage, effect: element });
    if (!linked && lostHp > 0 && o.category === 'summon') {
      // ownerId identifies the summoner, mountedBy identifies the passenger.
      // An unrelated rider must never inherit the familiar's damage link.
      const summoner=unitById(this._units,o.ownerId);
      if(isAlive(summoner))
        this.damageUnit(summoner,lostHp*(o.mountedBy != null ?
          COMBAT_RULES.mountedSummonDamageLinkRatio : COMBAT_RULES.summonDamageLinkRatio),null,element,true);
    }
    if (!o.hp) {
      this.removeObject(o, 'defeated');
      if (o.category === 'structure') this.openNavigationCell(o);
    }
    return damage;
  }
  removeObject(o, reason = 'expire') {
    if (!o.alive) return;
    o.alive = false; o.removedAt = this.time;
    if(reason==='defeated'&&['summon','mount'].includes(o.category)){
      o.poseAction='defeat';o.poseStartedAt=this.time;
    }
    if (o.mountedBy != null && ['mount','summon'].includes(o.category)) {
      const rider = unitById(this._units, o.mountedBy);
      if (rider?.mountId === o.id) rider.mountId = null;
      o.mountedBy = null;
      // A summon can vanish because its owner died, it was defeated, its
      // contract expired or the owner replaced it. Its RIDER alone falls.
      // Horses are separate creatures; they never mirror summoner damage.
      if(o.category==='summon'&&['owner_defeated','defeated','expire','replaced'].includes(reason)
          &&rider&&isAlive(rider)){
        const flight=!!o.flying;
        const fallDamage=Math.max(1,Math.ceil(rider.maxHp*(flight?.65:.35)));
        this.event('riderFall',{riderId:rider.id,objectId:o.id,objectType:o.type,
          team:rider.team,x:rider.x,z:rider.z,height:flight?Math.max(3,o.height||3):1.4,
          damage:fallDamage});
        this.damageUnit(rider,fallDamage,null,'fall',true);
      }
    }
    this.event('despawn', { objectId: o.id, objectType: o.type, reason, x: o.x, z: o.z });
  }
  openNavigationCell(o) {
    if (!this.walkable || !o.walkableWhenOpened || !this.inside(o.x,o.z)) return;
    this.walkable[o.z * this.width + o.x] = 1;
    this.onNavigationChange?.(o);
  }
  spawnObject(type, owner, x = owner.x, z = owner.z, { mounted = false } = {}) {
    const spec = COMBAT_OBJECT_SPECS[type];
    if (!spec || !isAlive(owner)) return null;
    const groundMount=!spec.flying&&(spec.category==='mount'||type==='wolf');
    if (groundMount&&!this.groundMountAllowed(x,z)) return null;
    const sideObjects = this.objects.filter(o => o.alive && o.team === owner.team && o.category !== 'structure');
    const squadId=String(owner.squadId??'unassigned:'+owner.id);
    // Mounts remain one per squad; familiars are one per living summoner.
    // Never reject a different caster just because a team-mate owns a summon.
    const existing=sideObjects.filter(o=>String(o.squadId)===squadId&&o.category===spec.category);
    if(spec.category==='mount'&&existing.length)return null;
    const previous=spec.category==='summon'?this.summonOf(owner):[];
    if(spec.category==='summon'&&previous.length>COMBAT_RULES.maximumSummonsPerCaster)return null;
    if (sideObjects.length - previous.length >= COMBAT_RULES.maximumObjectsPerTeam) return null;
    // Ten strategists begin mounted on their ceremonial horses. Without a
    // separate cavalry budget, automatic horse skills claim every remaining
    // world-object slot before the summoners get a turn: 1000-vs-1000 then
    // contains zero flying dragons despite having hundreds of summoners.
    if (spec.category === 'mount' && sideObjects.filter(o => o.category === 'mount').length >=
        COMBAT_RULES.maximumMountsPerTeam) return null;
    let at = { x, z };
    if (!mounted) {
      // Large squads may occupy every immediately adjacent ground tile.
      // Search concentric rings for a valid real spawn cell, with no wall
      // or mount-forbidden shortcuts. Flying summons can share ground X/Z
      // but may not overlap another creature in the same air lane.
      let found=null;
      // Preserve the established close cardinal spawn positions first;
      // allied riders must still be able to mount a freshly called wolf.
      const familiarNear=[[1,0],[0,1],[-1,0],[0,-1],[2,0],[0,2],[-2,0],[0,-2]];
      for(const [dx,dz] of familiarNear){
        const px=x+dx,pz=z+dz;
        if(this.free(px,pz,spec.flying)&&
           (!groundMount||this.groundMountAllowed(px,pz))&&
           (!spec.flying||this.airspaceClear(null,px,pz))){
          found={x:px,z:pz};break;
        }
      }
      for(let radius=1;radius<=9&&!found;radius++){
        for(let dz=-radius;dz<=radius&&!found;dz++){
          for(let dx=-radius;dx<=radius;dx++){
            if(Math.max(Math.abs(dx),Math.abs(dz))!==radius)continue;
            const px=x+dx,pz=z+dz;
            if(!this.free(px,pz,spec.flying)||
               (groundMount&&!this.groundMountAllowed(px,pz))||
               (spec.flying&&!this.airspaceClear(null,px,pz)))continue;
            found={x:px,z:pz};break;
          }
        }
      }
      if (!found) return null;
      at = found;
    }
    const o = { id: 'battle-object-' + this.nextObjectId++, type, category: spec.category, spec,
      team: owner.team, ownerId: owner.id, squadId:String(owner.squadId??'unassigned:'+owner.id),
      x: at.x, z: at.z, hp: spec.hp, maxHp: spec.hp,
      alive: true, blocking: !spec.flying && !mounted, flying: !!spec.flying,
      createdAt: this.time, expiresAt: this.time + spec.duration, nextAttackAt: this.time + .5,
      attackStartedAt: null, cryStartedAt:this.time, pendingAttack: null,
      mountedBy: mounted ? owner.id : null, height: spec.flying ? 3 : 0 };
    // Replace the owner's current familiar only after placement succeeds.
    for (const old of previous) {
      if (this._occupancy && old.blocking && this.inside(old.x, old.z))
        this._occupancy[old.z * this.width + old.x] = -1;
      this.removeObject(old, 'replaced');
    }
    this.objects.push(o);
    if (mounted) owner.mountId = o.id;
    if (this._occupancy && o.blocking) this._occupancy[o.z * this.width + o.x] = -2;
    this.event('spawn', { objectId: o.id, objectType: type, ownerId: owner.id, team: owner.team, x: o.x, z: o.z, flying: o.flying });
    if (mountableCreature(o)) this.event('objectCry',{objectId:o.id,objectType:type,x:o.x,z:o.z,kind:'spawn'});
    return o;
  }
  /** Mount an allied independent creature; no rider object or soldier slot is created. */
  mountObject(actor, creature) {
    if (!isAlive(actor) || actor.mountId || (!creature.flying&&!this.groundMountAllowed(actor.x,actor.z)) ||
        !mountableCreature(creature) ||
        creature.mountedBy != null || creature.team !== actor.team ||
        distance(actor,creature)>2) return false;
    if (this._occupancy && creature.blocking && this.inside(creature.x,creature.z)) {
      const cell=creature.z*this.width+creature.x;
      if(this._occupancy[cell]===-2)this._occupancy[cell]=-1;
    }
    creature.mountedBy=actor.id;
    if (creature.category === 'summon') {
      creature.pausedLifetimeRemaining = Number.isFinite(creature.expiresAt) ?
        Math.max(8, creature.expiresAt-this.time) : Math.max(8, creature.pausedLifetimeRemaining ?? 8);
      creature.expiresAt = Infinity;
    }
    creature.x=actor.x;creature.z=actor.z;
    creature.blocking=false;
    actor.mountId=creature.id;
    this.event('mount',{objectId:creature.id,objectType:creature.type,riderId:actor.id,x:actor.x,z:actor.z});
    return true;
  }
  dismountObject(actor) {
    const creature=this.objects.find(o=>o.alive&&o.id===actor?.mountId&&o.mountedBy===actor.id);
    if(!creature)return false;
    const spots=[[1,0],[-1,0],[0,1],[0,-1],[2,0],[-2,0],[0,2],[0,-2]];
    const landing=spots.map(([dx,dz])=>({x:actor.x+dx,z:actor.z+dz}))
      .find(p=>this.free(p.x,p.z,creature.flying)&&
         (creature.flying||this.groundMountAllowed(p.x,p.z)));
    if(!landing)return false;
    creature.x=landing.x;creature.z=landing.z;
    creature.mountedBy=null;creature.blocking=!creature.flying;
    if (creature.category === 'summon' && Number.isFinite(creature.pausedLifetimeRemaining)) {
      creature.expiresAt = this.time + Math.max(8, creature.pausedLifetimeRemaining);
      creature.pausedLifetimeRemaining = null;
    }
    actor.mountId=null;
    if(this._occupancy&&creature.blocking)this._occupancy[landing.z*this.width+landing.x]=-2;
    this.event('dismount',{objectId:creature.id,objectType:creature.type,riderId:actor.id,x:landing.x,z:landing.z});
    return true;
  }
  summonOf(owner) { return this.objects.filter(o => o.alive && o.category === 'summon' && o.ownerId === owner.id); }
  /** Direct a summoned creature to pursue a nominated enemy squad even beyond
   * its usual autonomous 22-tile aggro radius. Independent summons are world
   * objects, so a soldier-only squad mission cannot direct their movement. */
  commandSummonAttack(squadId,targetSquadId,units=this._units??[],team=0){
    if(targetSquadId==null)return false;
    const destination=String(targetSquadId),source=String(squadId);
    if(!units.some(u=>isAlive(u)&&u.team!==team&&String(u.squadId)===destination))return false;
    const summons=this.objects.filter(o=>o.alive&&o.category==='summon'&&
      o.team===team&&String(o.squadId)===source);
    if(!summons.length)return false;
    for(const summon of summons)summon.commandTargetSquadId=destination;
    return true;
  }
  nearby(team, x, z, range, { includeDead = false } = {}) {
    const out = [];
    // Spatial index can be supplied by the mass simulation. Dead combatants
    // are scanned separately for rare resurrection, never every AI frame.
    // A third-floor archer can reach 1000 tiles, longer than the map.
    // Clamp *sector traversal*, never the actual firing distance/power.
    const sector=5,cx=Math.floor(x/sector),cz=Math.floor(z/sector);
    const firstX=Math.max(0,Math.floor((x-range)/sector));
    const lastX=Math.min(Math.floor((this.width-1)/sector),Math.floor((x+range)/sector));
    const firstZ=Math.max(0,Math.floor((z-range)/sector));
    const lastZ=Math.min(Math.floor((this.height-1)/sector),Math.floor((z+range)/sector));
    for(let sx=firstX;sx<=lastX;sx++)for(let sz=firstZ;sz<=lastZ;sz++){
      const group = this._sectors.get(sx + ':' + sz);
      if (!group) continue;
      for (const u of group) {
        if (u.team !== team || (!includeDead && !isAlive(u))) continue;
        if (Math.abs(u.x - x) <= range && Math.abs(u.z - z) <= range && distance(u, {x,z}) <= range) out.push(u);
      }
    }
    return out;
  }
  fireSkill(actor, skill, target, units) {
    if (!isAlive(actor) || actor.mp < skill.mp) return false;
    if (skill.mountedOnly && !actor.mountId) return false;
    const targetPos = target || actor;
    const elevated=elevatedRangedStats(actor,{range:skill.range,damage:skill.power||0,
      radius:skill.radius||0,kind:skill.kind});
    if (skill.range > 0 && distance(actor, targetPos) > elevated.range) return false;
    const cast = () => { actor.mp -= skill.mp; actor._skillNext ??= {}; actor._skillNext[skill.id] = this.time + skill.cooldown;
      actor.action = 'skill'; actor.skillId = skill.id; actor.attackElapsed = 0;
      actor.skillPoseUntil = this.time + (skill.animation === 'cast' ? .85 : .55);
      this.castCount++;
      this.event('skill', { skillId: skill.id, skillName:skill.name, special:(skill.mp??0)>0, jobId: combatJobId(actor.jobId || actor.jobName || actor.job?.id || actor.job?.name),
        sourceId: actor.id, team: actor.team, x: actor.x, z: actor.z,
        targetX: targetPos.x, targetZ: targetPos.z, effect: skill.effect, animation: skill.animation,
        skillKind:skill.kind, radius:elevated.radius||0, range:elevated.range }); };
    if (skill.kind === 'damage' && isAlive(target) && target.team !== actor.team) {
      const victims = skill.radius ? [
        ...this.nearby(1 - actor.team, target.x, target.z, elevated.radius),
        ...this.objects.filter(o => o.alive && o.team !== actor.team &&
          (o.category === 'summon' || o.category === 'mount') && distance(o, target) <= elevated.radius),
      ] : [target];
      if (!victims.length) return false;
      cast();
      for (const u of victims) {
        this.damageUnit(u, elevated.damage, actor, skill.element || 'physical',false,false,skill.attackLevel??null,skill.effect??null);
        if (skill.burnSeconds && isAlive(u)) u.burningUntil = this.time + skill.burnSeconds;
      }
      if (skill.structurePower) this.damageStructures(target.x, target.z, elevated.radius || 1,
        skill.structurePower*elevated.multiplier, skill.element);
      return true;
    }
    if (skill.kind === 'buff') {
      if (skill.buff === 'guard') actor.guardUntil = this.time + skill.seconds;
      else if (skill.buff === 'fireWard') actor.fireWardUntil = this.time + skill.seconds;
      else if (skill.buff === 'stealth') actor.stealthUntil = this.time + skill.seconds;
      else if (skill.buff === 'reflect') { actor.reflectUntil = this.time + skill.seconds; actor.absorbUntil = this.time + skill.seconds; }
      cast(); return true;
    }
    if (skill.kind === 'restore' && (actor.hp < actor.maxHp || actor.mp < actor.maxMp - skill.mpRestore)) {
      cast(); actor.hp = Math.min(actor.maxHp, actor.hp + skill.hp); actor.mp = Math.min(actor.maxMp, actor.mp + skill.mpRestore); return true;
    }
    if (skill.kind === 'heal' && isAlive(target) && target.team === actor.team && target.hp < target.maxHp) {
      const friends = skill.radius ?
        this.nearby(actor.team, target.x, target.z, skill.radius).filter(u=>u.hp<u.maxHp) : [target];
      if (!friends.length) return false;
      cast();
      for (const u of friends)u.hp=Math.min(u.maxHp,u.hp+skill.power);
      this.event('groupHeal',{sourceId:actor.id,team:actor.team,x:target.x,z:target.z,
        radius:skill.radius||0,count:friends.length,heal:skill.power,effect:'heal'});
      return true;
    }
    if (skill.kind === 'revive' && target && target.team === actor.team && !isAlive(target) && distance(actor, target) <= skill.range) {
      const previousHp = target.hp, previousAlive = target.alive;
      target.hp = Math.max(1, Math.ceil(target.maxHp * skill.hpPercent)); target.alive = true;
      if (this.onRevive && !this.onRevive(target)) {
        target.hp = previousHp; target.alive = previousAlive; return false;
      }
      cast();
      this.event('revive', { targetId: target.id, x: target.x, z: target.z, team: target.team }); return true;
    }
    if (skill.kind === 'summon' || skill.kind === 'mount') {
      if (skill.kind === 'mount' && actor.mountId) return false;
      const o = this.spawnObject(skill.objectType, actor, actor.x, actor.z, { mounted: skill.kind === 'mount' });
      if (!o) return false;
      cast(); return true;
    }
    if (skill.kind === 'sacrifice') {
      const sacrifices = this.summonOf(actor).slice(0, skill.sacrificeCount);
      if (sacrifices.length < skill.sacrificeCount) return false;
      // spawnObject atomically replaces the existing familiar on success.
      const summoned = this.spawnObject(skill.objectType, actor, actor.x, actor.z);
      if (!summoned) return false;
      cast(); return true;
    }
    if (skill.kind === 'place') {
      const o = this.spawnObject(skill.objectType, actor, targetPos.x, targetPos.z);
      if (!o) return false;
      cast(); return true;
    }
    if (skill.kind === 'unlock') {
      const door = this.objects.find(o=>o.alive&&o.type==='door'&&o.locked&&
        o.team>=0&&o.team!==actor.team&&o.lockLevel<=skill.lockLevel&&
        distance(o,actor)<=skill.range);
      if(!door||!this.unlockEnemyDoor(door.id,actor,{lockLevel:skill.lockLevel}))return false;
      cast();return true;
    }
    if(skill.kind==='fortify'){
      if(actor.environmentMode!=='environment_prepare')return false;
      const door=this.objects.find(o=>o.alive&&o.type==='door'&&o.team===actor.team&&
        o.lockLevel<5&&distance(o,actor)<=skill.range);
      if(!door||!this.reinforceFriendlyDoor(door.id,actor))return false;
      cast();return true;
    }
    if (skill.kind === 'mobility' && target && distance(actor, target) <= skill.range) {
      const dx = Math.sign(target.x - actor.x), dz = Math.sign(target.z - actor.z);
      for (let n = skill.tiles; n >= 1; n--) {
        const x = actor.x + dx * n, z = actor.z + dz * n;
        if (!this.free(x, z)) continue;
        if (this.onRelocate && !this.onRelocate(actor, x, z)) continue;
        actor.x = x; actor.z = z; cast(); return true;
      }
    }
    return false;
  }

  /** Shared AI entry point; a successful cast replaces an ordinary attack. */
  tryAutoAction(actor, enemy, units) {
    if (!isAlive(actor)) { if(actor)actor._pendingCast=null;return false; }
    // Resolve an existing chant before considering cooldown, equipment or another spell.
    // Nobody can move, hit or queue a second cast during this interval.
    if(actor._pendingCast){
      const pending=actor._pendingCast;
      if(this.time<pending.until){
        actor.action='skill';actor.skillId='chant:'+pending.skill.id;
        actor.skillPoseUntil=pending.until;return true;
      }
      actor._pendingCast=null;
      const chosen=unitById(units,pending.targetId);
      const living=chosen&&isAlive(chosen);
      const target=pending.skill.kind==='heal'
        ?(living&&chosen.hp<chosen.maxHp?chosen:
          this.nearby(actor.team,actor.x,actor.z,pending.skill.range)
            .filter(u=>u.hp<u.maxHp).sort((a,b)=>a.hp/a.maxHp-b.hp/b.maxHp)[0])
        :pending.skill.kind==='damage'?
          (living&&chosen.team!==actor.team?chosen:enemy):chosen||actor;
      // Effects and MP spend only when the 4–6s chant actually completes.
      const resolved=this.fireSkill(actor,pending.skill,target,units);
      if(!resolved)actor.action='idle';
      return resolved;
    }
    if ((actor.cooldown || 0) > 0) return false;
    const jobId = combatJobId(actor.jobId || actor.jobName || actor.job?.id || actor.job?.name);
    if (!jobId) return false;
    if (!actor.mountId && ['sword','shield','lancer','archer','fighter','summoner'].includes(jobId)) {
      const creature=this.objects.find(o=>mountableCreature(o)&&o.category==='summon'&&
        o.team===actor.team&&o.mountedBy==null&&distance(o,actor)<=1.5);
      if(creature&&this.mountObject(actor,creature))return true;
    }
    const skills = availableCombatSkills(jobId, actor.rarity).slice().reverse();
    const existingSummon=jobId==='summoner'?this.summonOf(actor)[0]:null;
    const ready = s => actor.mp >= s.mp && (!actor._skillNext || (actor._skillNext[s.id] || 0) <= this.time);
    const nearbyWounded = jobId === 'priest' ? this.nearby(actor.team, actor.x, actor.z, 14)
      .filter(u => u.hp < u.maxHp) : [];
    const assignedWounded = actor.healTargetSquadId == null ? [] : nearbyWounded.filter(u => String(u.squadId) === String(actor.healTargetSquadId));
    const wounded = (assignedWounded.length ? assignedWounded : nearbyWounded)
      .sort((a,b) => a.hp/a.maxHp - b.hp/b.maxHp)[0] || null;
    // Restore HP before offensive magic when an ally is genuinely injured,
    // regardless of whether the priest's squad is assaulting or defending.
    // Preserve rarity and MP gating; never fabricate a healing effect.
    if (jobId === 'priest' && wounded && wounded.hp / Math.max(1,wounded.maxHp) < .85)
      skills.sort((a,b)=>Number(b.kind==='heal')-Number(a.kind==='heal'));
    const fallen = jobId === 'priest' && actor.rarity === 'UR' && Math.floor(this.time * 10) % 30 === 0
      ? units.find(u => u.team === actor.team && !isAlive(u) && distance(actor, u) <= 6 && u.hp === 0) : null;
    for (const s of skills) {
      if (!ready(s)) continue;
      // A summoned wyvern used to be replaced by the cheaper wolf on the
      // following tick while the high-tier spell was cooling down. Keep the
      // strongest living creature until it falls or its contract expires.
      if(s.kind==='summon'&&existingSummon)continue;
      if(s.kind==='sacrifice'&&(!existingSummon||existingSummon.type!=='dragon'||
        this.time-existingSummon.createdAt<8))continue;
      let target = enemy;
      if (s.kind === 'heal') target = wounded;
      if (s.kind === 'revive') target = fallen;
      if (s.kind === 'restore') target = actor;
      if (['mount','summon','sacrifice','buff','unlock','fortify'].includes(s.kind)) target = actor;
      if (s.kind === 'place' && !enemy) continue;
      if (s.kind === 'damage' && (!enemy || distance(actor, enemy) >
          elevatedRangedStats(actor,{range:s.range,kind:s.kind}).range)) continue;
      if (s.kind === 'mobility' && (!enemy || distance(actor, enemy) <= 2)) continue;
      const chantSeconds=LONG_CAST_SECONDS[jobId]||0;
      if(s.animation==='cast'&&chantSeconds>0){
        if(s.kind==='heal'&&(!target||target.hp>=target.maxHp||
          distance(actor,target)>s.range))continue;
        if(s.kind==='revive'&&(!target||isAlive(target)))continue;
        if(s.kind==='damage'&&!target)continue;
        actor._pendingCast={skill:s,targetId:target?.id??actor.id,until:this.time+chantSeconds};
        actor.cooldown=Math.max(actor.cooldown||0,chantSeconds);
        actor.skillId='chant:'+s.id;actor.action='skill';actor.skillPoseUntil=actor._pendingCast.until;
        actor.attackElapsed=0;
        this.event('skill',{skillId:'chant:'+s.id,
          jobId,sourceId:actor.id,team:actor.team,x:actor.x,z:actor.z,
          targetX:target?.x??actor.x,targetZ:target?.z??actor.z,
          effect:s.effect,animation:'cast',skillKind:'chant',
          radius:s.radius||0,castSeconds:chantSeconds});
        return true;
      }
      if (this.fireSkill(actor, s, target, units)) return true;
    }
    return false;
  }

  damageStructures(x, z, radius, power, element) {
    if (!(power>0)) return;
    for (const o of this.objects) {
      if (!o.alive || o.category !== 'structure' || structureDistance(o,x,z) > radius) continue;
      // The leading edge of a long bridge or castle wall must take a hit even
      // when its reference point is dozens of cells away from the explosion.
      if (element === 'fire') this.igniteStructure(o.id);
      this.hitStructure(o,power,element,{x,z});
    }
  }
  /** Shared HP pipeline for fire, spells, C4 and direct hits. */
  hitStructure(o,power,element,{x=o.x,z=o.z}={}) {
    if (!o?.alive || o.category !== 'structure' || !(power > 0)) return 0;
    const damage=Math.min(o.hp,Math.max(1,Math.round(power*.5)));
    o.hp-=damage;this.objectDamage+=damage;
    this.event('structureHit',{objectId:o.id,x,z,effect:element,damage,hp:o.hp,maxHp:o.maxHp});
    if(o.hp===0){o.blocking=false;this.removeObject(o,'destroyed');this.openNavigationCell(o);}
    return damage;
  }
  /**
   * Only a thief can pick enemy locks at street level. A ninja must already
   * be on THIS building's roof (not merely near an arbitrary high tile).
   * Reinforcement raises the difficulty without granting a master key.
   */
  unlockEnemyDoor(id,actor,{viaRoof=false,lockLevel=null}={}){
    const door=this.objects.find(o=>o.id===id&&o.alive&&o.category==='structure'&&o.type==='door');
    if(!door?.locked||!actor?.alive||door.team===actor.team||door.team<0)return false;
    const job=combatJobId(actor.jobId||actor.jobName||actor.job?.name||actor.job?.id);
    const distanceToDoor=distance(actor,door);
    if(job==='thief'&&distanceToDoor<=3.5){
      const skillLevel=lockLevel??(actor.rarity==='UR'?5:actor.rarity==='R'?3:1);
      if(door.lockLevel>skillLevel)return false;
    }else if(job==='ninja'&&viaRoof&&actor.floorTravel?.phase==='roof'&&
       actor.floorTravel?.building?.model?.uuid===door.buildingId &&
       actor.indoorFloor>=door.roofLevel){
      if(door.lockLevel>3&&actor.rarity!=='UR')return false;
    }else return false;
    door.locked=false;door.opened=true;door.blocking=false;
    // Do not blindly open an external wall; navigation callback checks the door.
    this.openNavigationCell(door);
    this.event('unlock',{objectId:id,x:door.x,z:door.z,fromRoof:viaRoof,lockLevel:door.lockLevel});
    return true;
  }

  reinforceFriendlyDoor(id,actor){
    const door=this.objects.find(o=>o.id===id&&o.alive&&o.category==='structure'&&o.type==='door');
    const job=combatJobId(actor?.jobId||actor?.jobName||actor?.job?.name||actor?.job?.id);
    if(!door||!actor?.alive||job!=='thief'||door.team!==actor.team||door.lockLevel>=5||
       distance(actor,door)>3.5)return false;
    door.lockLevel++;
    door.locked=true;door.opened=false;
    this.event('lockReinforced',{objectId:id,level:door.lockLevel,x:door.x,z:door.z});
    return true;
  }

  /** Environment-maintenance skills share the structure HP system. Never
   * resurrect destroyed geometry: that requires an explicit navigation rebuild.
   */
  repairStructure(id,power=20){
    const o=this.objects.find(object=>object.id===id&&object.category==='structure'&&object.alive);
    if(!o||o.hp>=o.maxHp||!(power>0))return 0;
    const healed=Math.min(o.maxHp-o.hp,Math.max(1,Math.round(power)));
    o.hp+=healed;
    this.event('structureRepaired',{objectId:id,x:o.x,z:o.z,amount:healed,hp:o.hp,maxHp:o.maxHp});
    return healed;
  }

  /** Stop a fire with a water or suppression skill; does not re-create walls. */
  extinguishStructure(id){
    const o=this.objects.find(object=>object.id===id&&object.category==='structure'&&object.alive);
    if(!o||o.burningUntil<=0)return false;
    o.burningUntil=0;o.burnStartedAt=0;o.burnAccumulator=0;
    this.event('structureFireEnded',{objectId:id,extinguished:true});
    return true;
  }

  /** Ignition keeps damaging HP for a material-dependent duration. */
  igniteStructure(id,{initialDamage=0,burnSeconds=null,fireDamagePerSecond=null}={}) {
    const o=this.objects.find(object=>object.id===id&&object.category==='structure'&&object.alive);
    if(!o)return false;
    if(Number.isFinite(fireDamagePerSecond))o.fireDamagePerSecond=Math.max(0,fireDamagePerSecond);
    const seconds=Number.isFinite(burnSeconds)?Math.max(0,burnSeconds):o.burnSeconds;
    const wasBurning=o.burningUntil>this.time;
    o.burningUntil=Math.max(o.burningUntil,this.time+seconds);
    if(!wasBurning){o.burnStartedAt=this.time;o.burnAccumulator=0;
      this.event('structureFireStarted',{objectId:o.id,hp:o.hp,maxHp:o.maxHp,burnUntil:o.burningUntil});}
    if(initialDamage>0)this.hitStructure(o,initialDamage,'fire');
    return true;
  }
  explode(o, units) {
    if (!o.alive) return;
    const victims = units.filter(u => isAlive(u) && distance(u, o) <= o.spec.radius &&
      (COMBAT_RULES.blastFriendlyFire || u.team !== o.team));
    for (const u of victims) this.damageUnit(u, o.spec.attack, null, 'fire');
    const creatureVictims=this.objects.filter(target=>target!==o&&target.alive&&
      (target.category==='summon'||target.category==='mount')&&
      distance(target,o)<=o.spec.radius&&
      (COMBAT_RULES.blastFriendlyFire||target.team!==o.team));
    for(const creature of creatureVictims)this.damageObject(creature,o.spec.attack,null,'fire');
    // C4 is a blast, not an incendiary spell. Damage accumulates across
    // explosions; one charge cannot secretly burn an intact bridge to zero.
    this.damageStructures(o.x, o.z, o.spec.radius, o.spec.attack, 'blast');
    this.event('explode', { objectId: o.id, objectType: o.type, x: o.x, z: o.z, radius: o.spec.radius, effect: 'fire' });
    this.removeObject(o, 'exploded');
  }

  /**
   * An ally who needs restoration wins over a fresh damage attack.
   * The angel revives first when allowed, then heals; the forest spirit
   * heals first and uses its bow when everybody in range is healthy.
   * Return true ONLY when a real unit HP/alive change was performed.
   */
  performSummonSupport(o,units){
    const p=SUMMON_SUPPORT_PROFILES[o.type];
    if(!p)return false;
    if(p.revival&&this.time >= (o.nextReviveAt??(o.createdAt+p.firstReviveDelay))){
      const fallen=selectSummonReviveTarget(units,o);
      if(fallen){
        const prevHp=fallen.hp,prevAlive=fallen.alive;
        fallen.hp=Math.max(1,Math.ceil(fallen.maxHp*p.reviveFraction));
        fallen.alive=true;
        if(this.onRevive&&!this.onRevive(fallen)){
          fallen.hp=prevHp;fallen.alive=prevAlive;
          o.nextReviveAt=this.time+1.5;
        }else{
          o.nextReviveAt=this.time+p.reviveCooldown;
          o.poseAction='special';o.poseStartedAt=this.time;
          this.event('revive',{targetId:fallen.id,sourceId:o.ownerId,
            objectId:o.id,objectType:o.type,skillId:p.reviveSkillId,
            skillName:p.reviveSkillName,x:fallen.x,z:fallen.z,
            team:fallen.team,effect:'heal'});
          return true;
        }
      }
    }
    if(this.time<(o.nextHealAt??0))return false;
    const center=selectSummonHealTarget(
      this.nearby(o.team,o.x,o.z,p.range),o);
    if(!center)return false;
    const allies=this.nearby(o.team,center.x,center.z,p.area)
      .filter(u=>isAlive(u)&&u.hp<u.maxHp&&distance(u,center)<=p.area)
      .sort((a,b)=>a.hp/a.maxHp-b.hp/b.maxHp||String(a.id).localeCompare(String(b.id)))
      .slice(0,p.maxTargets);
    let total=0;
    for(const u of allies){
      const before=u.hp;
      u.hp=Math.min(u.maxHp,u.hp+p.heal);
      total+=u.hp-before;
    }
    if(total<=0)return false;
    o.nextHealAt=this.time+p.cooldown;
    o.poseAction='special';o.poseStartedAt=this.time;
    this.event('skill',{skillId:p.skillId,skillName:p.skillName,
      jobId:'summoner',sourceId:o.ownerId,objectId:o.id,objectType:o.type,
      team:o.team,x:o.x,z:o.z,targetX:center.x,targetZ:center.z,
      radius:p.area,effect:'heal',skillKind:'heal',count:allies.length,
      heal:total});
    return true;
  }

  tickSummons(dt, units) {
    for (const o of this.objects) {
      if (!o.alive || !['summon','mount'].includes(o.category)) continue;
      if(o.category==='mount'){
        if(o.mountedBy==null||o.type!=='horse'||!o.spec.attack)continue;
        if(this.time<(o.nextAttackAt||0))continue;
        const victims=this.nearby(1-o.team,o.x,o.z,Math.max(1,o.spec.radius||2)).slice(0,8);
        if(!victims.length)continue;
        o.nextAttackAt=this.time+(o.spec.interval||2);
        for(const target of victims)this.damageUnit(target,o.spec.attack,null,'physical');
        this.event('objectAttack',{objectId:o.id,objectType:o.type,attackType:'horse_sweep',
          x:o.x,z:o.z,targetX:victims[0].x,targetZ:victims[0].z,
          radius:o.spec.radius,effect:'heavy'});
        continue;
      }
      if (!isAlive(unitById(units, o.ownerId))) { this.removeObject(o, 'owner_defeated'); continue; }
      if(o.flying){
        // Rooftops and castle towers are legal air destinations. Ascend
        // smoothly above roof height without testing any ground-wall cells.
        const targetHeight=this.flightRoofHeight(o.x,o.z);
        o.height+=(targetHeight-o.height)*Math.min(1,dt*3);
      }
      // A healer who can actually treat a living ally takes priority over
      // an already queued attack; animations track a real skill event.
      if(this.performSummonSupport(o,units)){
        o.pendingAttack=null;
        o.nextAttackAt=Math.max(o.nextAttackAt||0,this.time+.8);
        continue;
      }
      // Windup, contact and recovery are game-state events, not fake
      // particles emitted before the actual hit.
      if(o.pendingAttack&&this.time>=o.pendingAttack.impactAt){
        const pending=o.pendingAttack,target=unitById(units,pending.targetId);
        o.pendingAttack=null;
        if(pending.kind==='royal_starflare'){
          const flare=DRAGON_LORD_STARFLARE;
          const victims=this.nearby(1-o.team,pending.targetX,pending.targetZ,
            flare.radius).filter(u=>isAlive(u)&&u.team!==o.team)
            .slice(0,flare.maxTargets);
          for(const victim of victims)this.damageUnit(victim,flare.damage,null,flare.element);
          this.damageStructures(pending.targetX,pending.targetZ,
            flare.radius,flare.structureDamage,flare.element);
          o.lastAttackHitAt=this.time;
          this.event('objectAttack',{objectId:o.id,objectType:o.type,
            sourceSkill:flare.id,skillName:flare.name,
            attackType:flare.attackType,x:o.x,z:o.z,
            targetX:pending.targetX,targetZ:pending.targetZ,
            radius:flare.radius,effect:flare.element,hitCount:victims.length});
        }else if(isAlive(target)&&target.team!==o.team&&distance(target,o)<=o.spec.range+1){
          const attackRate=o.flying?FLYING_CREATURE_ATTACK_RATE:1;
          // Native monster descendants keep their own fire, water, frost,
          // lightning or nature attribute rather than becoming generic physical
          // slashes. Leviathan -> water, Hydra -> nature, Basilisk -> earth.
          const element=o.spec.element??(
            o.type.includes('dragon')?'fire':o.type==='forest_archer'?'nature':
            o.type==='seraph_guardian'?'arcane':'physical'
          );
          // An independent summon is a real area attacker, not a fake wide
          // visual effect that still only reduces one target's HP.
          const radius=Math.max(1,o.spec.radius||1);
          const victims=this.nearby(1-o.team,target.x,target.z,radius).slice(0,24);
          for(const victim of victims)this.damageUnit(victim,o.spec.attack/attackRate,null,element);
          this.damageStructures(target.x,target.z,Math.max(.8,o.spec.radius||1),
            o.spec.attack/attackRate*(o.type.includes('dragon')?2:.7),element);
          o.lastAttackHitAt=this.time;
          this.event('objectAttack',{objectId:o.id,objectType:o.type,
            attackType:CREATURE_PERFORMANCE[o.type]?.attack??
              (o.spec.sourceMonsterId?'native_'+o.spec.element:null),
            sourceSkill:o.spec.sourceSkill??null,sourceMonsterId:o.spec.sourceMonsterId??null,
            x:o.x,z:o.z,targetX:target.x,targetZ:target.z,radius:o.spec.radius,
            effect:o.spec.element??(
              o.type.includes('dragon')?'fire':o.type==='seraph_guardian'?'arcane':
              o.type==='forest_archer'?'nature':o.type==='wyvern'?'arcane':'slash')
          });
        }
      }
      let target=null,best=Infinity;
      // Explicit summon → attack never stalls because an enemy is outside
      // the automatic aggro radius. Follow the actual live enemy squad.
      if(o.commandTargetSquadId!=null){
        for(const u of units){
          if(!isAlive(u)||u.team===o.team||
            String(u.squadId)!==String(o.commandTargetSquadId)||
            (u.stealthUntil||0)>this.time)continue;
          const d=(u.x-o.x)**2+(u.z-o.z)**2;
          if(d<best){target=u;best=d;}
        }
        // Once that squad is defeated, resume ordinary nearby enemy search.
        if(!target)o.commandTargetSquadId=null;
      }
      if(!target){
        best=(COMBAT_RULES.summonLeashTiles+o.spec.range)**2;
        for(const u of this.nearby(1-o.team,o.x,o.z,
          COMBAT_RULES.summonLeashTiles+o.spec.range)){
          if(!isAlive(u)||(u.stealthUntil||0)>this.time)continue;
          const d=(u.x-o.x)**2+(u.z-o.z)**2;
          if(d<best){target=u;best=d;}
        }
      }
      if(!target)continue;
      if (best <= o.spec.range ** 2) {
        if (!o.pendingAttack&&this.time >= o.nextAttackAt) {
          const style=CREATURE_PERFORMANCE[o.type];
          const flare=o.type==='dragon_lord'&&
            this.time>=(o.nextStarflareAt??(o.createdAt+DRAGON_LORD_STARFLARE.initialDelay))
            ?DRAGON_LORD_STARFLARE:null;
          o.attackStartedAt=this.time;
          o.attackTarget={x:target.x,z:target.z};
          const attackRate=o.flying?FLYING_CREATURE_ATTACK_RATE:1;
          o.pendingAttack=flare?{kind:'royal_starflare',targetId:target.id,
            targetX:target.x,targetZ:target.z,impactAt:this.time+flare.windup}:
            {targetId:target.id,impactAt:this.time+(style?.windup??.1)/attackRate};
          o.nextAttackAt=flare?
            this.time+flare.windup+1:
            this.time+o.spec.interval/attackRate;
          if(flare){
            o.nextStarflareAt=this.time+flare.cooldown;
            o.poseAction='special';o.poseStartedAt=this.time;
          }
          this.event('objectWindup',{objectId:o.id,objectType:o.type,
            attackType:flare?.attackType??style?.attack,
            sourceSkill:flare?.id??null,skillName:flare?.name??null,
            x:o.x,z:o.z,targetX:target.x,targetZ:target.z});
        }
      } else if(o.mountedBy==null&&!o.pendingAttack) {
        o.moveAccum = Math.min(3,(o.moveAccum || 0) + dt * o.spec.speed);
        // A large dragon/horse can cover multiple tiles per AI tick, but must
        // check every intervening cell. No teleporting through castle walls.
        for(let step=0;step<3&&o.moveAccum>=1;step++){
          if((target.x-o.x)**2+(target.z-o.z)**2<=o.spec.range**2)break;
          const dx=Math.sign(target.x-o.x),dz=Math.sign(target.z-o.z);
          const candidates=Math.abs(target.x-o.x)>Math.abs(target.z-o.z)?[[dx,0],[0,dz]]:[[0,dz],[dx,0]];
          let moved=false;
          for (const [ax,az] of candidates) {
            if ((!ax && !az) || (!o.flying&&!this.groundMountAllowed(o.x+ax,o.z+az)) ||
               !this.free(o.x + ax, o.z + az, o.flying)||
              (o.flying&&!this.airspaceClear(o,o.x+ax,o.z+az))) continue;
            if (!o.flying && this._occupancy) this._occupancy[o.z * this.width + o.x] = -1;
            o.x += ax; o.z += az; o.moveAccum -= 1;
            if (!o.flying && this._occupancy) this._occupancy[o.z * this.width + o.x] = -2;
            moved=true;break;
          }
          if(!moved){o.moveAccum=Math.min(.5,o.moveAccum);break;}
        }
      }
    }
  }
  getStats() { return { casts: this.castCount, activeObjects: this.objects.filter(o => o.alive).length,
    summons: this.objects.filter(o => o.alive && o.category === 'summon').length,
    mounts: this.objects.filter(o => o.alive && o.category === 'mount').length,
    objectDamage: this.objectDamage }; }
}
