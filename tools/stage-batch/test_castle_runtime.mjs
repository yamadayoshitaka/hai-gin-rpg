import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const viewer=readFileSync('stage-asset-viewer.html','utf8');
const studio=readFileSync('body-action-studio.html','utf8');
function between(a,b){const i=viewer.indexOf(a),j=viewer.indexOf(b,i);assert.ok(i>=0&&j>i,a);return viewer.slice(i,j);}
const plan=vm.runInNewContext(between('function castleSlabPlan','function carveCastleSlab')+';castleSlabPlan');
const route=vm.runInNewContext(between('function castleGridPath','let guardNavCache')+';castleGridPath');
const box=(x0,z0,x1,z1)=>({min:{x:x0,z:z0},max:{x:x1,z:z1}});
const area=p=>p.reduce((s,[x0,x1,z0,z1])=>s+(x1-x0)*(z1-z0),0);
for(const [hole,expected] of [[box(4,4,6,6),96],[box(-2,-2,2,2),96],[box(0,0,10,10),0],[box(0,0,5,10),50]]){
 const parts=plan(box(0,0,10,10),hole);assert.equal(area(parts),expected);
 for(const [x0,x1,z0,z1] of parts)assert.ok(x1>x0&&z1>z0);
}
assert.equal(plan(box(0,0,10,10),box(11,0,12,2)).length,0);
const p=route({x:0,z:0},{x:4,z:0},(x,z)=>x>=0&&x<=4&&z>=0&&z<=2&&!(x===2&&z<2));
assert.equal(p.length,8);assert.equal(p.at(-1).x,4);assert.equal(p.at(-1).z,0);assert.ok(p.every(q=>!(q.x===2&&q.z<2)));
assert.equal(route({x:0,z:0},{x:4,z:0},()=>false).length,0);
const direct=route({x:0,z:0},{x:3,z:0},()=>true);assert.equal(direct.length,3);
assert.ok(route({x:0,z:0},{x:100,z:0},()=>true,5).length<=5);
for(const s of ['cover_idle','cover_left','cover_right','cover_peek_left','cover_peek_right','crouch_idle','crouch_walk']){assert.ok(viewer.includes(s));assert.ok(studio.includes(s));}
for(const s of ['floorHoles','wallHoles','carveCastleFloor','carveCastleWall','stageStealthAudit','guardPathBudget=2','castle-player-motion-v2','stealthOccluders','playerActuallyMoving','peekHeld=false'])assert.ok(viewer.includes(s),s);
const pairs=vm.runInNewContext(between('function castleDebrisPairs','const castlePerf=')+';castleDebrisPairs');
const rate=vm.runInNewContext(between('function castleMotionRate','function castleFoot')+';castleMotionRate');
const points=[{x:-.01,y:0,z:0},{x:.08,y:0,z:0},{x:9,y:0,z:0},{x:9,y:.1,z:0}];
assert.equal(JSON.stringify(pairs(points)),JSON.stringify([[0,1],[2,3]]));
assert.equal(pairs([]).length,0);
assert.equal(rate(0,1,1),.45);assert.equal(rate(1,1,1),1);assert.equal(rate(10,1,1),3.3);
for(const s of ['stageQualityControl','originalStageLayers','castleSuspicionMeter','playerGroundSpeed','d.navRevision!==castleNavRevision','debrisFloorAt'])assert.ok(viewer.includes(s),s);
const overlap=vm.runInNewContext(between('function castleSegmentBoxOverlap','function stealthRayClear')+';castleSegmentBoxOverlap');
const daylight=vm.runInNewContext(between('function castleDayVisibility','function stealthVisible')+';castleDayVisibility');
const pt=(x,y,z)=>({x,y,z}),bounds=(x,y,z,X,Y,Z)=>({min:pt(x,y,z),max:pt(X,Y,Z)});
assert.ok(overlap(pt(0,1,0),pt(4,1,0),bounds(2,0,-1,3,2,1)));
assert.ok(!overlap(pt(0,1,0),pt(4,1,0),bounds(2,0,2,3,2,3)));
assert.ok(!overlap(pt(0,1,0),pt(4,1,0),bounds(5,0,-1,6,2,1)));
assert.ok(overlap(pt(0,1,0),pt(4,1,0),bounds(4.01,0,-1,5,2,1)));
assert.equal(daylight(0),6);assert.equal(daylight(6),6);assert.equal(daylight(12),12);assert.ok(Math.abs(daylight(18)-6)<1e-8);
const sparse=Array.from({length:80},(_,i)=>pt(i*.5,0,0));
assert.equal(pairs(sparse).length,0);
const dense=Array.from({length:80},()=>pt(0,0,0));assert.equal(pairs(dense).length,3160);
for(const s of ['castleNeighborhoodCache.clear()','castlePerformance','rayCandidateReduction','debrisPairReduction','exploreUiLast<100','cullLast<2000','enemyScansBefore'])assert.ok(viewer.includes(s),s);
const shard=vm.runInNewContext(between('function castleShardGeometry','function resolveCastleStrike')+';castleShardGeometry');
for(const [r,w,h] of [[.1,.06,.01],[.02,.01,.003],[.18,.15,.018]]){
 const {pos,uv}=shard(r,w,h);assert.equal(pos.length,108);assert.equal(uv.length,72);
 assert.ok(pos.every(Number.isFinite));assert.ok(uv.every(v=>v>=0&&v<=1));
 const edges=new Map();let volume=0;for(let i=0;i<pos.length;i+=9){const a=pos.slice(i,i+3),b=pos.slice(i+3,i+6),c=pos.slice(i+6,i+9);for(const [x,y] of [[a,b],[b,c],[c,a]]){const key=[x.join(','),y.join(',')].sort().join('|');edges.set(key,(edges.get(key)||0)+1);}
 volume+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6;}
 assert.ok([...edges.values()].every(n=>n===2));assert.ok(volume>0);
}
const generator=readFileSync('tools/stage-batch/castle_design_blender.py','utf8');
for(const s of ['ceramic_dining_plate','ceramic_dining_cup','metal_dining_knife','metal_dining_fork','"ceramic":'])assert.ok(generator.includes(s),s);
for(const s of ['shatterProp(n,n,undefined)','fragile:/ceramic|glass|porcelain/','previousY-d.p.position.y>.12','[2,4,6][stageQuality]','-pose8'])assert.ok(viewer.includes(s),s);
assert.ok(studio.includes('peekBlend=lean*lean*(3-2*lean)'));
for(const s of ['metal_armory_sword_blade','metal_armory_sword_crossguard','wood_armory_sword_grip','wood_bed_footboard','fabric_bed_headboard_upholstery','paper_desk_document','ceramic_desk_inkpot','ceramic_bedside_pitcher','wood_kitchen_cutting_board','ceramic_alchemy_jar','paper_guard_roster','room-object-inventory.json','placement_omissions','metal_dining_plate','Emission Strength'])assert.ok(generator.includes(s),s);
for(const s of ['castleShadowFocus','light.shadow.mapSize.x','authoredHP','pitcher|tray|inkpot|document','kitchen_counter|shelf'])assert.ok(viewer.includes(s),s);
const change=vm.runInNewContext(between('function castleSwordChange','function castleAttackClip')+';castleSwordChange');
const hasSword=vm.runInNewContext(between('function castleHasSword','function castleSwordChange')+';castleHasSword');
const attackClip=vm.runInNewContext(between('function castleAttackClip','function castleCombatActive')+';castleAttackClip');
assert.equal(change(false,true,true),'draw_sword');
assert.equal(change(true,false,true),'sheathe_sword');
assert.equal(change(false,true,false),null);assert.equal(change(true,false,false),null);
assert.equal(change(true,true,true),null);assert.equal(change(false,false,true),null);
assert.ok(hasSword(['draw_sword','sheathe_sword','combat_idle','combat_walk'].map(name=>({name}))));
assert.ok(!hasSword(['idle','walk','draw_sword'].map(name=>({name}))));
assert.ok(!attackClip({name:'draw_sword'}));assert.ok(!attackClip({name:'sheathe_sword'}));assert.ok(attackClip({name:'slash_down'}));
for(const s of ['castleSwordTransitionUntil','u.swordDrawn','const engaged=u.state==="combat"','if(!engaged&&(!u.actor','戦闘 "+combatCount','-pose8'])assert.ok(viewer.includes(s),s);
for(const s of ["stageMode&&equipmentState.job==='swordsman'","weaponNodes.push(o)","'draw_sword','sheathe_sword','combat_idle','combat_walk'","equipment.setWeaponWorld(stored,'sheathed')"])assert.ok(studio.includes(s),s);
const eligible=vm.runInNewContext(between('function castleTakedownEligible','function castleJob')+';castleTakedownEligible');
const unseen={combat:false,alert:.65,vertical:.1,distance:2.1,visible:false,clear:true,range:2.4};
assert.ok(eligible(unseen));assert.ok(!eligible({...unseen,combat:true}));assert.ok(eligible({...unseen,visible:true}));assert.ok(!eligible({...unseen,clear:false}));assert.ok(!eligible({...unseen,distance:2.5}));assert.ok(eligible({...unseen,distance:3,range:3.2}));assert.ok(!eligible({...unseen,vertical:1}));assert.ok(!eligible({...unseen,alert:.98}));
for(const s of ['mergeGeometries(clones,false)','idx.array.set(indices.subarray','castleBatchedSources.has(o)','castleEntranceRemoved','for(const angle of [0,-sweep*.5,sweep*.5,-sweep,sweep])','for(const h of [.65,1.25,1.75])','emitCastleDust(hit.point','b.max.y>-7.5&&power>=50','const best=combat?candidates.sort','castleJob()==="regent"'])assert.ok(viewer.includes(s),s);
for(const s of ["id==='lucia'?'regent':id==='commander-female'?'swordsman'","'high_quick','high_heavy','double_slash','triple_slash'"])assert.ok(studio.includes(s),s);
for(const s of ['def mount_lantern(wall,yy,z,gg,side=-1,axis="x")','mount_lantern(wall,yy,z,groups[z],side)','abs(p.x-W/2)<2.4'])assert.ok(generator.includes(s),s);
const shared=readFileSync('src/swordsman-quality-v60.mjs','utf8');
const extractShared=(a,b)=>shared.slice(shared.indexOf('export function '+a),shared.indexOf('export function '+b)).replace('export function','function');
const attackWindow=vm.runInNewContext(extractShared('attackWindow','segmentDistance')+';attackWindow');
const phase=vm.runInNewContext(between('function castleAttackPhase','function castleBladeContact')+';castleAttackPhase',{attackWindow});
for(const [id,u,w] of [['slash_down',.2,-1],['slash_down',.5,0],['slash_down',.9,-1],['double_slash',.33,0],['double_slash',.5,-1],['double_slash',.69,1],['triple_slash',.28,0],['triple_slash',.49,1],['triple_slash',.77,2]])assert.equal(phase(id,u),w);
const combo=vm.runInNewContext(extractShared('comboDecision','impactProfile')+';comboDecision');
const cmd={active:true,strength:'weak',hit:true,phase:.6,count:1,queued:true};
assert.ok(combo(cmd));assert.ok(!combo({...cmd,count:3}));assert.ok(!combo({...cmd,hit:false}));assert.ok(combo({...cmd,hit:false,phase:.9}));assert.ok(!combo({...cmd,strength:'strong'}));assert.ok(!combo({...cmd,queued:false}));
for(const s of ['castleBladeContact','bladeCapsuleDistance(start.toArray()','h.hitObjects.clear()','h.hitEnemies.clear()','h.fallbackWindow!==window','walkAction?.time','castleAfterDraw','castleObjectAttack','castleEvadeMotion','castleGuardStart','u.stunUntil','castleCamScanAt>=140','castleBatchRevision!==castleNavRevision','matrixAutoUpdate=false','castleRayCandidates(ray,local)','u.p.distanceToSquared(next)<.43'])assert.ok(viewer.includes(s),s);
for(const s of ["'castle_blade_base','castle_blade_tip'","equipment.bladeSegment()","'dash_slash','riposte','guard_counter'"])assert.ok(studio.includes(s),s);
const exposure=vm.runInNewContext(between('function castleExposureFactor','function stealthVisible')+';castleExposureFactor');
assert.ok(exposure(0)<exposure(1));assert.ok(exposure(1)<exposure(2));assert.equal(exposure(10),1.12);assert.equal(exposure(-10),.70);
const search=vm.runInNewContext(between('function castleSearchOffset','function guardPatrol')+';castleSearchOffset');
for(let i=0;i<9;i++){const v=search(i);assert.ok(v.every(Number.isFinite));assert.ok(Math.abs(Math.hypot(...v)-(1.1+Math.floor(i/3)*.75))<1e-8);}
assert.ok(JSON.stringify(search(0))!==JSON.stringify(search(1)));
for(const s of ['fixtureRevision===castleNavRevision','fixture_group!==f.key','castleLocalLight=near.filter','o.intensity=0;o.visible=false','castleExposureFactor(castleLocalLight)','correction=T.MathUtils.clamp(.32-gap','castleRayCandidates(coverRay','u.searchReached=true','u.searchTarget','u.attackWindup&&(now>u.attackWindup+1000||d>=1.9','footHeard?feet:castleNoise.p','castleNoise={p:hit.point.clone()'])assert.ok(viewer.includes(s),s);
for(const s of ['fixture["fixture_axis"]=axis','part.rotation_euler.z+=math.pi/2','math.ceil((w-4)/6)','mount_lantern(edge,xx,z,groups[z],sign,"y")'])assert.ok(generator.includes(s),s);
const cullFar=vm.runInNewContext(between('function castleCullFar','function castleBatchPrepare')+';castleCullFar');
const player={y:22},roofBox={min:{y:26.6},max:{y:27},distanceToPoint:()=>5};
for(const q of [0,1,2])assert.ok(!cullFar(roofBox,player,q,true));
assert.ok(cullFar({min:{y:31},max:{y:32},distanceToPoint:()=>10},player,0,true));
assert.ok(cullFar({min:{y:18},max:{y:19},distanceToPoint:()=>4},player,0,true));
for(const s of ['if(walking)cut=false','if(walking)$(id).value=""','if(walking)stopWalk();$("floor").value=n','castle_required_asset','castleResetBatches();clearFires()','castleBatchRevision=-1;cullLast=0'])assert.ok(viewer.includes(s),s);
for(const s of ['if 0<z<roof_z else []','slab["castle_required_asset"]="roof_slab"','shield["castle_required_asset"]="training_shield"','shield["castle_required_asset"]="gallery_shield"','expected_training=3*sum','castle-required-assets.json','actual_training==expected_training'])assert.ok(generator.includes(s),s);
const guardResult=vm.runInNewContext(between('function castleGuardResult','function castleBeginGuard')+';castleGuardResult');
for(const [age,active,sp,evading,result] of [[0,true,100,false,'perfect'],[160,true,6,false,'perfect'],[161,true,100,false,'block'],[1200,true,40,false,'block'],[10,false,100,false,'hit'],[10,true,5,false,'hit'],[999,false,0,true,'evade']])assert.equal(guardResult(age,active,sp,evading),result);
const coverInput=vm.runInNewContext(between('function castleCoverInput','function castleIsPeeking')+';castleCoverInput');
for(const [x,y,edge,leave,slide,peek] of [[0,0,0,false,0,0],[.8,0,0,false,1,0],[-.8,0,0,false,-1,0],[.8,0,1,false,0,.8],[-.6,0,-1,false,0,.6],[-.8,0,1,false,-1,0],[0,-.7,1,false,0,.7],[0,-.7,0,false,0,0],[0,.9,1,true,0,0],[.05,0,1,false,0,0]]){const q=coverInput(x,y,edge);assert.equal(q.leave,leave);assert.equal(q.slide,slide);assert.equal(q.peek,peek);}
const combatMarkup=viewer.slice(viewer.indexOf('id="combatCommands"'),viewer.indexOf('id="playerLife"'));
const order=['castleCombatBreak','aimAttack','castleDash','stageGuard','attackLow','breakGuard','attackHigh','magicAttack'];
assert.ok(order.every((id,i)=>combatMarkup.indexOf('id="'+id+'"')>=0&&(i===0||combatMarkup.indexOf('id="'+id+'"')>combatMarkup.indexOf('id="'+order[i-1]+'"'))));
for(const s of ['guardButton.onpointerdown','guardButton.onpointerup=guardButton.onpointercancel=guardButton.onlostpointercapture','castleGuardQueueUntil=now+2200','walkAction.time=clip.duration*.57','if(castleGuardActive(performance.now()))','castleGuardHeld)stageSP','castleGuardResult(now-castleGuardStart','castleCoverInput(axis,stickY,coverEdge)','peekHeld?1:coverPeekAmount','coverNormal?.85:sneaking?.78:1','castleDashUntil=performance.now()+1600','power>=65?32','castleSetCommand("aimAttack",castleLock?"ロック ON":"ロック OFF")'])assert.ok(viewer.includes(s),s);
const techSource=readFileSync('src/arena-techniques.mjs','utf8').replace(/^export /gm,'');
const techApi=vm.runInNewContext(techSource+';({LEVEL_LABELS,MAX_CHAIN,COMBO_TECHNIQUES,recognizeTechnique,enqueueAttack,techniqueWindow,techniqueImpact})');
const simulateCommand=vm.runInNewContext(between('function castleComboClear','let castleSpell=null')+between('function castleBreakAttack','function castleAttackPhase')+between('function tickCastleAttack','function castleSlabPlan')+`
function simulateCommand(t){
 let motionLog=[],damageLog=[];walking=true;stageHP=100;stageSP=100;stageMP=100;castleComboClear();castleAfterDraw=null;castlePendingHit=null;castleMotionUntil=stageAttackAt=0;
 castlePlayMotion=(pattern,rate)=>{const clip=pattern.source.slice(1,-1);motionLog.push(clip);walkAction={time:0,getClip:()=>({duration:1})};return 1000/rate;};
 resolveCastleStrike=(p,r,c,h,i)=>{if(i)damageLog.push(i);};
 t.levels.forEach(level=>castleCommand(level));
 const reserved=castleAttackBuffer.length;
 for(let i=1;i<t.levels.length;i++){walkAction.time=.90;tickCastleAttack();}
 const finisher=castlePendingHit?.motion,recognized=castlePendingHit?.technique?.id;
 for(const [a,b] of t.hitWindows){walkAction.time=(a+b)/2;tickCastleAttack();}
 walkAction.time=1;tickCastleAttack();
 return {reserved,finisher,recognized,damageLog,motionLog,cleared:castlePendingHit===null&&castleSequence.length===0};
}
;simulateCommand`,{...techApi,comboDecision:combo,walking:true,stageHP:100,stageSP:100,stageMP:100,takedown:null,walkActor:{},castleGuardActive:()=>false,castleJob:()=>'swordsman',castleHasSword:()=>false,castleCombatActive:()=>true,walkClips:['low_cut_true','slash_horizontal','high_heavy','low_sweep','double_slash','circle_slash','triple_slash','step_slash'].map(name=>({name})),castleSwordDrawn:true,castleSwordTransitionUntil:0,castleAfterDraw:null,castleObjectUntil:0,castleDashUntil:0,castleMotionUntil:0,stageAttackAt:0,castleAttackBuffer:[],castleSequence:[],castleCurrentTechnique:null,castleComboCount:0,castleQueuedAttack:null,castlePendingHit:null,castlePlayMotion:()=>0,walkAction:null,castleAttackPhase:()=>0,castleBladeContact:()=>null,resolveCastleStrike:()=>{},performance:{now:()=>100},$:()=>({textContent:''})});
for(const t of techApi.COMBO_TECHNIQUES){const v=simulateCommand(t);assert.equal(v.reserved,t.levels.length-1);assert.equal(v.finisher,t.clip);assert.equal(v.recognized,t.id);assert.equal(v.damageLog.length,t.hitWindows.length);assert.ok(v.damageLog.at(-1).knockdown);assert.ok(v.cleared);assert.ok(studio.includes("'"+t.clip+"'"));}
const hp=vm.runInNewContext(between('function castleEnemyMaxHP','function castleEnemyRawDamage')+';castleEnemyMaxHP');
const enemyDamage=vm.runInNewContext(between('function castleEnemyRawDamage','function castleAttackInterval')+';castleEnemyRawDamage');
assert.equal(hp(false),10);assert.equal(hp(true),100);assert.equal(enemyDamage(false),28);assert.equal(enemyDamage(true,2),60);
const doorScore=vm.runInNewContext(between('function castleDoorScore','function toggleNearbyDoor')+';castleDoorScore');
assert.ok(doorScore(1,0,1)<doorScore(1,0,-1));assert.equal(doorScore(2.7,0,1),Infinity);assert.equal(doorScore(1,2,1),Infinity);assert.ok(Number.isFinite(doorScore(2.4,0,-1)));
for(const s of ['enqueueAttack(castleAttackBuffer','recognizeTechnique(sequence)','techniqueWindow(h.technique,phase)','techniqueImpact(h.technique,window)','limit:MAX_CHAIN','castleCommand("low")','castleCommand("mid")','castleCommand("high")','castleEnemyGlobalUntil=now+360','castlePlayerInvUntil=now+750','walking?feet.clone().add(new T.Vector3(0,1.05,0))','castleDoorScore(dist,vertical,face)','castleTechniqueDialog.showModal()'])assert.ok(viewer.includes(s),s);
const gap=vm.runInNewContext(between('function castleCoverGap','function wallRayAt')+';castleCoverGap');
for(const g of [.10,.24,.32,.53,.72,1.24])assert.ok(Math.abs(g+gap(g)-.32)<1e-8);
assert.equal(gap(2),-.92);
const deathClip=vm.runInNewContext(between('function castleDeathClip','function castleStartDeath')+';castleDeathClip');
for(const [names,expected] of [[['idle','fall_back'],'fall_back'],[['fall_back','defeated'],'defeated'],[['down','idle'],'down'],[['idle'],null]])assert.equal(deathClip(names.map(name=>({name})))?.name??null,expected);
for(const s of ['const p=castleCoverPosition(h,n);if(!p)return false;feet.copy(p)','coverAnchor=h.object','walkActor.rotation.y=Math.atan2(n.x,n.z)','castleCoverGap(gap)','if(!floor||Math.abs(floor.point.y-feet.y)>.20)','Wall cover is initiated only by the explicit wall-cover command','coverPeekBlend));walkMixer.update(0)','if(walking&&drag&&!coverNormal)','id="castleWorkspace"','flex-direction:column;min-height:0;overflow:hidden','flex-direction:row','view.append(renderer.domElement,$("playerLife"),$("enemyLife"),fpsHud)','new ResizeObserver(resize).observe($("walkPad"))','if(u.hp<=0){castleTickDeath(u,dt);continue;}','u.mixer.stopAllAction();u.action=null','action.clampWhenFinished=true','u.action.time=u.action.getClip().duration','if(u.corpseSettled)return','castleGroundCorpse(u);u.actor.updateMatrixWorld(true)','if(u.hp<=0)castleStartDeath(u,true)'])assert.ok(viewer.includes(s),s);
assert.ok(studio.includes("if(stageExport)for(const id of ['defeated','down'])"));
const lockRange=vm.runInNewContext(between('function castleLockRange','function castleLockSight')+';castleLockRange');
for(const [vertical,distance,expected] of [[0,2,true],[1.2,3,true],[4.9,8,true],[5.6,8,false],[2,18,false]])assert.equal(lockRange(vertical,distance),expected);
const corpseOffset=vm.runInNewContext(between('function castleCorpseOffset','function castleGroundCorpse')+';castleCorpseOffset');
for(const [supports,expected] of [[[{floor:0,body:.4}],-.392],[[{floor:5,body:5.4},{floor:5,body:5.2}],-.192],[[{floor:0,body:-.2}],.208],[[],0]])assert.ok(Math.abs(corpseOffset(supports)-expected)<1e-8);
assert.ok(!viewer.includes('id="stealthToggle"'));assert.ok(!viewer.includes('$("stealthToggle")'));
for(const s of ['function castlePostureLabel','if(coverNormal||sneaking){releaseCover();sneaking=false','castleLockRange(Math.abs(u.p.y-feet.y)','castleLockSight(u)','desiredPitch=Math.atan2(delta.y+.1','o.getVertexPosition(i,v)','o.skeleton.update()','castleCorpseOffset(supports)','function castleBreakAttack','strikeStage(150','h.breaking?null:castleBladeContact(h)','attack?.breaking?feet.y+2.15','attack?.breaking?null:contact','p.matrixAutoUpdate=true;p.layers.mask=1'])assert.ok(viewer.includes(s),s);
for(const s of ['"roof":((.065,.095,.14,1)','mesh=bpy.data.meshes.new("roof_tower_spire")','spire["castle_required_asset"]="textured_spire"','spire_count==4','bx=21.0 if z==5','brick.inputs["Row Height"].default_value=.18 if family=="roof"'])assert.ok(generator.includes(s),s);
console.log('Castle runtime: stair targeting, independent posture controls, grounded skinned corpses, structural destruction and authored slate roof contracts passed.');


