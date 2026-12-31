import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=p=>JSON.parse(readFileSync(new URL('../'+p,import.meta.url),'utf8'));
const html=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
test('800-sector canonical three-layer base references registered assets',()=>{
 const bases=read('dev2/erindor-natural-base-placements.json').basePlacements;
 const sectors=read('dev2/erindor-800-sectors.json').sectors;
 const ids=new Set(read('dev2/objects/registry.json').items.map(o=>o.id));
 assert.equal(bases.length,800);
 assert.equal(sectors.length,800);
 assert.equal(new Set(bases.map(b=>b.sectorId)).size,800);
 for(const b of bases){
  assert.ok(ids.has(b.baseDefinitionId),b.sectorId+' missing base '+b.baseDefinitionId);
  for(const face of Object.values(b.faces||{}))for(const mat of face.materials||[])assert.ok(ids.has(mat.assetId),b.sectorId+' missing material '+mat.assetId);
  for(const item of b.surfaceObjectPlacements||[])assert.ok(ids.has(item.assetId),b.sectorId+' missing object '+item.assetId);
  assert.deepEqual(b.layerStack.map(x=>x.layer),[1,2,3]);
 }
 assert.deepEqual(new Set(bases.map(b=>b.sectorId)),new Set(sectors.map(s=>s.id)));
});
test('menu opens inventory; old walker not in primary navigation',()=>{
 const menu=html('dev2/index.html'),inventory=html('dev2/objects/registry.html');
 assert.match(menu,/objects\/registry\.html/);
 assert.doesNotMatch(menu,/href="\.\/erindor-walk-prototype\.html"/);
 assert.match(inventory,/base-placement-2d\.html/);
 assert.match(html('dev2/objects/base-placement-2d.html'),/erindor-natural-base-placements\.json/);
 assert.match(html('dev2/objects/base-3d.html'),/erindor-natural-base-placements\.json/);
});
test('audio preview resolves real registered CC0 source paths',()=>{
 const manifest=read('dev2/audio/assets/audio-assets.json');
 const all=Object.values(manifest).filter(v=>v.licenseVerified&&v.commercialUse&&v.category==='effect');
 assert.ok(all.length>0,'CC0 SFX required');
 for(const sound of all){
  assert.match(sound.url,/^assets\/[\w.-]+\.ogg$/);
  assert.doesNotThrow(()=>readFileSync(new URL('../dev2/audio/'+sound.url,import.meta.url)));
 }
});
test('base editor refuses provisional or unapproved placement candidates',()=>{
 const editor=html('dev2/objects/base-placement-2d.html');
 assert.match(editor,/o\.approved===true&&o\.photorealApproved===true/);
 assert.doesNotMatch(editor,/o\.placementReady===true&&o\.temporaryApproval===true/);
 assert.match(editor,/select\.disabled=true/);
 assert.match(editor,/正式合格済み素材なし/);
});

