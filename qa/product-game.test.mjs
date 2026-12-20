import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {fieldControlState} from '../src/product-game/field-controls.mjs';
import {createFieldCombat,weaponSegmentContact,sweptWeaponContact} from '../src/product-game/world-field-combat.mjs';
import {compileBuilding} from '../src/product-game/building-compiler.mjs';
import {bakeBuildings,buildingCollision,buildingGround,buildingBlocked,auditBuildingAccess} from '../src/product-game/map-studio-buildings.mjs';
const master=JSON.parse(fs.readFileSync('data/map-studio/objects.json'));
test('explore buttons are visible but disabled by default; combat has exactly seven buttons including lock-on',()=>{const a=fieldControlState({alive:true});assert.deepEqual(Object.keys(a.buttons).filter(k=>!a.buttons[k].hidden),['destroy','stealth','field-action','items']);assert.equal(a.buttons.stealth.disabled,true);assert.equal(a.buttons.destroy.disabled,true);assert.equal(fieldControlState({alive:true,stealth:true,destroy:true}).buttons.stealth.disabled,false);const b=fieldControlState({active:true,alive:true,special:true});assert.deepEqual(Object.keys(b.buttons).filter(k=>!b.buttons[k].hidden),['lock','weak','medium','strong','guard','special','items']);assert.equal(b.buttons.special.disabled,false);});
const enemy=(id,x,z=0)=>({id,position:[x,0,z],alertState:'detected',jobId:'shield'});
function fight(strength){const f=createFieldCombat({width:30,height:30});f.bind([enemy('a',1)]);f.tick(.1,0,0,0);for(let i=0;i<11;i++)f.tick(.1,0,0,0);const hp=f.target.hp;assert.equal(f.attack({strength}),true);assert.equal(f.target.hp,hp);const clip=f.actionSpec?.animation;assert.ok(clip,'attack must select an animation');f.tick(.8,0,0,0);return {damage:hp-f.target.hp,clip};}
test('weak medium strong have genuinely different damage and motion',()=>{const a=fight('weak'),b=fight('medium'),c=fight('strong');assert.ok(a.damage<b.damage&&b.damage<c.damage,JSON.stringify([a,b,c]));assert.equal(new Set([a.clip,b.clip,c.clip]).size,3);});
test('lock holds target and automatically retargets on its defeat; special consumes MP',()=>{const f=createFieldCombat({width:30,height:30});f.bind([enemy('a',1),enemy('b',1.5)]);f.tick(.1,0,0,0);assert.equal(f.target.key,'a');assert.equal(f.lockedTarget.key,'a');assert.equal(f.toggleLock(),false);assert.equal(f.lockedTarget,null);assert.equal(f.toggleLock(),true);for(let i=0;i<11;i++)f.tick(.1,0,0,0);const m=f.player.mp;assert.equal(f.useSkill(f.specials[0].id),true);assert.ok(f.player.mp<m);f.target.alive=false;f.target.hp=0;f.tick(.1,0,0,0);assert.equal(f.target.key,'b');assert.equal(f.lockedTarget.key,'b');});
test('instant kill eligibility ends when enemy takes stance',()=>{const f=createFieldCombat({width:30,height:30});f.bind([{...enemy('a',0,1),alertState:'unaware',yaw:0}]);f.tick(.1,0,0,0);assert.equal(f.active,false);assert.equal(f.stealthTarget().key,'a');assert.equal(f.stealthKill(),true);assert.equal(f.stealthTarget(),null);});
test('all royal stair handrails have posts, beams and separate non-walkable collision',()=>{const c=compileBuilding(master,'arch-assembly-royal-stair');const rails=c.leaves.filter(x=>x.path.includes('handrail-'));assert.equal(rails.length,26);assert.ok(rails.every(x=>x.collider&&!x.collider.walkable));assert.equal(c.leaves.filter(x=>x.collider?.walkable).length,20);const b=bakeBuildings({buildings:[{id:'s',objectId:'arch-assembly-royal-stair',position:[0,0,0],scale:1,yaw:0}]},master),p=buildingCollision(b);let y=0;for(let i=0;i<20;i++){const z=i*.28;y=buildingGround(p,0,z,0,y);assert.ok(Math.abs(y-(i+1)*.25)<1e-4);assert.equal(buildingBlocked(p,0,z,y,.28,1.75),false,'center stair '+i);}});
test('production UI is new, no legacy button or code imports',()=>{const html=fs.readFileSync('map-studio.html','utf8');assert.doesNotMatch(html,/id="(?:fieldLow|fieldHigh|fieldAttack|fieldStrong|fieldWeapon|fieldLockNext|fieldIgnite|cameraMode|crouch)"/);assert.doesNotMatch(html,/['"]\.\/src\/(?!product-game\/)/);for(const [,p] of html.matchAll(/['"]\.\/(src\/product-game\/[^'"]+\.(?:mjs|js))['"]/g))assert.ok(fs.existsSync(p),p);for(const f of fs.readdirSync('src/product-game').filter(n=>/\.(mjs|js)$/.test(n))){const s=fs.readFileSync('src/product-game/'+f,'utf8');assert.doesNotMatch(s,/world-preview\/|world-action-export\.html|assets\/game\/characters\/test\//,f);}});

import {movementGait,movementVector,MAX_RUN_SPEED} from '../src/product-game/field-movement.mjs';
import {COMBO_TECHNIQUES} from '../src/product-game/field-combos.mjs';
import {createFieldDialogue} from '../src/product-game/field-dialogue.mjs';
import {createHash} from 'node:crypto';

test('analogue small stick walks, full stick runs, diagonal does not exceed max, crouch cannot run',()=>{
 const dt=.05,tileSize=5;for(const [dx,dz] of [[0,1],[1,1],[1,0]]){const m=movementVector(dx,dz,.7,{dt,tileSize});assert.ok(Math.abs(Math.hypot(m.a,m.b)*tileSize/dt-MAX_RUN_SPEED)<1e-9);assert.equal(movementGait(m.speed),'run');}
 assert.equal(movementGait(movementVector(0,.55,0,{dt,tileSize}).speed),'walk');
 assert.equal(movementGait(movementVector(0,1,0,{dt,tileSize,crouching:true}).speed,{crouching:true}),'crouch_walk');
 assert.equal(movementGait(movementVector(0,0,0,{dt,tileSize}).speed),'idle');
});
function comboFight(){const states=new Map([['a',{hp:1000,alive:true}],['b',{hp:1000,alive:true}]]);const f=createFieldCombat({width:30,height:30,enemyStates:states,actionDuration:()=>.40});f.bind([enemy('a',1),enemy('b',5)]);f.tick(.1,0,0,0);for(let i=0;i<7;i++)f.tick(.1,0,0,0);return f;}
test('all seven copied combos are recognized from weak/medium/strong with buffered inputs',()=>{
 for(const technique of COMBO_TECHNIQUES){
  const f=comboFight();assert.ok(f.attack({strength:technique.strengths[0]}));
  for(const strength of technique.strengths.slice(1))f.attack({strength});
  assert.equal(f.combo.queued,technique.strengths.length-1,technique.id);
  let last=null;for(let i=0;i<120;i++){f.tick(.1,0,0,0,{hp:100});if(f.actionSpec?.technique){last=f.actionSpec;break}}
  assert.equal(last?.id,technique.id,technique.id);assert.equal(last?.animation,technique.clip);assert.equal(last?.comboLength,technique.strengths.length);
 }
});
test('guard cancels combo and queued inputs; temporary range loss retains reservation',()=>{
 const f=comboFight();f.attack({strength:'weak'});f.attack({strength:'medium'});f.attack({strength:'strong'});assert.equal(f.combo.queued,2);
 assert.ok(f.guard());assert.equal(f.combo.queued,0);assert.equal(f.combo.count,0);
 const g=comboFight();g.attack({strength:'weak'});g.attack({strength:'medium'});g.tick(.1,5,0,0,{hp:100});assert.equal(g.combo.queued,1,'temporary range loss retains queued input');g.guard();assert.equal(g.combo.queued,0,'guard still cancels queued input');
});
test('every copied recorded voice is byte-identical and director displays subtitles and plays, pauses, and stops',async()=>{
 const bank=JSON.parse(fs.readFileSync('data/map-studio/field-voices.json'));assert.equal(bank.lines.length,47);assert.equal(bank.lines.filter(l=>l.subtitleOnly===true).length,29);assert.equal(bank.lines.filter(l=>!l.subtitleOnly).length,18);assert.equal(new Set(bank.lines.filter(l=>!l.subtitleOnly).map(l=>l.sourceGitBlob)).size,18);
 for(const line of bank.lines){if(line.subtitleOnly){assert.ok(line.text&&line.reading);assert.equal(line.file,undefined);continue;}const bytes=fs.readFileSync('data/map-studio/'+line.file);assert.equal(bytes.length,line.bytes);assert.equal(bytes.toString('ascii',0,4),'RIFF');assert.equal(createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex'),line.sourceGitBlob);assert.ok(line.reading);}
 let time=0,last='',calls=[],paused=0;const d=createFieldDialogue({bank,show:t=>last=t,hide:()=>last='',now:()=>time,baseUrl:new URL('http://test.invalid/data/map-studio/'),audioFactory:url=>({play:()=>{calls.push(url);return Promise.resolve()},pause:()=>paused++})});
 assert.ok(d.emit('attack'));assert.equal(last,bank.lines[1].text);assert.match(calls[0],/product-voices\/[a-f0-9]+\.wav$/);
 d.setPaused(true);assert.equal(d.emit('attack'),false);assert.ok(paused>0);time+=500;d.setPaused(false);time+=6000;d.tick();assert.equal(last,'');
 assert.ok(d.emit('attack'));time+=6000;d.tick();const count=calls.length;assert.ok(d.emit('attack'));assert.equal(last,'そこだ！');assert.equal(calls.length,count);time+=6000;d.tick();assert.ok(d.emit('guard'));assert.ok(d.emit('dead'));assert.equal(last,'無念だ……');
});
test('only one location HUD and no old capital label; renderer uses shared gait',()=>{
 const html=fs.readFileSync('map-studio.html','utf8'),renderer=fs.readFileSync('src/product-game/map-studio-renderer.mjs','utf8');
 assert.doesNotMatch(html,/capitalStageLabel|capitalClock/);assert.match(html,/radarLocation.id='fieldLocation'/);assert.match(html,/movementVector\(dx,dz,yaw/);assert.match(renderer,/movementGait\(speed/);
});

import {planTraversal,traversalPose,planCombatJump} from '../src/product-game/field-traversal.mjs';
import {tickPreviewEnemies,ENEMY_LEASH_M,worldCameraTarget} from '../src/product-game/world-area-enemy-preview.mjs';
import {capitalRegion} from '../src/product-game/capital-stage-layout.mjs';
import {placeFieldNpcs,nearestFieldNpc,speakFieldNpc,npcContextLine} from '../src/product-game/field-npcs.mjs';
import {createBgmContextRouter,buildBgmProfiles} from '../src/product-game/bgm-context-router.mjs';
const stage=JSON.parse(fs.readFileSync('data/map-studio/chapter-01-eryndor-capital-stage.json'));

test('walkable step, jump and chest-high ledge have swept landings; taller wall and blocked ceiling are rejected',()=>{
 const make=(rise,blocked=()=>false)=>planTraversal({x:0,y:0,z:0,dx:1,dz:0,height:1.75,radius:.28,ground:(x,z,feet,limit)=>x>=.4?rise:0,canStand:()=>true,blocked});
 for(const [h,kind] of [[.48,'step'],[.8,'jump'],[1.15,'climb']]){const t=make(h);assert.equal(t?.kind,kind);assert.equal(t.clip,{step:'step_up',jump:'jump',climb:'ledge_climb'}[kind]);assert.deepEqual(traversalPose(t,0),t.from);assert.ok(Math.abs(traversalPose(t,t.duration)[1]-h)<1e-6);assert.ok(t.to[0]>=.4);}
 assert.equal(make(1.4),null);assert.equal(make(.8,(x,y)=>y>.50),null);assert.equal(planTraversal({x:0,y:0,z:0,dx:1,dz:0,height:1.75,radius:.28,ground:()=>0,canStand:()=>true,blocked:()=>false}),null);
});
test('actual royal entry has continuous walkable paving and step-to-floor landing',()=>{
 const b=bakeBuildings({buildings:[{id:'castle',objectId:'arch-assembly-royal-castle',position:[0,0,0],yaw:0,scale:1}]},master),p=buildingCollision(b);let feet=0;
 for(let z=25.5;z>=9.2;z-=.05){const y=buildingGround(p,0,z,0,feet);assert.ok(y-feet<=.35001,'rise at '+z);assert.equal(buildingBlocked(p,0,z,y,.28,1.75),false,'blocked '+z);feet=y;}
 assert.equal(feet,.5);assert.ok(p.some(x=>x.path.endsWith('ref-entry-landing')&&x.walkable));
});
test('actual capital far ground spans all 112x112 tiles and castle is always present across distant region',()=>{
 for(const [cx,cz] of [[56,100],[1,1],[110,110],[56,56]]){const map=capitalRegion(stage,cx,cz);assert.equal(map.scenery.ground.width,112);assert.equal(map.scenery.ground.height,112);assert.equal(map.scenery.ground.tiles.length,12544);assert.equal(map.scenery.ground.heights.length,113*113);assert.ok([...map.buildings,...map.scenery.buildings].some(x=>x.objectId==='arch-assembly-royal-castle'));assert.equal(new Set([...map.buildings,...map.scenery.buildings].map(x=>x.id)).size,map.buildings.length+map.scenery.buildings.length);}
});
test('enemy loses sight and immediately returns without chasing beyond its home leash',()=>{
 const e={id:'guard',position:[30,0,30],home:[30,0,30],yaw:0,speed:0,phase:0,alertness:0,alertState:'unaware',alive:true};
 const pkg={tileSize:5,width:20,height:20,collision:Array(400).fill(true)};let sight=true;const options={heightAt:()=>0,canSee:()=>sight};
 for(let i=0;i<45;i++)tickPreviewEnemies([e],pkg,30,38,.1,options);
 assert.equal(e.alertState,'detected');assert.ok(e.position[2]>31);
 for(let i=0;i<40;i++){tickPreviewEnemies([e],pkg,30,60,.1,options);assert.ok(Math.hypot(e.position[0]-30,e.position[2]-30)<=ENEMY_LEASH_M+.01);}
 sight=false;tickPreviewEnemies([e],pkg,30,38,.1,options);assert.notEqual(e.alertState,'detected');assert.equal(e.lastKnownPlayerPosition,null);
 for(let i=0;i<150&&e.alertState==='returning';i++)tickPreviewEnemies([e],pkg,30,90,.1,options);
 assert.ok(Math.hypot(e.position[0]-30,e.position[2]-30)<.2);
});
test('automatic encounter lock zoom and down-state movement restriction',()=>{
 assert.ok(worldCameraTarget({nearEnemy:true}).distance<worldCameraTarget({}).distance);
 const html=fs.readFileSync('map-studio.html','utf8');assert.match(html,/nearEnemy:!!locked&&\(!!execution\|\|!!combat\?\.active\)/);assert.match(html,/event.type==='stealthSuccess'/);assert.match(html,/executionCamera&&now<executionCamera.until/);assert.match(html,/if\(weaponTransition\(now\)\|\|\(combat&&\(combat\.player\.hitStunUntil\?\?0\)>combat\.runtime\.time\)\|\|combat\?\.player\.recovery\|\|\(combat\?\.player\.impact\?\.down\|\|combat\?\.player\.impact\?\.recovering\)\)\{dx=0;dz=0;/);
});
test('authored civilian is near spawn, excluded from combat and available for Japanese dialogue',()=>{
 const bank=JSON.parse(fs.readFileSync('data/map-studio/product-npcs.json')),map=capitalRegion(stage,56,100),p={tileSize:5,width:map.width,height:map.height,collision:Array(map.tiles.length).fill(true)};const actors=placeFieldNpcs(bank,map,p,{heightAt:()=>0});const npc=nearestFieldNpc(actors,map.spawn.x*5,0,map.spawn.z*5);
 assert.equal(npc?.id,'citizen-mira');assert.equal(npc.npc,true);assert.ok(bank.npcs.every(n=>n.lines.every(l=>l.text&&l.reading)));
 const spoken=[];assert.ok(speakFieldNpc(npc.lines[0],{getVoices:()=>[{lang:'ja-JP'}],cancel(){},speak:u=>spoken.push(u)},class{constructor(t){this.text=t}}));assert.equal(spoken[0].text,npc.lines[0].reading);
 const html=fs.readFileSync('map-studio.html','utf8');assert.match(html,/combat\.bind\(enemyPlacements\)/);assert.match(html,/fieldActors=\[\.\.\.enemyPlacements,\.\.\.fieldNpcs\]/);
});
test('copied music has license metadata, Git blob identity and BGM scope routing',async()=>{
 const bank=JSON.parse(fs.readFileSync('data/map-studio/product-bgm.json'));assert.equal(Object.keys(bank.assets).length,9);const profiles=[{id:'bgm_town',scope:'area'},{id:'bgm_castle',scope:'building'},{id:'bgm_battle',scope:'combat'}].map(p=>({...p,assetId:bank.profiles[p.id]}));const master={profiles};
 for(const a of Object.values(bank.assets)){assert.ok(a.licenseVerified&&a.commercialUse&&a.redistributionAllowed);assert.match(a.sourceGitBlob,/^[a-f0-9]{40}$/);if(fs.existsSync(a.url)||process.env.CI){const bytes=fs.readFileSync(a.url);assert.equal(bytes.length,a.bytes);assert.equal(createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex'),a.sourceGitBlob);}}
 const events=[],router=createBgmContextRouter({master,engine:{setBgm:async c=>{events.push(c.classId);return true}},assets:bank.assets});
 await router.update({area:'bgm_town'});await router.update({area:'bgm_town',building:'bgm_castle'});await router.update({area:'bgm_town',building:'bgm_castle',battle:'bgm_battle'});await router.update({area:'bgm_town'});
 assert.deepEqual(events,['bgm_town','bgm_castle','bgm_battle','bgm_town']);assert.equal(buildBgmProfiles(master).classes.bgm_battle.events.bgm.assetId,'stock_battle');
});


test('placed royal castle retains all six stair flights and walkable tread heights',()=>{
 const placement=stage.sections.flatMap(s=>s.buildings||[]).find(p=>p.objectId==='arch-assembly-royal-castle');
 assert.ok(placement);
 const parts=buildingCollision(bakeBuildings({buildings:[placement]},master));
 for(let f=0;f<6;f++){
  const flight=parts.filter(p=>p.path.includes('/ref-stair-flight-'+f+'/'));
  const treads=flight.filter(p=>p.walkable).sort((a,b)=>a.max[1]-b.max[1]);
  assert.equal(treads.length,20);
  assert.equal(flight.filter(p=>!p.walkable).length,26);
  let feet=treads[0].max[1]-.25;
  for(const tread of treads){
   const x=(tread.min[0]+tread.max[0])/2,z=(tread.min[2]+tread.max[2])/2;
   const y=buildingGround(flight,x,z,placement.position[1],feet);
   assert.ok(Math.abs(y-tread.max[1])<1e-5,'flight '+f+' tread '+tread.path);
   assert.ok(y-feet<=.35001);
   feet=y;
  }
 }
});


test('all registered building assemblies preserve render and collision bounds under placement transforms',async()=>{
 const {prepareBuildingInstanceGroups}=await import('../src/product-game/map-studio-buildings.mjs');
 const assemblies=master.objects.filter(o=>o.model?.type==='building-assembly');
 assert.ok(assemblies.length>0);
 for(const o of assemblies){
  const baked=bakeBuildings({buildings:[{id:'audit',objectId:o.id,position:[17,3,-29],yaw:.73,scale:1.4}]},master);
  const render=new Map(prepareBuildingInstanceGroups(baked).flat().map(p=>[p.path,p.matrix]));
  for(const p of buildingCollision(baked)){
   const m=render.get(p.path);assert.ok(m,p.path);
   const corners=[-.5,.5].flatMap(x=>[0,1].flatMap(y=>[-.5,.5].map(z=>[0,1,2].map(i=>m[i]*x+m[i+4]*y+m[i+8]*z+m[i+12]))));
   for(let i=0;i<3;i++){
    assert.ok(Math.abs(p.min[i]-Math.min(...corners.map(v=>v[i])))<1e-6,p.path+' min '+i);
    assert.ok(Math.abs(p.max[i]-Math.max(...corners.map(v=>v[i])))<1e-6,p.path+' max '+i);
   }
  }
 }
});

 test('engaged enemy remains locked during temporary loss of sight and elevation change',()=>{
 const f=comboFight();const p=f.target.placement; p.alertState='returning';p.position[1]=2;
 f.tick(.1,0,0,0,{canHit:()=>false,hp:100});assert.equal(f.active,true);assert.equal(f.lockedTarget.key,'a');assert.equal(f.attack({strength:'weak'}),false);
 });
 test('stealth execution persists death and emits a distinct action',()=>{
 const states=new Map();const f=createFieldCombat({width:30,height:30,enemyStates:states});const p={...enemy('a',0,1),alertState:'unaware',yaw:0};f.bind([p]);f.tick(.1,0,0,0);assert.ok(f.stealthKill());assert.equal(states.get('a').hp,100);f.tick(.6,0,0,0);assert.equal(states.get('a').hp,0);assert.ok(f.runtime.events.some(e=>e.type==='unitHit'&&e.sourceId===0));assert.equal(p.alive,false);assert.equal(f.actionSpec.id,'stealth-kill');assert.ok(f.weaponDrawn);
 });
 test('blocked full recoil still permits partial displacement',()=>{
 const f=comboFight();const p=f.target.placement;const x=p.position[0];assert.ok(f.attack({strength:'weak',canHit:(a,b)=>a.team!==1||b.x<=x+.09}));assert.equal(p.position[0],x);f.tick(.17,0,0,0,{canHit:(a,b)=>a.team!==1||b.x<=x+.09});assert.ok(p.position[0]>x&&p.position[0]<=x+.09);
 });

test('sword impact misses if target leaves reach during windup',()=>{const f=comboFight();const victim=f.target;const hp=victim.hp;assert.ok(f.attack({strength:'weak'}));victim.placement.position[0]=8;f.tick(.2,0,0,0);assert.equal(victim.hp,hp);assert.ok(!f.runtime.events.some(e=>e.type==='unitHit'&&e.sourceId===0));});

test('stealth strike cannot hit through a newly obstructed path',()=>{const f=createFieldCombat({width:30,height:30});const p={...enemy('a',0,1),alertState:'unaware',yaw:0};f.bind([p]);f.tick(.1,0,0,0);assert.ok(f.stealthKill());f.tick(.6,0,0,0,{canHit:()=>false});assert.equal(p.hp,100);assert.equal(p.alive,true);});

test('weapon contact uses world-space blade and body height',()=>{const victim={x:1,z:0,height:0};assert.equal(weaponSegmentContact([[0,1,0],[2,1,0]],victim),true);assert.equal(weaponSegmentContact([[0,4,0],[2,4,0]],victim),false);assert.equal(weaponSegmentContact([[0,1,2],[2,1,2]],victim),false);assert.equal(weaponSegmentContact(null,victim),false);});

 test('sword attack publishes bounded animation duration for renderer synchronization',()=>{const f=comboFight();assert.ok(f.attack({strength:'weak'}));assert.ok(f.actionSpec.duration>0&&f.actionSpec.duration<=.36);});

test('instant kill works from front before stance and is blocked after stance',()=>{const f=createFieldCombat({width:30,height:30});f.bind([{...enemy('a',0,-1),alertState:'detected',yaw:0}]);f.tick(.1,0,0,0);assert.equal(f.stealthTarget()?.key,'a');f.units[1].stanceReady=true;assert.equal(f.stealthTarget(),null);});

import {combatStepVector,sweepCombatStep} from '../src/product-game/field-movement.mjs';
test('combat steps preserve target separation and stop before obstacles',()=>{
 const p={x:0,z:0},t={x:3,z:0};const dash=combatStepVector('dash',p,t);assert.ok(Math.abs(dash.distance-1.55)<1e-9);
 const end=sweepCombatStep(p,dash,(x,z)=>x<.8);assert.ok(end.x>0&&end.x<.8);assert.equal(end.z,0);
 assert.equal(combatStepVector('backstep',p,t).x,-1);assert.equal(combatStepVector('sidestep-left',p,t).z,1);assert.equal(combatStepVector('sidestep-right',p,t).z,-1);assert.equal(combatStepVector('dash',p,p),null);
});

test('blade sweep visits narrow contact windows and rejects invalid samples',()=>{const victim={x:1,z:0,height:0},a=[[0,1,-1],[2,1,-1]],b=[[0,1,1],[2,1,1]];assert.equal(sweptWeaponContact(a,b,victim,0,1,.49,.51),true);assert.equal(sweptWeaponContact(a,b,victim,0,1,.01,.02),false);assert.equal(sweptWeaponContact(a,[[0,1,NaN],[2,1,0]],victim,0,1,.5,1),false);assert.equal(sweptWeaponContact(null,b,victim,0,1,.49,.51),false);});

test('authored NPC uses floor hint and its own occupation and personality',()=>{const map={stageId:'test',continentOrigin:[0,0]},p={tileSize:5,width:2,height:2,collision:[1,1,1,1]},bank={stageId:'test',npcs:[{id:'g',position:[2,12,2],occupation:'guard',personality:'serious'}]};const actors=placeFieldNpcs(bank,map,p,{heightAt:()=>0,groundAt:(x,z,y)=>y,canPlace:(x,y)=>y===12});assert.equal(actors[0].position[1],12);assert.equal(npcContextLine(actors[0],{index:0}),'異常なし。巡回を続けよう。');});
test('accepted execution survives the target drawing before impact',()=>{const f=createFieldCombat({width:30,height:30});const p={...enemy('a',0,1),alertState:'unaware',yaw:0};f.bind([p]);f.tick(.1,0,0,0);assert.ok(f.stealthKill());f.units[1].stanceReady=true;f.tick(.6,0,0,0);assert.equal(p.hp,0);});

test('combat jump arc reuses configured gravity, preserves separation and rejects ceiling or unsafe ground',()=>{const args={x:0,y:0,z:0,target:{x:2,z:0},gravity:9.81,ground:()=>0,canStand:()=>true,blocked:()=>false};const j=planCombatJump(args);assert.equal(j.clip,'jump_slash');assert.deepEqual(traversalPose(j,0),[0,0,0]);assert.ok(Math.abs(traversalPose(j,j.duration/2)[1]-.5)<1e-8);assert.ok(Math.abs(traversalPose(j,j.duration)[0]-.55)<1e-8);assert.ok(Math.abs(traversalPose(j,j.duration)[1])<1e-8);assert.equal(planCombatJump({...args,blocked:(x,y)=>y>.2}),null);assert.equal(planCombatJump({...args,y:.4}),null);assert.equal(planCombatJump({...args,gravity:0}),null);assert.equal(planCombatJump({...args,canStand:()=>false}),null);});
test('jump slash requires a planned leap and actual sword contact, cancellable during flight',()=>{const setup=()=>{const f=createFieldCombat({width:30,height:30});f.bind([enemy('a',2)]);for(let i=0;i<13;i++)f.tick(.1,0,0,0);return f;};const plan={kind:'combat-jump',duration:.7};let f=setup(),hp=f.target.hp;assert.equal(f.useSkill('field-jump-slash'),false);assert.equal(f.useSkill('field-jump-slash',{jumpPlan:plan}),true);assert.equal(f.actionSpec.animation,'jump_slash');assert.equal(f.actionSpec.duration,.7);f.tick(.8,0,0,0);assert.equal(f.target.hp,hp);f=setup();hp=f.target.hp;assert.equal(f.useSkill('field-jump-slash',{jumpPlan:plan}),true);f.tick(.4,0,.4,0,{weaponSegment:[[1.5,1,0],[2.5,1,0]]});assert.ok(f.target.hp<hp);f=setup();hp=f.target.hp;assert.ok(f.useSkill('field-jump-slash',{jumpPlan:plan}));f.cancelJumpAttack();f.tick(.4,0,0,0,{weaponSegment:[[1.5,1,0],[2.5,1,0]]});assert.equal(f.target.hp,hp);});

test('registered assembly access anchors are audited with transformed collision and diagnostic paths',()=>{const assets=master.objects.filter(o=>o.model?.type==='building-assembly');const placements=assets.map((o,i)=>({id:'audit-'+i,objectId:o.id,position:[i*200,0,0],scale:1,yaw:Math.PI/4}));const baked=bakeBuildings({buildings:placements},master),rows=auditBuildingAccess(baked);assert.ok(rows.length>0);assert.ok(rows.some(r=>r.type==='entrance'));assert.ok(rows.some(r=>r.type==='lift'));assert.ok(rows.every(r=>r.center.position.every(Number.isFinite)&&r.featureId&&r.placementId&&['blocked-anchor','blocked-crossing','needs-site-support','clear-anchor'].includes(r.status)));assert.ok(rows.filter(r=>r.center.blocked).every(r=>r.center.blockers.length>0));for(const id of ['arch-assembly-shop','arch-assembly-smithy']){const entrances=rows.filter(r=>r.objectId===id&&r.type==='entrance');assert.ok(entrances.length,id);assert.ok(baked.definitions[id].doorBindings.some(d=>d.id.includes('/res-access-door-entry/')),id+' registered entry gate; verified open/closed separately in residential-access.test.mjs');}assert.equal(master.objects.find(o=>o.id==='arch-part-rug').collision.walkable,true);const issues=rows.filter(r=>r.status!=='clear-anchor');console.log('ASSY_ACCESS_AUDIT '+JSON.stringify({assemblies:assets.length,features:rows.length,clearAnchors:rows.length-issues.length,issues:issues.map(r=>({objectId:r.objectId,featureId:r.featureId,status:r.status,position:r.center.position,support:r.center.support,blockers:r.center.blockers,crossings:r.crossings.filter(c=>!c.clear)}))}));});

test('generated residents avoid furniture and remain on actual rotated, scaled room floors',()=>{
 const id='arch-assembly-large-house',b=bakeBuildings({buildings:[{id:'h',objectId:id,position:[50,0,50],scale:1.2,yaw:Math.PI/4}]},master);
 const def=b.definitions[id];def.mapFeatures=def.mapFeatures.filter(f=>/\/(dining|bedroom1)$/.test(f.id));
 const parts=buildingCollision(b),p={tileSize:5,width:20,height:20,collision:Array(400).fill(true),buildings:b},bank={stageId:'other',npcs:[{id:'template',position:[0,0,0]}]},map={stageId:'test'};
 const groundAt=(x,z,y)=>buildingGround(parts,x,z,-Infinity,y),actors=placeFieldNpcs(bank,map,p,{heightAt:()=>0,groundAt});
 assert.equal(actors.length,2);
 for(const n of actors){const [x,y,z]=n.position;assert.ok(Number.isFinite(y));assert.equal(buildingBlocked(parts,x,z,y,.32,1.75),false);assert.equal(groundAt(x,z,y),y);const i=Number(n.id.at(-1)),f=def.mapFeatures[i],dx=x-50,dz=z-50,lx=(dx+(-dz))/Math.sqrt(2)/1.2,lz=(dx+dz)/Math.sqrt(2)/1.2;assert.ok(Math.abs(lx-f.position[0])<=Math.abs(f.corners[2][0]-f.corners[0][0])/2);assert.ok(Math.abs(lz-f.position[2])<=Math.abs(f.corners[1][2]-f.corners[0][2])/2);}
 assert.deepEqual(placeFieldNpcs(bank,map,p,{heightAt:()=>0,groundAt:()=>NaN}),[]);
 assert.deepEqual(placeFieldNpcs(bank,map,{...p,collision:Array(400).fill(false)},{heightAt:()=>0,groundAt}),[]);
});

 test('royal castle gate center corridor remains free of static collision',()=>{
 const baked=bakeBuildings({buildings:[{id:'gate-regression',objectId:'arch-assembly-royal-castle',position:[0,0,0],scale:1,yaw:0}]},master);
 const physics=buildingCollision(baked);
 for(let z=67;z<=73;z+=.25)assert.equal(buildingBlocked(physics,0,z,0,.28,1.75),false,'royal gate center z='+z);
 });

 test('placed royal castle gate has a clear transformed longitudinal crossing',()=>{
 const placement=stage.sections.flatMap(s=>s.buildings||[]).find(p=>p.objectId==='arch-assembly-royal-castle');
 assert.ok(placement);
 const rows=auditBuildingAccess(bakeBuildings({buildings:[placement]},master),{span:3});
 const gate=rows.find(r=>r.featureId==='arch-assembly-royal-castle/gate'&&r.type==='entrance');
 assert.ok(gate,'registered gate feature');
 assert.equal(gate.center.blocked,false,JSON.stringify(gate.center));
 assert.ok(gate.crossings.some(c=>c.axis===2&&c.clear),JSON.stringify(gate.crossings));
 console.log('ROYAL_GATE_SITE_SUPPORT '+JSON.stringify({placementId:gate.placementId,status:gate.status,center:gate.center,crossings:gate.crossings}));
 });

test('lift shaft guard blocks absent cabin only within landing footprint',async()=>{
 const {liftShaftEntryBlocked}=await import('../src/product-game/map-studio-buildings.mjs');
 const assert=(await import('node:assert/strict')).default;
 const floor={path:'castle/lift-cabin/p0',walkable:true,min:[-1.75,0,-1.75],max:[1.75,.5,1.75]};
 const away={...floor,min:[-1.75,5,-1.75],max:[1.75,5.5,1.75]};
 assert.equal(liftShaftEntryBlocked([floor],[away],'castle',0,0,.5,.5),true);
 assert.equal(liftShaftEntryBlocked([floor],[floor],'castle',0,0,.5,.5),false);
 assert.equal(liftShaftEntryBlocked([floor],[away],'castle',2,0,.5,.5),false);
 assert.equal(liftShaftEntryBlocked([floor],[away],'castle',0,0,2,.5),false);
});
