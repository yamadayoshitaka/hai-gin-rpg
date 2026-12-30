import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,statSync,existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve,dirname} from 'node:path';
import {chooseWalkStage} from '../dev2/ui/walk-stage-selector.mjs';
import {createStageBgmResolver,createLocationBgmResolver} from '../dev2/ui/stage-bgm-resolver.mjs';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const html=readFileSync(resolve(root,'dev2/erindor-walk-prototype.html'),'utf8');
const bgm=JSON.parse(readFileSync(resolve(root,'dev2/objects/bgm-master.json'),'utf8'));
const stages=JSON.parse(readFileSync(resolve(root,'dev2/objects/stage-bgm-bindings.json'),'utf8'));
const buildings=JSON.parse(readFileSync(resolve(root,'dev2/objects/building-bgm-bindings.json'),'utf8'));
test('walking BGM is resolved through stage ID and registered BGM ID',()=>{
 assert.match(html,/id="walk-bgm-toggle"/);
 assert.match(html,/walkBgmAudio\.play\(\)/);
 assert.match(html,/walkBgmAudio\.pause\(\)/);
 assert.match(html,/locationBgmSource\(/);
 assert.match(html,/stage-bgm-bindings\.json/);
 assert.match(html,/bgm-master\.json/);
});
test('all stage BGM references resolve to nonempty packaged audio',()=>{
 const tracks=new Map(bgm.tracks.map(t=>[t.id,t.src]));
 assert.equal(stages.stages.length,3);
 for(const stage of stages.stages){
  const src=tracks.get(stage.bgmId);
  assert.ok(src,'unknown BGM ID '+stage.bgmId);
  // Source checkout stores CC0 assets at assets/audio; Pages packages them under dev2/assets/audio.
  const publishedPath=resolve(root,'dev2',src);
  const sourcePath=resolve(root,src.replace(/^\.\/assets\//,'assets/'));
  assert.match(src,/^\.\/assets\/audio\/battle\/[^/]+\.(?:ogg|mp3)$/);
  const path=existsSync(publishedPath)?publishedPath:sourcePath;
  assert.ok(statSync(path).size>1000,stage.id+' audio missing or empty');
 }
});

test('shared resolver maps each registered stage to its exact track',()=>{
 const resolveStage=createStageBgmResolver(bgm,stages);
 const tracks=new Map(bgm.tracks.map(t=>[t.id,t.src]));
 for(const stage of stages.stages)assert.equal(resolveStage(stage.id),tracks.get(stage.bgmId));
 assert.throws(()=>resolveStage('UNREGISTERED_STAGE'),/unregistered stage/);
});
test('shared resolver rejects unknown and duplicate master IDs',()=>{
 assert.throws(()=>createStageBgmResolver(bgm,{stages:[{id:'X',bgmId:'UNKNOWN'}]}),/unregistered BGM/);
 assert.throws(()=>createStageBgmResolver({...bgm,tracks:[...bgm.tracks,bgm.tracks[0]]},stages),/duplicate BGM/);
 assert.throws(()=>createStageBgmResolver(bgm,{...stages,stages:[...stages.stages,stages.stages[0]]}),/duplicate stage/);
});

test('audio load failure resets play state and permits retry',()=>{
 const start=html.indexOf("walkBgmAudio.addEventListener('error'");
 const end=html.indexOf("async function syncWalkBgm",start);
 assert.ok(start>=0&&end>start);
 const handler=html.slice(start,end);
 assert.match(handler,/walkBgmPlaying=false/);
 assert.match(handler,/walkBgmRequest\+\+/);
 assert.match(handler,/updateWalkBgmTelemetry\(\)/);
});

test('failed playback clears cached track so retry reloads its source',()=>{
 const errorStart=html.indexOf("walkBgmAudio.addEventListener('error'");
 const syncStart=html.indexOf('async function syncWalkBgm',errorStart);
 const clickStart=html.indexOf("$('walk-bgm-toggle').addEventListener",syncStart);
 assert.match(html.slice(errorStart,syncStart),/walkBgmTrack=''/);
 assert.match(html.slice(syncStart,clickStart),/walkBgmTrack=''/);
 assert.match(html.slice(syncStart,clickStart),/source!==activeWalkBgmSource/);
});

test('walking stage selection handles winter, coast and field',()=>{
 assert.equal(chooseWalkStage({season:'winter',weather:'clear',surfaceId:'GRASS'}),'ERINDOR_SNOW');
 assert.equal(chooseWalkStage({season:'summer',weather:'snow',surfaceId:'GRASS'}),'ERINDOR_SNOW');
 assert.equal(chooseWalkStage({season:'summer',weather:'clear',surfaceId:'BEACH_SAND'}),'ERINDOR_COAST');
 assert.equal(chooseWalkStage({season:'summer',weather:'clear',surfaceId:'GRASS'}),'ERINDOR_FIELD');
});
test('explicit registered stage selection takes precedence over weather',()=>{
 const stage=chooseWalkStage({stageId:'ERINDOR_COAST',season:'winter',weather:'snow'});
 assert.equal(stage,'ERINDOR_COAST');
 assert.ok(createStageBgmResolver(bgm,stages)(stage));
});

test('walking viewer accepts only registered explicit stage IDs',()=>{
 assert.match(html,/new URLSearchParams\(location\.search\)\.get\('stageId'\)/);
 assert.match(html,/if\(requestedWalkStageId\)stageBgmSource\(requestedWalkStageId\)/);
 assert.match(html,/stageId:activeWalkStageId/);
 for(const stage of stages.stages)assert.ok(createStageBgmResolver(bgm,stages)(stage.id));
 assert.throws(()=>createStageBgmResolver(bgm,stages)('UNKNOWN_STAGE'),/unregistered stage/);
});

test('registered building overrides stage BGM; unregistered building falls back',()=>{
 const stageSource=createStageBgmResolver(bgm,stages);
 const source=createLocationBgmResolver(bgm,stages,{buildings:[{id:'TEST_BUILDING',bgmId:'BGM_SNOW'}]});
 assert.equal(source({stageId:'ERINDOR_FIELD',buildingId:'TEST_BUILDING'}),stageSource('ERINDOR_SNOW'));
 assert.equal(source({stageId:'ERINDOR_FIELD',buildingId:'NOT_REGISTERED'}),stageSource('ERINDOR_FIELD'));
 assert.equal(source({stageId:'ERINDOR_FIELD'}),stageSource('ERINDOR_FIELD'));
 assert.throws(()=>source({stageId:'UNKNOWN',buildingId:'TEST_BUILDING'}),/unregistered stage/);
});
test('building BGM override rejects duplicate and unregistered IDs',()=>{
 assert.throws(()=>createLocationBgmResolver(bgm,stages,{buildings:[{id:'B',bgmId:'UNKNOWN'}]}),/unregistered building BGM/);
 assert.throws(()=>createLocationBgmResolver(bgm,stages,{buildings:[{id:'B',bgmId:'BGM_FIELD'},{id:'B',bgmId:'BGM_SNOW'}]}),/duplicate building/);
 assert.throws(()=>createLocationBgmResolver(bgm,stages,{buildings:{}}),/invalid building BGM registry/);
});

test('walking viewer loads registered building BGM master and rejects unknown IDs',()=>{
 assert.match(html,/building-bgm-bindings\.json/);
 assert.match(html,/requestedWalkBuildingId/);
 assert.match(html,/Unregistered building/);
 assert.equal(buildings.buildings.length,0);
 const locationSource=createLocationBgmResolver(bgm,stages,buildings);
 assert.equal(locationSource({stageId:'ERINDOR_FIELD'}),createStageBgmResolver(bgm,stages)('ERINDOR_FIELD'));
});

test('building enter and exit events trigger registered BGM source refresh',()=>{
 assert.match(html,/sr:walk-building-change/);
 assert.match(html,/function setWalkBuildingBgm\(buildingId=null\)/);
 assert.match(html,/activeWalkBuildingId=buildingId/);
 assert.match(html,/buildingId:activeWalkBuildingId/);
 assert.match(html,/walkBgmTrack=''/);
 assert.match(html,/if\(walkBgmPlaying\)void syncWalkBgm\(walkBgmLastX,walkBgmLastZ\)/);
});

test('BGM source identity prevents repeated playback and reloads on building change',()=>{
 const start=html.indexOf('async function syncWalkBgm');
 const end=html.indexOf("$('walk-bgm-toggle').addEventListener",start);
 const sync=html.slice(start,end);
 assert.match(sync,/source=locationBgmSource/);
 assert.match(sync,/source===activeWalkBgmSource/);
 assert.match(sync,/!walkBgmAudio\.paused\)\{/);
 assert.match(sync,/if\(source!==activeWalkBgmSource\)/);
 assert.match(sync,/walkBgmAudio\.src=source/);
});

test('runtime stage-change event validates registry and switches BGM',()=>{
 assert.match(html,/sr:walk-stage-change/);
 assert.match(html,/function setWalkStageBgm\(stageId=null\)/);
 assert.match(html,/if\(stageId!==null\)stageBgmSource\(stageId\)/);
 assert.match(html,/activeWalkStageId=stageId/);
 assert.match(html,/stageId:activeWalkStageId/);
});

test('stage transitions clear stale building audio context',()=>{
 const stageHandler=html.slice(html.indexOf('function setWalkStageBgm'),html.indexOf("window.addEventListener('sr:walk-stage-change'"));
 assert.match(stageHandler,/activeWalkBuildingId=null/);
 assert.match(stageHandler,/if\(walkBgmPlaying\)void syncWalkBgm/);
});

test('BGM telemetry identifies stage, building and resolved source for runtime QA',()=>{
 assert.match(html,/walkBgmTelemetry\.bgmStage=activeWalkStageId\|\|'auto'/);
 assert.match(html,/walkBgmTelemetry\.bgmBuilding=activeWalkBuildingId\|\|'none'/);
 assert.match(html,/walkBgmTelemetry\.bgmSource=activeWalkBgmSource\|\|'none'/);
});

test('switching audio source pauses prior stream before loading new source',()=>{
 const start=html.indexOf('async function syncWalkBgm');
 const end=html.indexOf("$('walk-bgm-toggle').addEventListener",start);
 const sync=html.slice(start,end);
 assert.match(sync,/if\(source!==activeWalkBgmSource\)\{[\s\S]*?walkBgmAudio\.pause\(\);[\s\S]*?walkBgmAudio\.src=source;walkBgmAudio\.load\(\)/);
 assert.match(html,/walkBgmAudio\.addEventListener\('ended',updateWalkBgmTelemetry\)/);
});

test('background visibility suspends BGM without losing user playback intent',()=>{
 assert.match(html,/document\.hidden\?'suspended'/);
 const start=html.indexOf("document.addEventListener('visibilitychange'");
 const end=html.indexOf('\n});',start)+4;
 const handler=html.slice(start,end);
 assert.match(handler,/walkBgmRequest\+\+/);
 assert.match(handler,/walkBgmAudio\.pause\(\)/);
 assert.match(handler,/updateWalkBgmTelemetry\(\)/);
 assert.match(handler,/else if\(walkBgmPlaying\)void syncWalkBgm/);
});

test('BGM telemetry distinguishes requested from resolved stage and clears stale errors',()=>{
 assert.match(html,/walkBgmTelemetry\.bgmResolvedStage=walkBgmTrack\|\|'none'/);
 const stage=html.slice(html.indexOf('function setWalkStageBgm'),html.indexOf("window.addEventListener('sr:walk-stage-change'"));
 const building=html.slice(html.indexOf('function setWalkBuildingBgm'),html.indexOf("window.addEventListener('sr:walk-building-change'"));
 assert.match(stage,/delete walkBgmTelemetry\.bgmError/);
 assert.match(building,/delete walkBgmTelemetry\.bgmError/);
});