const lodBand=vm.runInNewContext(between('function castleLodBand','function castleLodDetail')+';castleLodBand');
for(const [distance,previous,expected] of [[5,-1,0],[25,-1,1],[65,-1,2],[19,0,0],[44,2,2],[41,2,1],[15,1,0]])assert.equal(lodBand(distance,previous),expected);
const lodDetail=vm.runInNewContext(between('function castleLodDetail','function castleRenderDetail')+';castleLodDetail');
for(const [name,expected] of [['roof_tower_spire',0],['stone_outer_wall',0],['metal_training_shield',0],['wood_chair',1],['metal_fork_tine',2]])assert.equal(lodDetail(name),expected);
for(const s of ['castleRepairSpireMaterials(root)','castle_slate_runtime','castleSpireMaterialAudit','castleRenderDetail(e.o,e.box)','castleLodCounts','map.wrapS=map.wrapT=T.RepeatWrapping'])assert.ok(viewer.includes(s),s);

const triCount=vm.runInNewContext(between('function castleTriangleCount','function castleGeometryLodCandidate')+';castleTriangleCount');
assert.equal(triCount({index:{count:1200},attributes:{position:{count:300}}}),400);
assert.equal(triCount({attributes:{position:{count:900}}}),300);
for(const s of ["lod_variants:Object.fromEntries","castleGeometryLodCompatible","castleGeometryLodRequest(level)","p.raycast=()=>{}","p.geometry=g;p.material=o.material","castleGeometryLodSync();castleBatchSync(now)","geometryLodDraws","castleResetGeometryLod();castleResetBatches()","o.userData.broken||!visibleTree(o)","cullLastNav===castleNavRevision"])assert.ok(viewer.includes(s),s);

