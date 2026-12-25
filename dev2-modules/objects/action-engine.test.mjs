import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createActionEngine} from './action-engine.mjs';
import {createActionMotionAdapter,createMotionActionEngine} from './action-motion-adapter.mjs';
import {actionGuards} from './action-guards.mjs';
import {resolveActionTarget} from './action-targets.mjs';
import {createActionStateStore} from './action-state.mjs';
import {createActionPhysicsAdapter} from './action-physics-adapter.mjs';
const load=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const master=load('./action-master.json'),rules=load('./action-rules.json');
// Isolated fixtures exercise the action engine without reviving retired furniture assets.
const bindings={bindings:[{actionId:'inspect',target:{kind:'assembly',assemblyId:'FIXTURE_ASSEMBLY'}},{actionId:'inspect',target:{kind:'part',partId:'front-leg'}}]};
const design={parts:[{id:'front-leg'}]};
test('master references and guards exist',()=>{
 assert.equal(new Set(master.actions.map(a=>a.id)).size,master.actions.length);
 for(const a of master.actions){
  // UI commands are dispatched by the shared screen-action router, not the physical action engine.
  if(a.category==='map_editor'){assert.match(a.id,/^map_editor_[a-z0-9_]+$/);continue;}
  assert.ok(rules.rules[a.id],a.id);
  for(const g of rules.rules[a.id].guards)assert.equal(typeof actionGuards[g],'function');
 }
 for(const b of bindings.bindings){assert.ok(master.actions.some(a=>a.id===b.actionId));if(b.target.kind==='part')assert.ok(design.parts.some(p=>p.id===b.target.partId));}
});
const root={instanceId:'i',assemblyId:'FIXTURE_ASSEMBLY',parts:[{partId:'front-leg',instanceId:'l'},{partId:'front-leg',instanceId:'r'}]};
test('ambiguous part rejected',()=>assert.equal(resolveActionTarget({kind:'part',partId:'front-leg'},{instanceId:'i',objectInstance:root}),null));
test('specific part resolved',()=>assert.equal(resolveActionTarget({kind:'part',partId:'front-leg'},{instanceId:'i',objectInstance:root,partInstanceId:'r'}).instanceId,'r'));
test('unknown weight denied',()=>assert.equal(actionGuards.actorCanLiftMass({actor:{liftCapacityKg:20},target:{}}),false));
test('state revisions and failure protection',()=>{const s=createActionStateStore();s.register('i',{held:false});assert.equal(s.commit('i',0,{ok:false}).ok,false);assert.equal(s.commit('i',0,{ok:true,statePatch:{held:true}}).ok,true);assert.equal(s.commit('i',0,{ok:true,statePatch:{held:false}}).ok,false);assert.equal(s.read('i').state.held,true);});
test('missing physics fails closed',async()=>{const e=createActionEngine({master,rules,guards:actionGuards,resolveTarget:resolveActionTarget,execute:createActionPhysicsAdapter(null)});const b=bindings.bindings.find(x=>x.actionId==='inspect');assert.equal((await e.run(b,{instanceId:'i',objectInstance:root})).reason,'physicsNotConnected');});


test('combat motion uses separate registered preview adapter and fails closed for gameplay',async()=>{let played=null;const engine=createActionEngine({master,rules,guards:actionGuards,resolveTarget:resolveActionTarget,execute:createActionMotionAdapter(c=>{played=c;return true})});const binding={actionId:'slash_down',clip:'slash_down',target:{kind:'assembly',assemblyId:'PERSON_STRATEGIST_002'}};const context={instanceId:'p',objectInstance:{instanceId:'p',assemblyId:'PERSON_STRATEGIST_002',domain:'person'},previewMode:true,requestedClip:'slash_down',registeredClips:['slash_down']};assert.equal((await engine.run(binding,context)).ok,true);assert.equal(played,'slash_down');assert.equal((await engine.run(binding,{...context,previewMode:false})).ok,false);assert.equal((await engine.run(binding,{...context,registeredClips:[]})).ok,false);assert.equal((await engine.run({...binding,clip:'thrust'},context)).ok,false);});

// Existing REG04 runtime adapter must remain available alongside person preview.
test('existing motion/physics/state bridge remains compatible',async()=>{let committed=0;const e=createMotionActionEngine({master,rules,resolveTarget:()=>({path:[],instanceId:'i'}),resolveMotion:()=>({kind:'none'}),playMotion:async()=>({ok:true}),executePhysical:async()=>({ok:true}),commitState:async()=>{committed++;return {ok:true}}});assert.equal((await e.run({actionId:'inspect',target:{kind:'assembly',assemblyId:'A'}},{instanceId:'i'})).ok,true);assert.equal(committed,1);});


test('person action sound bindings reference only registered action and licensed sound identifiers',()=>{
 const bindings=load('./action-sound-bindings.json');
 const known=new Set(master.actions.map(a=>a.id));
 const available=new Set(['kenney_impact_footstep_concrete_000','kenney_impact_impactMetal_medium_000','kenney_impact_impactSoft_medium_000','kenney_rpg_metalLatch']);
 for(const [id,binding] of Object.entries(bindings.actions)){assert.ok(known.has(id),id);assert.ok(available.has(binding.soundId),id);assert.ok(['start','impact','foot_contact'].includes(binding.event));}
});
