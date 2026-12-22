import assert from 'node:assert/strict';
import R from '@dimforge/rapier3d-compat/rapier.es.js';
import {createPhysics} from './physics-core.mjs';
import {chooseSound,ASSET_IDS,createAudio} from './audio-router.mjs';
import fs from 'node:fs';
await R.init();
const p=(id,x)=>({id,center:{x,y:.25,z:0},half:{x:.2,y:.25,z:.2},massKg:3,materialId:'WOOD_DARK_OAK'});
let events=[];let sim=createPhysics(R,{parts:[p('left',-.21),p('right',.21)],onEvent:e=>events.push(e)});
for(let i=0;i<60;i++)sim.step();let y=sim.main.translation().y;
assert(sim.action('lift'));for(let i=0;i<5;i++)sim.step();assert(sim.main.translation().y>y+.8);
assert(sim.action('drop'));for(let i=0;i<130;i++)sim.step();assert(Math.abs(sim.main.translation().y-y)<.15);assert(events.some(e=>e.eventId==='impact'&&e.energyJ>0));
assert(sim.action('drag'));const x=sim.main.translation().x;for(let i=0;i<90;i++)sim.step();assert(sim.main.translation().x>x+.12);assert(events.some(e=>e.eventId==='drag_loop'));sim.action('drag');
assert(sim.action('break',{partId:'right'}));assert.equal(sim.pieces.size,1);assert.equal(sim.colliders.size,1);assert(sim.action('collapse'));assert.equal(sim.pieces.size,2);sim.dispose();
events=[];sim=createPhysics(R,{parts:[p('left',0)],onEvent:e=>events.push(e)});assert(sim.action('burn'));for(let i=0;i<500;i++)sim.step();assert.equal(sim.pieces.size,1);assert(events.some(e=>e.eventId==='burn_collapse'));sim.dispose();
assert.equal(chooseSound({eventId:'impact',materialId:'WOOD_DARK_OAK',energyJ:20}),'kenney_impact_impactWood_heavy_000');
const audioRoot=process.argv[2];if(audioRoot){const m=JSON.parse(fs.readFileSync(audioRoot+'/assets/audio-assets.json')); for(const id of ASSET_IDS){assert(m[id]?.licenseVerified&&m[id].redistributionAllowed);assert(fs.statSync(audioRoot+'/'+m[id].url).size>0)}}
console.log('RAPIER lift/drop/ground impact/drag/detach/collapse/burn + audio routing PASS');