for(const s of ["id=\"castleCrouch\"","$(\"castleCrouch\").onclick","function castleTakedownReason","castleReinforce(u,seen,engaged,now)","engaged.push(u)","castleJoinCombat(u,now)","一撃必殺・実行可","castleEntranceRemoved=removed","o.geometry.setAttribute(\"uv\""])assert.ok(viewer.includes(s),s);
assert.ok(!viewer.includes('if(sneaking&&!coverNormal&&inputActive&&coverNow>coverCooldown'));

const walkSpeed2=vm.runInNewContext(between('function castleWalkSpeed','let playerActuallyMoving')+';castleWalkSpeed');
assert.equal(walkSpeed2(false,false,false),5.6);assert.equal(walkSpeed2(false,false,true),4.6);assert.equal(walkSpeed2(false,true,false),1.64);assert.equal(walkSpeed2(true,true,false),1.4);
const shouldDown=vm.runInNewContext(between('function castleShouldDown','function castleStartDown')+';castleShouldDown');
assert.ok(shouldDown(50,'high',false));assert.ok(shouldDown(65,null,false));assert.ok(shouldDown(35,'mid',true));assert.ok(!shouldDown(20,'low',false));
for(const s of ["castleStartDown(u,power>=65?2.8:1.8)","if(castleTickDown(u,dt))continue","u.knockdown||now<(u.stunUntil??0)","coverNarrow?0:coverEdge||coverSide||1","coverNarrow?2.65:2.25","castleEntranceCandidates=gateCandidates","function castleIsGate","const clear=points.some","城門を開く","if(coverNormal)releaseCover();toggleNearbyDoor(a.value)"])assert.ok(viewer.includes(s),s);

