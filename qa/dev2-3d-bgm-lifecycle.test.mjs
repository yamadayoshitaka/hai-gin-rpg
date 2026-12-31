import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
const html=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
test('3D viewer inline module remains parseable after BGM lifecycle edits',()=>{
 const script=html.match(/<script type="module">([\s\S]*?)<\/script>/);
 assert.ok(script,'module script missing');
 const result=spawnSync(process.execPath,['--check','--input-type=module'],{input:script[1],encoding:'utf8'});
 assert.equal(result.status,0,result.stderr);
});
test('3D BGM has cancellation and strict registered path guard',()=>{
 assert.ok(html.includes('audioGeneration'));
 assert.ok(html.includes('audioClosed=true;stopAudio()'));
 assert.ok(html.includes("document.addEventListener('visibilitychange'"));
 assert.ok(html.includes('if(document.hidden){stopAudio()'));
 assert.ok(html.includes('generation!==audioGeneration'));
 assert.ok(html.includes('sound.volume=0.65'));
 assert.ok(html.includes('audioPlay.disabled=true;audioStop.disabled=false'), 'stop must be enabled while loading');
 assert.ok(html.includes("track.src.includes('..')"));
});

test('3D action audio does not repeatedly fetch empty bindings',()=>{
 assert.ok(html.includes('actionAudioUnavailable=false'));
 assert.ok(html.includes('actionAudioClosed||actionAudioUnavailable||actionAudioBridge'));
 assert.ok(html.includes('actionAudioUnavailable=true;return'));
 assert.ok(html.includes('actionAudioBridge?.dispose()'));
});

test('3D viewer wires registered action audio without synthetic gameplay events',()=>{
 assert.ok(html.includes("import {attachRegisteredActionAudio} from '../ui/registered-action-audio-bridge.mjs'"));
 assert.ok(html.includes("window.addEventListener('dev2:action-event',handleRegisteredAction)"));
 assert.ok(html.includes('actionAudioClosed=true;pendingActionEvents.length=0;window.removeEventListener'));
 assert.ok(html.includes('if(actionAudioClosed)return;'));
 assert.ok(!html.includes("canvas.addEventListener('click',()=>window.dispatchEvent"));
});

test('lazy effect catalog load buffers up to eight real actions and drops events on pagehide',()=>{
 assert.ok(html.includes('const pendingActionEvents=[]'));
 assert.ok(html.includes('pendingActionEvents.length<8'));
 assert.ok(html.includes('if(actionAudioPending)return'));
 assert.ok(html.includes('for(const eventDetail of pendingActionEvents)'));
 assert.ok(html.includes('pendingActionEvents.length=0;actionAudioPending=null'));
});

test('3D action effects stop when hidden and stay gated until foreground',()=>{
 assert.ok(html.includes('shouldPlay:()=>!document.hidden'));
 assert.ok(html.includes('pendingActionEvents.length=0;actionAudioBridge?.stopAll()'));
});

test('static 3D sector review renders on demand, not every animation frame while idle',()=>{
 assert.match(html,/function scheduleRender\(\)/);
 assert.match(html,/if\(renderDisposed\|\|renderPending\|\|document.hidden\)return/);
 assert.match(html,/renderer\.setSize\(w,h,false\);scheduleRender\(\)/);
 assert.match(html,/if\(document.hidden\)\{cancelAnimationFrame\(frame\);renderPending=false\}else scheduleRender\(\)/);
 assert.match(html,/renderDisposed=true;cancelAnimationFrame\(frame\)/);
 assert.match(html,/if\(renderDisposed\|\|document.hidden\)return;/);
 assert.match(html,/renderer\.render\(scene,camera\)/);
 assert.match(html,/root\.dataset\.renderFrameCount=String\(renderCount\)/);
 assert.doesNotMatch(html,/function render\(\)\{frame=requestAnimationFrame\(render\)/);
});

test('revision 3D audio master snapshots never mix with deployed master files',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 assert.match(html,/const audioMaster=\(local,path\)=>revision\?load\(rawPath\(path\)\):load\(local\)/);
 assert.match(html,/audioMaster\('\.\/bgm-master\.json','dev2\/objects\/bgm-master\.json'\)/);
 assert.match(html,/audioMaster\('\.\.\/audio\/assets\/audio-assets\.json','dev2\/audio\/assets\/audio-assets\.json'\)/);
 assert.match(html,/audioMaster\('\.\/instance-audio-bindings\.json','dev2\/objects\/instance-audio-bindings\.json'\)/);
});

