import assert from 'node:assert/strict';
// Load Rapier after installing error handlers so module initialization failures are readable.
import {createPhysics} from './physics-core.mjs';
import {chooseSound,ASSET_IDS,createAudio} from './audio-router.mjs';
import fs from 'node:fs';
// Prevent Rapier's minified one-line bundle from hiding the actual CI failure.
Error.stackTraceLimit=4;
process.on('uncaughtException',error=>{console.error('RAPIER_TEST_UNCAUGHT:',error?.message, String(error?.stack||'').split('\n').slice(0,5).map(line=>line.slice(0,300)).join('\n'));process.exitCode=1;});
process.on('unhandledRejection',error=>{console.error('RAPIER_TEST_REJECTION:',error?.message||String(error));process.exitCode=1;});
let R;
try {
  // Rapier 0.17.3 publishes a CommonJS entry with a .js suffix under an ESM
  // package. Bundle it as CJS before loading, rather than importing that .js
  // file directly (Node 22 otherwise throws "exports is not defined").
  const {build} = await import('esbuild');
  const {mkdtemp,rm} = await import('node:fs/promises');
  const {tmpdir} = await import('node:os');
  const {join} = await import('node:path');
  const {createRequire} = await import('node:module');
  const tmp = await mkdtemp(join(tmpdir(),'dev2-rapier-'));
  try {
    const outfile = join(tmp,'rapier.cjs');
    await build({entryPoints:[import.meta.resolve('@dimforge/rapier3d-compat').replace(/^file:\/\//,'')],bundle:true,platform:'node',format:'cjs',outfile,logLevel:'silent'});
    R = createRequire(import.meta.url)(outfile);
    await R.init();
  } finally { await rm(tmp,{recursive:true,force:true}); }
} catch(error) {
  console.error('RAPIER_IMPORT_OR_INIT_FAILED:',error?.message||String(error));
  process.exit(1);
}
const p=(id,x)=>({id,center:{x,y:.25,z:0},half:{x:.2,y:.25,z:.2},massKg:3,materialId:'WOOD_DARK_OAK'});
let events=[];let sim=createPhysics(R,{parts:[p('left',-.21),p('right',.21)],onEvent:e=>events.push(e)});
for(let i=0;i<60;i++)sim.step();let y=sim.main.translation().y;
assert(sim.action('lift'));for(let i=0;i<5;i++)sim.step();assert(sim.main.translation().y>y+.8);
assert(sim.action('drop'));for(let i=0;i<130;i++)sim.step();assert(Math.abs(sim.main.translation().y-y)<.15);assert(events.some(e=>e.eventId==='impact'&&e.energyJ>0));
assert(sim.action('drag'));const x=sim.main.translation().x;for(let i=0;i<90;i++)sim.step();assert(sim.main.translation().x>x+.12);assert(events.some(e=>e.eventId==='drag_loop'));sim.action('drag');
assert(sim.action('break',{partId:'right'}));assert.equal(sim.pieces.size,1);assert.equal(sim.colliders.size,1);assert(sim.action('collapse'));assert.equal(sim.pieces.size,2);sim.dispose();
events=[];sim=createPhysics(R,{parts:[p('left',0)],onEvent:e=>events.push(e)});assert(sim.action('burn'));for(let i=0;i<500;i++)sim.step();assert.equal(sim.pieces.size,1);assert(events.some(e=>e.eventId==='burn_collapse'));sim.dispose();
// Detached ASSY parts must become gravity-driven bodies with their own mass.
events=[];sim=createPhysics(R,{parts:[p('rubber',0),p('support',.45)],onEvent:e=>events.push(e)});
assert(sim.action('lift'));
for(let i=0;i<3;i++)sim.step();
assert(sim.action('break',{partId:'rubber'}));
const loose=sim.pieces.get('rubber').body;
assert(loose.isDynamic(),'detached part must be a dynamic rigid body');
assert(loose.mass()>0,'detached part must retain positive physical mass');
const initialY=loose.translation().y;
for(let i=0;i<30;i++)sim.step();
assert(loose.translation().y<initialY-.05,'detached rubber part must fall under gravity');
assert(events.some(e=>e.eventId==='part_break'&&e.partId==='rubber'));
sim.dispose();
assert.equal(chooseSound({eventId:'impact',materialId:'WOOD_DARK_OAK',energyJ:20}),'kenney_impact_impactWood_heavy_000');
const audioRoot=process.argv[2];if(audioRoot){const m=JSON.parse(fs.readFileSync(audioRoot+'/assets/audio-assets.json')); for(const id of ASSET_IDS){assert(m[id]?.licenseVerified&&m[id].redistributionAllowed);assert(fs.statSync(audioRoot+'/'+m[id].url).size>0)}}
console.log('RAPIER lift/drop/ground impact/drag/detach/collapse/burn + audio routing PASS');