const stream=vm.runInNewContext(between('function castleFloorSlot','function castlePortalKey')+';({castleFloorSlot,castleAdjacentFloors,castleExteriorMesh,castleFloorVisibility,castleFarExterior})');
assert.equal(JSON.stringify(stream.castleAdjacentFloors(2)), '[1,2,3]');
assert.equal(JSON.stringify(stream.castleAdjacentFloors(0)), '[0,1]');
assert.equal(stream.castleFloorSlot(5,undefined,2),3);assert.equal(stream.castleFloorSlot(4.7,undefined,3),3);assert.equal(stream.castleFloorSlot(4.2,undefined,3),2);assert.equal(stream.castleFloorSlot(0,undefined,1),2);
assert.ok(stream.castleFloorVisibility(5,[1,2,3],[],true,5,12));assert.ok(!stream.castleFloorVisibility(5,[1,2,3],[],false,5,12));assert.ok(stream.castleFloorVisibility(1,[2,3,4],[1,2,3],false,5,4));
assert.ok(stream.castleExteriorMesh('roof_tower_spire'));assert.ok(!stream.castleExteriorMesh('wood_table_top'));assert.ok(stream.castleFarExterior(41,false));assert.ok(stream.castleFarExterior(35,true));assert.ok(!stream.castleFarExterior(29,true));
for(const s of ["castleWarmUntil=now+1600","castlePortalCells.add","castlePreviousFloors.includes(meta.floor)","castleStreamCull(e.box,feet,stageQuality,e.o)","castleCullPass={wanted:[0,0,0]}","deadline=performance.now()+2.5","castleEnemyWarmAt=now+140","now-u.warmAwayAt>6500","castleFarView&&level!==2","farExterior:castleFarView","castleBatchPass={index:0}"])assert.ok(viewer.includes(s),s);