test('pagehide teardown guard is declared outside try so it remains in scope',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 assert.match(html,/let renderer,frame,scene,renderDisposed=false;\s*try\{/);
 assert.doesNotMatch(html,/let renderPending=false,renderDisposed=false;/);
 assert.match(html,/window.addEventListener\('pagehide',\(\)=>\{\s*renderDisposed=true;cancelAnimationFrame\(frame\)/);
});

test('3D JSON loader never forwards credentials to revision-pinned raw asset host',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 assert.match(html,/const load=async path=>\{const r=await fetch\(path,\{cache:'no-store',credentials:'omit',redirect:'error'\}\)/);
});

test('3D preview guards zero-height Android canvas and disposed resize callbacks',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 assert.match(html,/Math\.max\(1,canvas\.clientWidth\)\/Math\.max\(1,canvas\.clientHeight\)/);
 assert.match(html,/if\(renderDisposed\)return;camera\.aspect=w\/h/);
});

test('3D preview supports two-finger pinch zoom without interpreting pinch as orbit drag',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 assert.match(html,/const activePointers=new Map\(\);let pinchDistance=null/);
 assert.match(html,/activePointers\.size===2/);
 assert.match(html,/orbitRadius\*pinchDistance\/next/);
 assert.match(html,/pointercancel',releasePointer/);
});

test('2D editor warns that unsaved draft is not reflected in canonical 3D',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/\$\('preview'\)\.addEventListener\('click',e=>\{if\(operations\.length/);
 assert.match(html,/未保存の下書きは3Dに反映されません/);
 assert.match(html,/window\.addEventListener\('beforeunload',event=>/);
});

test('Android gesture state is cleared after pointer capture loss or backgrounding',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 assert.match(html,/addEventListener\('lostpointercapture',releasePointer\)/);
 assert.match(html,/if\(document\.hidden\)\{activePointers\.clear\(\);pinchDistance=null;pointer=null\}/);
});

test('2D map shows a marker for sectors with existing registered layer-3 placements',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/const placements=b\?\.surfaceObjectPlacements\|\|\[\]/);
 assert.match(html,/if\(placements\.length\)\{/);
});

test('2D draft updates map and placement list without mutating saved world',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/draftBases=operations\.length\?new Map\(applyOperations\(baseData,registry,sectorData,roads,operations\)/);
 assert.match(html,/operations\.push\(op\);updateDraftBases\(\);refreshDraft\(\);render\(\)/);
 assert.match(html,/s\.index,b=draftBases\.get\(s\.id\)/);
 assert.match(html,/const b=draftBases\.get\(selected\)/);
});

test('2D sector layer-3 markers use actual saved placement coordinates with bounded drawing',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/placements\.slice\(0,24\)/);
 assert.match(html,/p\.x-gx\*sizeX/);
 assert.match(html,/p\.z-gz\*sizeZ/);
 assert.match(html,/placements\.length>24/);
});

test('second map tap selects in-sector local coordinates without saving',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/const repeat=selected===target\.id&&lastSelectedSector===selected/);
 assert.match(html,/\$\('localX'\)\.value=Math\.max\(\.1,Math\.min\(sizeX-\.1/);
 assert.match(html,/\$\('localZ'\)\.value=Math\.max\(\.1,Math\.min\(sizeZ-\.1/);
 assert.match(html,/追加・変更ボタンで下書きに反映します/);
});

test('512px sector detail editor shows registered positions and accepts direct tap coordinates',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/<canvas id="detail" width="512" height="512"/);
 assert.match(html,/function drawDetail\(\)/);
 assert.match(html,/b\.surfaceObjectPlacements\|\|\[\]/);
 assert.match(html,/\$\('detail'\)\.onpointerdown=e=>/);
 assert.match(html,/draw\(\);drawDetail\(\)/);
});

test('2D selected placement remains editable after draft redraw',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/if\(editing&&!placed\.some\(p=>p\.placementId===editing\.placementId\)\)editing=null/);
 assert.match(html,/draw\(\);drawDetail\(\);updateRoadWarning\(\);refreshDraft\(\)/);
 assert.match(html,/selected=e\.target\.value;editing=null/);
});

test('sector detail allows selecting an approved existing object by tapping its marker',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/nearest&&nearest\.d<=12/);
 assert.match(html,/canEdit\(p,objects\.get\(p\.assetId\)\)/);
 assert.match(html,/editing=nearest\.p/);
 assert.match(html,/editing=null;refreshDraft\(\)/);
 assert.match(html,/editing\?\.placementId===p\.placementId/);
});

test('sector detail roads derive from canonical road master and match world-space width',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/for\(const road of roads\.roads\|\|\[\]\)/);
 assert.match(html,/road\.centerline\.map\(p=>/);
 assert.match(html,/road\.widthM\/sx\*512/);
 assert.match(html,/d\.clip\(\)/);
});

test('2D sector placement warns about road overlaps using closest segment and width',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/function roadClearance\(localX,localZ\)/);
 assert.match(html,/Math\.max\(0,Math\.min\(1,/);
 assert.match(html,/road\.widthM\|\|0/);
 assert.match(html,/function updateRoadWarning\(\)/);
 assert.match(html,/id="roadWarning"/);
 assert.match(html,/drawDetail\(\);updateRoadWarning\(\)/);
});

test('revision-pinned 3D BGM media uses the same immutable SHA as its registered master',()=>{
 assert.match(html,/const mediaPath='dev2\/'\+track\.src\.replace/);
 assert.match(html,/revision\?new URL\(rawPath\(mediaPath\)\):new URL/);
 assert.match(html,/source\.origin!=='https:\/\/raw\.githubusercontent\.com'/);
 assert.match(html,/source\.origin!==location\.origin/);
});