test('2D editor warns before discarding unsaved operations and clears guard after verified save',()=>{
 const editor=html('dev2/objects/base-placement-2d.html');
 assert.match(editor,/addEventListener\('beforeunload',event=>\{/);
 assert.match(editor,/if\(!operations\.length\|\|saving\)return;/);
 assert.match(editor,/event\.preventDefault\(\)/);
 assert.match(editor,/operations\.length=0;saving=false;refreshDraft\(\);\s*\/\/ Successful atomic save/);
 assert.match(editor,/previewUrl\.searchParams\.set\('revision',result\.revision\)/);
 assert.match(editor,/location\.assign\(previewUrl\.href\)/);
});

test('2D save verifies canonical world and 3D index at immutable commit after branch update',()=>{
 const source=readFileSync(new URL('../dev2/objects/base-save-transaction.mjs',import.meta.url),'utf8');
 assert.match(source,/api\('\/contents\/'\+WORLD_PATH\+'\?ref='\+created\.sha\)/);
 assert.match(source,/api\('\/contents\/'\+INDEX_PATH\+'\?ref='\+created\.sha\)/);
 assert.match(source,/savedWorld\.sha!==worldBlob\|\|savedIndex\.sha!==indexBlob/);
 assert.match(source,/finalHead!==created\.sha/);
});

test('layer-3 renderer validates scale, rotation and slope before instance generation',()=>{
 const source=html('dev2/objects/base-sector-runtime.mjs');
 assert.match(source,/Number\.isFinite\(baseScale\)/);
 assert.match(source,/Number\.isFinite\(rotationY\)/);
 assert.match(source,/Number\.isFinite\(slopeLimit\)/);
 assert.match(source,/slopeLimit<0\|\|slopeLimit>90/);
 assert.match(source,/walkableMaxSlopeDeg:slopeLimit/);
});

test('layer-3 renderer rejects partial or non-finite explicit anchor coordinates',()=>{
 const source=html('dev2/objects/base-sector-runtime.mjs');
 assert.match(source,/const hasX=explicitX!=null,hasZ=explicitZ!=null/);
 assert.match(source,/hasX!==hasZ/);
 assert.match(source,/Number\.isFinite\(Number\(explicitX\)\)/);
 assert.match(source,/Number\.isFinite\(Number\(explicitZ\)\)/);
 assert.match(source,/第3層配置アンカー座標不正/);
});

test('registered sector BGM media files exist and retain commercial redistribution approval',()=>{
 const master=read('dev2/objects/bgm-master.json');
 assert.ok(Array.isArray(master.tracks)&&master.tracks.length>0,'registered BGM tracks required');
 const ids=new Set();
 for(const track of master.tracks){
  assert.ok(track.id&&!ids.has(track.id),'duplicate or missing BGM id');ids.add(track.id);
  assert.equal(track.licenseVerified,true,track.id);
  assert.equal(track.commercialUse,true,track.id);
  assert.equal(track.redistributionAllowed,true,track.id);
  assert.match(track.src,/^\.\/assets\/audio\/[\w/-]+\.(?:ogg|mp3)$/);
  const relative='dev2/'+track.src.slice(2);
  const bytes=readFileSync(new URL('../'+relative,import.meta.url));
  assert.ok(bytes.length>1024,track.id+' missing or empty media');
  const ogg=bytes.toString('ascii',0,4)==='OggS';
  const mp3=bytes.toString('ascii',0,3)==='ID3'||bytes[0]===255&&(bytes[1]&224)===224;
  assert.ok(track.src.endsWith('.ogg')?ogg:mp3,track.id+' invalid audio header');
 }
});

test('2D sector selector uses all canonical 800 sectors and redraws the selected base',()=>{
 const editor=html('dev2/objects/base-placement-2d.html');
 assert.match(editor,/<select id="sector"><\/select>/);
 assert.match(editor,/for\(const s of sectors\)\$\('sector'\)\.add\(new Option\(s\.id,s\.id\)\)/);
 assert.match(editor,/\$\('sector'\)\.onchange=e=>\{selected=e\.target\.value;editing=null;lastSelectedSector=null;render\(\)\}/);
 assert.match(editor,/const b=draftBases\.get\(selected\);if\(!b\)throw Error/);
 assert.match(editor,/draw\(\);drawDetail\(\);updateRoadWarning\(\);refreshDraft\(\)/);
 const sectors=read('dev2/erindor-800-sectors.json').sectors;
 const bases=read('dev2/erindor-natural-base-placements.json').basePlacements;
 assert.equal(sectors.length,800);
 assert.equal(new Set(sectors.map(s=>s.id)).size,800);
 assert.deepEqual(new Set(sectors.map(s=>s.id)),new Set(bases.map(b=>b.sectorId)));
});

test('2D sector deep link rejects unknown sector instead of silently editing first sector',()=>{
 const editor=html('dev2/objects/base-placement-2d.html');
 assert.match(editor,/const sectorParam=new URLSearchParams\(location\.search\)\.get\('sector'\)/);
 assert.match(editor,/if\(sectorParam&&!bases\.has\(sectorParam\)\)throw Error\('URL指定区画が800区画正本に存在しません: '\+sectorParam\)/);
 assert.match(editor,/\$\('sector'\)\.onchange=e=>\{selected=e\.target\.value;editing=null;lastSelectedSector=null;render\(\)\}/);
});

test('3D sector preview uses bounded parallel workers for independent registered models',()=>{
 const source=html('dev2/objects/base-3d.html');
 assert.match(source,/const renderTasks=\[/);
 assert.match(source,/\.\.\.groups\.map\(group=>async\(\)=>\{/);
 assert.match(source,/\.\.\.\[\.\.\.railsByAsset\]\.map\(\(\[id,sites\]\)=>async\(\)=>\{/);
 assert.match(source,/Math\.min\(4,renderTasks\.length\)/);
 assert.match(source,/while\(renderTaskCursor<renderTasks\.length\)await renderTasks\[renderTaskCursor\+\+\]\(\)/);
 assert.match(source,/await Promise\.all\(renderWorkers\)/);
 assert.doesNotMatch(source,/for\(const group of groups\)\{/);
});

test('2D map blocks edits when 800 sector IDs or grid coordinates are duplicated',()=>{
 const source=html('dev2/objects/base-placement-2d.html');
 assert.match(source,/bases\.size!==800/);
 assert.match(source,/new Set\(sectors\.map\(s=>s\.id\)\)\.size!==800/);
 assert.match(source,/byIndex\.size!==800/);
 assert.match(source,/base\.geometry\?\.gridIndex\?\.join\(','\)!==key/);
 assert.match(source,/byIndex\.has\(key\)/);
});
test('3D map rejects duplicate or missing canonical sector IDs before rendering',()=>{
 const source=html('dev2/objects/base-3d.html');
 assert.match(source,/new Set\(all\.basePlacements\.map\(x=>x\.sectorId\)\)\.size!==800/);
 assert.match(source,/3D正本の区画ID重複・欠落/);
 assert.match(source,/if\(!b\)throw Error\('存在しない区画ID: '\+sector\)/);
});

test('successful 2D atomic save routes to immutable matching sector 3D preview',()=>{
 const source=html('dev2/objects/base-placement-2d.html');
 assert.match(source,/const result=await saveBaseTransaction\(/);
 assert.match(source,/operations\.length=0;saving=false;refreshDraft\(\);\s*\/\/ Successful atomic save/);
 assert.match(source,/new URL\('\.\/base-3d\.html',location\.href\)/);
 assert.match(source,/previewUrl\.searchParams\.set\('sector',savedSector\)/);
 assert.match(source,/previewUrl\.searchParams\.set\('revision',result\.revision\)/);
 assert.match(source,/location\.assign\(previewUrl\.href\)/);
 assert.doesNotMatch(source,/operations\.length=0;refreshDraft\(\);goToRevision\(result\.revision\)/);
});

test('2D sector grid mapping rejects malformed coordinates and wrong base placement',()=>{
 const source=html('dev2/objects/base-placement-2d.html');
 assert.match(source,/s\.index\[0\]>=40/);
 assert.match(source,/s\.index\[1\]>=20/);
 assert.match(source,/区画計画の座標が重複/);
 assert.match(source,/区画IDとベース座標が不一致/);
});

test('3D renderer refuses duplicate and out-of-world canonical grid coordinates',()=>{
 const source=html('dev2/objects/base-3d.html');
 assert.match(source,/const sectorGrid=new Set\(\)/);
 assert.match(source,/grid\[0\]>=40/);
 assert.match(source,/grid\[1\]>=20/);
 assert.match(source,/sectorGrid\.has\(key\)/);
 assert.match(source,/3D正本の区画座標重複/);
 assert.match(source,/3D正本の区画座標範囲外/);
});

test('2D save pins selected sector until verified commit routes to immutable 3D',()=>{
 const editor=html('dev2/objects/base-placement-2d.html');
 assert.match(editor,/const savedSector=selected;\s*saving=true/);
 assert.match(editor,/previewUrl\.searchParams\.set\('sector',savedSector\)/);
 assert.match(editor,/const editControls=\['sector','changeSurface'/);
 assert.match(editor,/for\(const id of editControls\)\$\(id\)\.disabled=saving/);
});

test('sector BGM rejects ambiguous duplicate canonical sector IDs',async()=>{
 const {resolveSectorBgm}=await import('../dev2/ui/sector-audio-runtime.mjs');
 const bindings={continent:{instanceId:'CONTINENT',kind:'continent',bgmId:'FIELD'},stages:[],objectInstances:[],sectorStages:{}};
 const master={tracks:[{id:'FIELD',src:'./assets/audio/battle/forest.ogg',licenseVerified:true,commercialUse:true,redistributionAllowed:true}]};
 assert.throws(()=>resolveSectorBgm({bindings,master,sectorId:'A',knownSectorIds:['A','A']}),/duplicate canonical sector/);
 assert.equal(resolveSectorBgm({bindings,master,sectorId:'A',knownSectorIds:['A']}).audio.id,'FIELD');
});

test('third-layer renderer rejects duplicate placement IDs before compiling visual instances',async()=>{
 const {compileSectorLayer3}=await import('../dev2/objects/base-sector-runtime.mjs');
 const base={basePlacementId:'B',geometry:{gridIndex:[0,0]},surfaceObjectPlacements:[{placementId:'SAME',assetId:'TREE'},{placementId:'SAME',assetId:'TREE'}]};
 assert.throws(()=>compileSectorLayer3({base,items:[{id:'TREE',placementReady:true,approved:true}],assemblyDefinitions:new Map(),network:{roads:[]},terrain:{seaLevel:0,height:()=>1},world:{sectorSize:10,columns:40,rows:20}}),/第3層配置ID重複・欠落/);
});

test('verified 2D save exposes recoverable 3D link even if auto-navigation is blocked',()=>{
 const editor=html('dev2/objects/base-placement-2d.html');
 assert.match(editor,/if\(!SHA_RE\.test\(result\.revision\|\|''\)\)throw Error/);
 assert.match(editor,/operations\.length=0;saving=false;refreshDraft\(\)/);
 assert.match(editor,/open3d\.href=previewUrl\.href/);
 assert.match(editor,/open3d\.textContent='保存済み3Dを開く'/);
 assert.match(editor,/\$\('saveStatus'\)\.replaceChildren/);
 assert.match(editor,/location\.assign\(previewUrl\.href\)/);
});

test('3D BGM recovers controls on media load error and unexpected end',()=>{
 const source=html('dev2/objects/base-3d.html');
 assert.match(source,/sound\.addEventListener\('error',\(\)=>\{/);
 assert.match(source,/sound\.addEventListener\('ended',\(\)=>\{/);
 assert.match(source,/if\(activeAudio===sound&&generation===audioGeneration&&!audioClosed\)/);
 assert.match(source,/音源読込失敗/);
 assert.match(source,/音源再生終了/);
});

test('HD PBR sampler avoids a temporary octave array for each pixel',()=>{
 const source=html('dev2/ui/terrain-hd-pbr.mjs');
 assert.doesNotMatch(source,/octaves\.map\(fn=>fn\(u,v\)\)/);
 assert.match(source,/const a=octaves\[0\]\(u,v\),b=octaves\[1\]\(u,v\)/);
});
test('guardrail instancing uses one grouped pass over registered road placements',()=>{
 const source=html('dev2/objects/base-3d.html');
 assert.match(source,/const railsByAsset=new Map\(\)/);
 assert.match(source,/for\(const rail of roads\.rails\)/);
 assert.match(source,/\.\.\.\[\.\.\.railsByAsset\]\.map\(\(\[id,sites\]\)=>async\(\)=>\{/);
 assert.doesNotMatch(source,/roads\.rails\.filter\(r=>r\.id===id\)/);
});

test('3D WebGL context loss suspends rendering and restores immutable preview',()=>{
 const source=html('dev2/objects/base-3d.html');
 assert.match(source,/addEventListener\('webglcontextlost',event=>\{event\.preventDefault\(\)/);
 assert.match(source,/renderDisposed=true;cancelAnimationFrame\(frame\)/);
 assert.match(source,/root\.dataset\.previewReady='false'/);
 assert.match(source,/addEventListener\('webglcontextrestored',\(\)=>\{/);
 assert.match(source,/if\(!document\.hidden\)location\.reload\(\)/);
});