const gameParts=vm.runInNewContext(between('function castleCharacterPart','function castleCharacterParts')+';({castleCharacterPart,castleCharacterBand})');
for(const [name,level] of [['body',0],['hair_main',0],['weapon_sword',0],['teeth',2],['eyelash_L',2],['earring',1]])assert.equal(gameParts.castleCharacterPart(name),level);
for(const [distance,previous,band] of [[2,-1,0],[12,-1,1],[25,-1,2],[8.5,0,0],[18,2,2],[6,1,0]])assert.equal(gameParts.castleCharacterBand(distance,previous),band);
const enemyApproach=vm.runInNewContext(between('function castleEnemyApproach','function initStealth')+';castleEnemyApproach');assert.equal(enemyApproach(8),2.55);assert.equal(enemyApproach(2),1.45);
for(const s of ["castlePrimeFloors()","castleKeepStructure(meta,horizontal,dy)","castleFloorMeshes.set(floor,[])","castleSafeCamera(eye,castleCamPosition)","castleGroundMovingPose(u)","attack?.breaking?0:","range:hp<=0?16:7","u.lastNoiseId!==castleNoise.id","u.state=\"search\"","castleCharacterLod(u,camera.position.distanceTo(u.p))","u.gameParts=castleCharacterParts(actor)","characterLodBands","floorStructuralMeshes","u.attackWindup&&performance.now()>=(u.motionUntil??0)"])assert.ok(viewer.includes(s),s);

const dayProfile=vm.runInNewContext(between('function castleDaylightProfile','function castleWindowInit')+';castleDaylightProfile',{T:{MathUtils:{smoothstep:(x,min,max)=>{const t=Math.max(0,Math.min(1,(x-min)/(max-min)));return t*t*(3-2*t);}}}});
const morning=dayProfile(Math.sin(Math.PI/12),true),nightLight=dayProfile(0,true);
assert.ok(morning.hemi>1);assert.ok(morning.exposure>1.4);assert.ok(morning.direct>.6);assert.ok(nightLight.hemi<.5);assert.equal(nightLight.direct,0);
const guardState=vm.runInNewContext(between('function castleGuardActive','const guardButton=')+';castleGuardActive',{walking:true,castleCombatActive:()=>true,stageSP:50,guardUntil:100,castleGuardHeld:true});
assert.ok(guardState(3000));
const guardTap=vm.runInNewContext(between('function castleGuardActive','const guardButton=')+';castleGuardActive',{walking:true,castleCombatActive:()=>true,stageSP:50,guardUntil:550,castleGuardHeld:false});
assert.ok(guardTap(400));assert.ok(!guardTap(600));
const guardDepleted=vm.runInNewContext(between('function castleGuardActive','const guardButton=')+';castleGuardActive',{walking:true,castleCombatActive:()=>true,stageSP:5,guardUntil:550,castleGuardHeld:true});
assert.ok(!guardDepleted(400));
for(const s of ['castleWindowSun(now,hour,sun,observer)','stone_window_sill','castleWindowFx.length','castleRayCandidates(probe,stealthOccluders(start,end))','-webkit-touch-callout:none','addEventListener("contextmenu"','addEventListener("selectstart"','guardUntil=now+550','castleBeginGuard(true)','collisionSweep:','break collisionSweep','Math.min(t,1/30)','now-propLastTick<125'])assert.ok(viewer.includes(s),s);

const spellCatalog=vm.runInNewContext(readFileSync('src/arena-magic-catalog.mjs','utf8').replace(/^export /gm,'')+';({ARENA_MAGIC,LUCIA_COMBAT})');
assert.equal(spellCatalog.LUCIA_COMBAT.ordinaryRangedSpell,'qi_bolt');assert.equal(spellCatalog.LUCIA_COMBAT.meleePrimary,false);
assert.equal(spellCatalog.LUCIA_COMBAT.ultimateSpell,'silver_resonance');
const availableMagic=vm.runInNewContext(between('const castleMagicSupported=','function castleMagicDialog')+';castleMagicAvailable');
for(const id of ['qi_bolt','fireball','ice_lance','slow','sleep','attack_down','silver_resonance','heal'])assert.ok(availableMagic(spellCatalog.ARENA_MAGIC.find(t=>t.id===id)),id);
assert.ok(!availableMagic(spellCatalog.ARENA_MAGIC.find(t=>t.id==='dispel')));
for(const s of ['m.decompose(inner.position,inner.quaternion,inner.scale)','inner.matrixAutoUpdate=true','actor.userData.stageBodyProfile','castle_head_crown','castle_head_chin',"['fire','ice','lightning','holy','heal']","stageExport&&equipmentState.job==='swordsman'"])assert.ok(studio.includes(s),s);
for(const s of ['-pose8-trs9','castleAuditCastBody(g.scene,id)','ratio-profile.headRatio','castleOpenMagicTargets("qi_bolt")','castleOpenMagicList()','LUCIA_COMBAT.ultimateSpell','castleTickSpell();updateStageCull()','t.castSeconds*1000','stageMP-=t.mp;stageSP-=t.sp','castleSpell=null;castlePendingHit=null'])assert.ok(viewer.includes(s),s);

for(const s of ['iron_dungeon_entry','metal_dungeon_entry_bar','metal_dungeon_entry_crossbar','wood_service_counter_top','wood_service_counter_side','support_assembly','tree_trunks=','fountain_bases=','pivot["door_sign"]=1'])assert.ok(generator.includes(s),s);
for(const s of ['castleIndexSupportAssemblies(root)','castleBreakAssembly(o)','castleDebrisSurfaces(p)','p=n.clone(false)','p.matrixAutoUpdate=true;p.layers.mask=1','d.floor===undefined?-Infinity','castleBatchRevision=-1;cullLast=0;savePlacement()','castlePreparePracticeTile(root)','castle_practice_floor','castleActionMode?castlePracticeCount:10','root.userData.royalTown&&f.userData.floor_label==="城下町"','action-practice:'])assert.ok(viewer.includes(s),s);
for(const s of ['castle-action-bridge:start','castle-grand-hall-v1','登録マップチップ・実戦テスト','url.searchParams.set("from","action")','url.searchParams.set("cast",cast)','url.searchParams.set("enemies"','e.stopImmediatePropagation()'])assert.ok(studio.includes(s),s);
const child={isMesh:true,userData:{},name:'metal_dungeon_entry_bar'},door={userData:{interactive_door:true},traverse:fn=>fn(child)};child.parent=door;
const partSet=vm.runInNewContext(between('function castleBreakAssembly','function castleDebrisSurfaces')+';castleBreakAssembly',{root:{},doorMotion:new Map(),castleSupportGroups:new Map()});
assert.ok(partSet(child).has(child));assert.ok(door.userData.broken);

const royalPlan=vm.runInNewContext(between('function castleTownPlan','async function castleComposeRoyalTown')+';castleTownPlan')();
const registeredTownIds=new Set(JSON.parse(readFileSync('assets/stage-source/jobs.json','utf8')).map(a=>a.id));
assert.equal(royalPlan.tiles.length,176);assert.equal(royalPlan.objects.length,24);
assert.equal(new Set(royalPlan.tiles.map(p=>p.x+','+p.z)).size,176);
for(const p of [...royalPlan.tiles,...royalPlan.objects])assert.ok(registeredTownIds.has(p.id),p.id);
assert.equal(royalPlan.tiles.filter(p=>p.id==='tile-cross').length,5);
assert.ok(royalPlan.tiles.filter(p=>p.x===0&&p.row!==10).every(p=>['tile-straight','tile-cross'].includes(p.id)));
for(const s of ['castleComposeRoyalTown(g.scene)','城下町の登録モデル不足','templates.get(p.id)','src.clone(true)','mergeGeometries(clones,false)','townGround=true','townDecoration=true','root.userData.royalTown&&f.userData.floor_label==="城下町"','castleTownRequested(castleActionParams)','root.userData.townEntry'])assert.ok(viewer.includes(s),s);
assert.ok(studio.includes('["royal-castle","castle-grand-hall-v1","tiles"].includes(stage.value)'));

const infiltration=vm.runInNewContext(between('function castleTownGuardBudget','async function castleComposeRoyalTown')+';({castleTownGuardBudget,castleTownWaterBlocked})');
assert.equal(royalPlan.tiles.filter(p=>p.id==='tile-river').length,11);
assert.equal(royalPlan.objects.filter(p=>p.id==='bridge-review').length,2);
assert.equal(royalPlan.objects.filter(p=>p.id==='house-review').length,8);
assert.ok(royalPlan.entry[2]>royalPlan.riverZ+20);
assert.equal(infiltration.castleTownGuardBudget(10,true),4);assert.equal(infiltration.castleTownGuardBudget(10,false),6);
assert.equal(infiltration.castleTownGuardBudget(1,true),0);assert.equal(infiltration.castleTownGuardBudget(1,false),1);
assert.ok(infiltration.castleTownWaterBlocked({x:12,z:63},[0,0,0]));
assert.ok(!infiltration.castleTownWaterBlocked({x:0,z:63},[0,0,0]));
assert.ok(!infiltration.castleTownWaterBlocked({x:24,z:63},[0,0,0]));
assert.ok(!infiltration.castleTownWaterBlocked({x:12,z:60},[0,0,0]));
for(const s of ['town_river_water_','town_bridge_deck_','p.distanceToSquared(entry)<18*18','if(root.userData.royalTown){sneaking=true;castlePostureLabel();}','picked.length<quota','castleTownWaterBlocked(next,root.userData.townOrigin)'])assert.ok(viewer.includes(s),s);

const townRequested=vm.runInNewContext(between('function castleTownRequested','function castleLaunchNotice')+';castleTownRequested');
const launchParams=(from,stage)=>({get:k=>k==='from'?from:stage});
for(const stage of ['royal-castle','castle-grand-hall-v1',null])assert.ok(townRequested(launchParams('action',stage)));
assert.ok(!townRequested(launchParams('action','tiles')));assert.ok(!townRequested(launchParams(null,'royal-castle')));
for(const s of ['await load(a.url,"intact",{royalTown:true})','options.royalTown||castleTownRequested','城下町の組み立て未完了','if(!ok)return','if(!walking)$("explore").click()','menuToggle.click();castleLaunchNotice("")','城下町の読込失敗：','指定されたステージが登録されていません'])assert.ok(viewer.includes(s),s);
assert.ok(studio.includes('stage.value==="tiles"?"tiles":"royal-castle"'));

const royalQuota=vm.runInNewContext(between('const castleRoyalPatrolQuotas=','function castleTownWaterBlocked')+';({castleRoyalPatrolQuotas,castleRoyalPatrolQuota})');
assert.equal(Object.values(royalQuota.castleRoyalPatrolQuotas).reduce((a,b)=>a+b,0),50);
for(const [floor,n] of [['城下町',12],['1F',8],['2F',6],['3F',5],['4F',5],['5F',4],['6F',4],['B1',3],['B2',3],['Roof',0]])assert.equal(royalQuota.castleRoyalPatrolQuota(floor),n);
for(const s of ['root.userData.royalTown&&!castleRoyalPatrolQuota(f.userData.floor_label)','quota=root.userData.royalTown?castleRoyalPatrolQuota(f.userData.floor_label)','window.castlePatrolAudit={planned:50','attachRadius2=royal?24*24:729','retainRadius2=royal?28*28:900','if(seen||!root?.userData.royalTown','if(u.state==="search")return false;u.state="search"'])assert.ok(viewer.includes(s),s);

const deployedTown=vm.runInNewContext(between('function castleTownPlan','async function castleComposeRoyalTown')+';({castleRegisteredModel,castleRequiredTownIds})');
// Actual path layout from Pages artifact listing of successful run 49535787642.
const deployedPaths=["barrel-review/materials/material-review.glb","bridge-review/materials/material-review.glb","bush-review/materials/material-review.glb","castle-design-1/materials/material-review.glb","castle-design-2/materials/material-review.glb","castle-design-3/materials/material-review.glb","castle-grand-hall-v1/materials/material-review.glb","castle-review/materials/material-review.glb","castle-variant-large/materials/material-review.glb","church-design-1/materials/material-review.glb","church-design-2/materials/material-review.glb","church-design-3/materials/material-review.glb","church-review/materials/material-review.glb","church-variant-large/materials/material-review.glb","crate-review/materials/material-review.glb","garden-tile-grass/materials/material-review.glb","garden-tile-gravel/materials/material-review.glb","garden-tile-soil/materials/material-review.glb","garden-tile-stone/materials/material-review.glb","garden-tile-water/materials/material-review.glb","house-design-1/materials/material-review.glb","house-design-2/materials/material-review.glb","house-design-3/materials/material-review.glb","house-design-4/materials/material-review.glb","house-design-5/materials/material-review.glb","house-review/materials/material-review.glb","house-variant-large/materials/material-review.glb","inn-design-1/materials/material-review.glb","inn-design-2/materials/material-review.glb","inn-design-3/materials/material-review.glb","inn-review/materials/material-review.glb","inn-variant-large/materials/material-review.glb","item_shop-design-1/materials/material-review.glb","item_shop-design-2/materials/material-review.glb","item_shop-design-3/materials/material-review.glb","item_shop-review/materials/material-review.glb","item_shop-variant-large/materials/material-review.glb","manor-design-1/materials/material-review.glb","manor-design-2/materials/material-review.glb","manor-design-3/materials/material-review.glb","manor-review/materials/material-review.glb","manor-variant-large/materials/material-review.glb","road-review/materials/material-review.glb","rock-review/materials/material-review.glb","tile-cliff/materials/material-review.glb","tile-corner/materials/material-review.glb","tile-cross/materials/material-review.glb","tile-grass/materials/material-review.glb","tile-hill/materials/material-review.glb","tile-junction/materials/material-review.glb","tile-river/materials/material-review.glb","tile-riverbank/materials/material-review.glb","tile-slope/materials/material-review.glb","tile-soil/materials/material-review.glb","tile-straight/materials/material-review.glb","tree-review/materials/material-review.glb","weapon_shop-design-1/materials/material-review.glb","weapon_shop-design-2/materials/material-review.glb","weapon_shop-design-3/materials/material-review.glb","weapon_shop-review/materials/material-review.glb","weapon_shop-variant-large/materials/material-review.glb"];
const deployedEntries=deployedPaths.map(path=>({id:path,name:path.split('/')[0],url:'https://example.invalid/stage-output/'+path}));
assert.equal(deployedTown.castleRequiredTownIds().length,17);
for(const id of deployedTown.castleRequiredTownIds()){
 const entry=deployedTown.castleRegisteredModel(deployedEntries,id);
 assert.ok(entry,id);assert.equal(entry.id,id+'/materials/material-review.glb');
}
assert.equal(deployedTown.castleRegisteredModel([{id:'castle-grand-hall-v10/materials/material-review.glb'}],'castle-grand-hall-v1'),undefined);
assert.equal(deployedTown.castleRegisteredModel([{id:'castle-grand-hall-v1',url:'castle-grand-hall-v1/preview.glb'},...deployedEntries],'castle-grand-hall-v1').id,'castle-grand-hall-v1/materials/material-review.glb');
assert.equal(deployedTown.castleRegisteredModel([{id:'tile-river',url:'river.glb'}],'tile-river').url,'river.glb');
assert.equal(deployedTown.castleRegisteredModel([{id:'unknown',url:'https://example.invalid/tile-river/materials/material-review.glb?v=2'}],'tile-river').id,'unknown');
for(const marker of ['castleRequiredTownIds().filter(id=>!castleRegisteredModel(entries,id))','missing=ids.filter(id=>!castleRegisteredModel(entries,id))','const a=castleRegisteredModel(entries,id),g=await loader.loadAsync(a.url)','const a=castleRegisteredModel(entries,"castle-grand-hall-v1")'])assert.ok(viewer.includes(marker),marker);

const exteriorShell=vm.runInNewContext(between('function castleShellMesh','function castleShellVisible')+';castleShellMesh');
for(const name of ['stone_outer_wall','stone_north_wall','stone_tower_wall','roof_tower_spire','stone_facade_capital'])assert.ok(exteriorShell(name,{floor:7,exterior:true}),name);
for(const name of ['wood_table_top','wood_chair','stone_room_wall','metal_clock_hand'])assert.ok(!exteriorShell(name,{floor:7,exterior:true}),name);
assert.ok(!exteriorShell('stone_outer_wall',{floor:0,exterior:true}));
assert.ok(exteriorShell('wall_south_town_1',{floor:2,exterior:false},true));
const stepRules=vm.runInNewContext(between('function castleStepHeight','function walkTick')+';({castleStepHeight,castleWalkGround})');
assert.ok(stepRules.castleStepHeight(0,.17));assert.ok(stepRules.castleStepHeight(4.7,4.99));assert.ok(!stepRules.castleStepHeight(0,.5));assert.ok(!stepRules.castleStepHeight(1,.83));
for(const name of ['stone_stair_step','wood_lift_platform','stone_garden_walk','stone_balcony_floor','town_bridge_deck_1','stone_floor'])assert.ok(stepRules.castleWalkGround({name}),name);
for(const name of ['stone_room_wall','stone_landing_guard','wood_stair_rail','stone_ceiling'])assert.ok(!stepRules.castleWalkGround({name}),name);
for(const marker of ['if(castleShellVisible(o,meta))return true','if(castleShellVisible(o,meta))return false','castleBatchPass={index:0}','n<(walking?8:24)','if(castleBatchedSources.has(o))continue','rise=castleStepHeight(feet.y,support?.point.y)','h+rise','if(rise>0&&next.distanceToSquared(feet)>.000001)','ray.ray.intersectsBox(box)','castlePortalNearby)||castleFarView'])assert.ok(viewer.includes(marker),marker);

for(const marker of ['o.userData.visual_detail>=2&&band>0','Math.max(o.userData.visual_detail??0,castleLodDetail(o.name))','!!o.userData.architecture_shell','(?:castle|shared)_surface_roof'])assert.ok(viewer.includes(marker),marker);

// Open roof gallery fixtures have no perimeter wall; repair retained GLBs and future exports.
assert.ok(generator.includes('# Recessed gallery decoration on solid perimeter wall spans, clear of doorways.\nfor f in s["floors"]:\n    z=f["z"]\n    if z<0 or z==roof_z:continue'));
const roofGalleryOrphan=vm.runInNewContext(between('function castleRoofGalleryOrphan','function castleRemoveRoofGallery')+';castleRoofGalleryOrphan');
for(const name of ['wood_gallery_picture_back','metal_gallery_frame.001','painting_gallery_landscape','stone_gallery_display_shelf','ceramic_gallery_vase']){
 const node={name,isMesh:true,userData:{},parent:{userData:{floor_label:'Roof',floor_elevation:27}}};
 assert.ok(roofGalleryOrphan(node),name);node.parent.userData={floor_label:'6F',floor_elevation:22};assert.ok(!roofGalleryOrphan(node),name);
}
assert.ok(!roofGalleryOrphan({name:'metal_roof_guard',isMesh:true,userData:{},parent:{userData:{floor_label:'Roof'}}}));
assert.ok(viewer.includes('root=g.scene;castleRemoveRoofGallery(root);'));
// Manual camera selection and lock-off survive combat state changes.
const viewRule=between('function castleViewIsThird','function castleLockWanted');
for(const [thirdPerson,castleViewManual,combat,expected] of [[true,true,false,true],[true,true,true,true],[false,true,true,false],[false,false,true,true],[false,false,false,false]]){
 assert.equal(vm.runInNewContext(viewRule+';castleViewIsThird()', {thirdPerson,castleViewManual,castleCombatActive:()=>combat}),expected);
}
const lockRule=between('function castleLockWanted','const chaseRay');
for(const [castleLockOff,valid,expected] of [[true,true,false],[false,true,true],[false,false,false]])assert.equal(vm.runInNewContext(lockRule+';castleLockWanted()', {castleLockOff,castleLock:{},validCastleLock:()=>valid}),expected);
for(const marker of ['thirdPerson=!castleViewIsThird();castleViewManual=true','castleLockOff=true;castleLock=null','castleLock=!castleLockOff&&validCastleLock(targetUnit)','castleSwordDrawn,castleLockWanted()','castleMoveYaw=Math.atan2','if(!castleLockOff)if(!validCastleLock(castleLock))castleLock=null','castleFxLaunch(c,from,to,now)','castleFxRing(feet,t,1.1','castleClearSpellFx()'])assert.ok(viewer.includes(marker),marker);

// Spell target selection must not silently enable target lock or overwrite the current lock.
const spellStart=between('function castleStartSpell','function castleTickSpell');
assert.ok(!/castleLock\s*=\s*target\b/.test(spellStart));
assert.ok(spellStart.includes('if(target&&validCastleLock(castleLock))'));
// 1v1 spell rendering is copied verbatim, not the former simplified castle renderer.
for(const marker of ['const castleDuelFx=','const n=Math.min(count,128-particles.length)','new T.OctahedronGeometry(.15)','new T.TorusGeometry(.19,.016,5,20)','new T.ConeGeometry(.13,.58,8)','shard.scale.set(.48,.65,2.4)','flame.scale.setScalar(1-i*.10)','arc.rotation.set(i*.9,i*.7,i*.4)','q.t.element===\'wind\'?8:3','q.sparkAt=.065','burst(from,false)','if(!c.fxShot?.done)return','q.target.done=true','sparkPool.push(e.o)','Math.max(impact[0],t.radiusXZ)'])assert.ok(viewer.includes(marker),marker);
assert.ok(!viewer.includes('function castleSpellEffect('));
