import test from 'node:test';
import assert from 'node:assert/strict';
import {createScreenActionRouter} from './screen-action-router.mjs';
const screenMaster={screens:[{id:'field',components:[{ref:'button'}]}],components:[{id:'button',events:{press:'walk'}}]};
const actionMaster={actions:[{id:'walk'}]};
const objectMaster={items:[{id:'hero',status:'candidate'},{id:'old',status:'retired'}]};
test('screen master is sole dispatch entry and deleted objects are rejected',async()=>{
 const calls=[];const router=createScreenActionRouter({screenMaster,actionMaster,objectMaster,dispatch:async x=>(calls.push(x),{ok:true})});
 assert.deepEqual(router.visibleObjects().map(x=>x.id),['hero']);
 assert.equal((await router.invoke({screenId:'field',componentId:'button',eventId:'press',objectId:'old'})).reason,'deletedOrUnknownObject');
 assert.equal((await router.invoke({screenId:'missing',componentId:'button',eventId:'press',objectId:'hero'})).reason,'unregisteredScreen');
 assert.equal((await router.invoke({screenId:'field',componentId:'button',eventId:'unknown',objectId:'hero'})).reason,'unregisteredAction');
 assert.equal((await router.invoke({screenId:'field',componentId:'button',eventId:'press',objectId:'hero'})).ok,true);
 assert.equal(calls.length,1);
});

test('screen layout and UI component masters compose without independent screen IDs',async()=>{
 const {composeScreenMaster}=await import('./screen-action-router.mjs');
 const layouts={screens:[{id:'field',components:[{ref:'button'}]}]};
 const ui={components:[{id:'button'}]};
 const root=composeScreenMaster(layouts,ui,{button:{press:'walk'}});
 const calls=[];
 const router=createScreenActionRouter({screenMaster:root,actionMaster,objectMaster,dispatch:async x=>(calls.push(x),{ok:true})});
 assert.equal((await router.invoke({screenId:'field',componentId:'button',eventId:'press',objectId:'hero'})).ok,true);
 assert.equal(calls[0].actionId,'walk');
 assert.throws(()=>composeScreenMaster({screens:[{id:'new',components:[{ref:'unregistered'}]}]},ui),/unregistered/);
});

test('registry changes propagate without rebuilding the screen router',async()=>{
 const registry={items:[{id:'one',status:'candidate'},{id:'two',status:'candidate'}]};
 const router=createScreenActionRouter({screenMaster,actionMaster,objectMaster:registry,dispatch:async()=>({ok:true})});
 assert.equal(router.visibleObjects().length,2);
 registry.items.splice(0,1);
 assert.deepEqual(router.visibleObjects().map(x=>x.id),['two']);
 assert.equal((await router.invoke({screenId:'field',componentId:'button',eventId:'press',objectId:'one'})).reason,'deletedOrUnknownObject');
 registry.items[0].status='disabled';
 assert.equal(router.resolveObject('two'),null);
});

test('real DEV2 field and dialogue screens are registered in the UI root',async()=>{
 const {readFile}=await import('node:fs/promises');
 const root=JSON.parse(await readFile(new URL('./map-studio/screen-object-master.json',import.meta.url),'utf8'));
 const actions=JSON.parse(await readFile(new URL('./action-master.json',import.meta.url),'utf8'));
 const known=new Set(root.components.map(x=>x.id));
 const actionIds=new Set(actions.actions.map(x=>x.id));
 for(const screen of root.screens){for(const slot of screen.components){assert.ok(known.has(slot.ref||slot.id));}}
 for(const component of root.components){for(const action of Object.values(component.events||{}))assert.ok(actionIds.has(action),'missing action '+action);}
 assert.ok(root.screens.some(x=>x.id==='field'));
 assert.ok(root.screens.some(x=>x.id==='dialogue'));
});

test('every DEV2 object HTML page is declared in the screen root',async()=>{
 const {readFile,readdir}=await import('node:fs/promises');
 const {join,relative}=await import('node:path');
 const {fileURLToPath}=await import('node:url');
 const base=fileURLToPath(new URL('./',import.meta.url));
 const root=JSON.parse(await readFile(join(base,'map-studio/screen-object-master.json'),'utf8'));
 const registered=new Set(root.screens.filter(x=>x.path).map(x=>x.path.replace(/^\.\.\//,'')));
 const walk=async(dir)=>{const result=[];for(const entry of await readdir(dir,{withFileTypes:true})){const path=join(dir,entry.name);if(entry.isDirectory())result.push(...await walk(path));else if(entry.name.endsWith('.html'))result.push(relative(base,path).replaceAll('\\','/'));}return result;};
 const pages=await walk(base);
 for(const path of pages)assert.ok(registered.has(path),'unregistered HTML screen '+path);
});

test('object registry UI uses screen root and never resurrects a fixed prototype',async()=>{
 const {readFile}=await import('node:fs/promises');
 const html=await readFile(new URL('./registry.html',import.meta.url),'utf8');
 assert.match(html,/screen-object-master\.json/);
 assert.match(html,/objects\/registry/);
 assert.doesNotMatch(html,/generated\/TABLE_001\/preview-status\.json/);
 assert.match(html,/['"]deleted['"]/);
 assert.match(html,/active!==false/);
});

test('action and detail pages cannot bypass deleted object master records',async()=>{
 const {readFile}=await import('node:fs/promises');
 const actions=await readFile(new URL('./actions.html',import.meta.url),'utf8');
 const detail=await readFile(new URL('./detail.html',import.meta.url),'utf8');
 assert.doesNotMatch(actions,/if\(!item&&\s*!\/\^TERRAIN_MATERIAL_/);
 for(const html of [actions,detail]){
  assert.match(html,/['"]deleted['"]/);
  assert.match(html,/active!==false/);
 }
});

test('object studio cannot inject unregistered IDs or hardcode a chair target',async()=>{
 const {readFile}=await import('node:fs/promises');
 const html=await readFile(new URL('./index.html',import.meta.url),'utf8');
 assert.doesNotMatch(html,/actions\.html\?objectId=CHAIR_001/);
 assert.doesNotMatch(html,/objectSelect\.add\(new Option\('未登録:/);
 assert.match(html,/['"]deleted['"]/);
 assert.match(html,/active!==false/);
});

test('map 3D viewer, world hierarchy and tile preview enforce screen master at runtime',async()=>{
 const {readFile}=await import('node:fs/promises');
 for(const page of ['map-studio/viewer.html','map-studio/hierarchy.html','map-tiles/preview.html']){
  const html=await readFile(new URL('./'+page,import.meta.url),'utf8');
  assert.match(html,/requireRegisteredScreen\(/,'missing screen-root guard: '+page);
  assert.match(html,/screen-root-guard\.mjs/,'missing shared screen guard: '+page);
 }
});

test('all DEV2 HTML pages load the canonical screen root before their UI runtime',async()=>{
 const {readFile,readdir}=await import('node:fs/promises');
 const {join,relative}=await import('node:path');
 const {fileURLToPath}=await import('node:url');
 const base=fileURLToPath(new URL('./',import.meta.url));
 const walk=async dir=>{const result=[];for(const e of await readdir(dir,{withFileTypes:true})){const path=join(dir,e.name);if(e.isDirectory())result.push(...await walk(path));else if(e.name.endsWith('.html'))result.push(relative(base,path).replaceAll('\\','/'));}return result;};
 for(const path of await walk(base)){
  const html=await readFile(join(base,path),'utf8');
  assert.match(html,/requireRegisteredScreen\(/,'screen runtime not guarded: '+path);
 }
});

test('map speed and retry UI events use registered common actions',async()=>{
 const {readFile}=await import('node:fs/promises');
 const root=JSON.parse(await readFile(new URL('./map-studio/screen-object-master.json',import.meta.url)));
 const master=JSON.parse(await readFile(new URL('./action-master.json',import.meta.url)));
 const html=await readFile(new URL('./map-studio/viewer.html',import.meta.url),'utf8');
 for(const [component,event,action] of [['walk-speed-slider','change','set_walk_speed'],['map-retry-button','press','reload_map_viewer']]){
  assert.equal(root.components.find(c=>c.id===component).events[event],action);
  assert.ok(root.screens.find(s=>s.id==='objects/map-studio/viewer').components.some(c=>c.ref===component));
  assert.ok(master.actions.some(a=>a.id===action));
  assert.match(html,new RegExp('componentId:[\\x27\\x22]'+component));
 }
});

test('map viewer never offers deleted or disabled character models',async()=>{
 const {readFile}=await import('node:fs/promises');
 const html=await readFile(new URL('./map-studio/viewer.html',import.meta.url),'utf8');
 assert.match(html,/a\.domain==='person'&&!\['retired','deleted','disabled'\]\.includes\(a\.status\)&&a\.active!==false/);
 assert.match(html,/\[a\.candidateModel,a\.activeModel,a\.surface\?\.repoPath\]\.some/);
});

test('compiled map removes instances not present in the live object master before rendering',async()=>{
 const {readFile}=await import('node:fs/promises');
 const html=await readFile(new URL('./map-studio/viewer.html',import.meta.url),'utf8');
 assert.match(html,/compilePlacements\(source\.placements,assets/);
 assert.match(html,/if\(data\.diagnostics\.length\)throw Error/);
 assert.doesNotMatch(html,/showMap\(scene|fetch\(registered/);
});

test('map walking test starts via common screen and action masters',async()=>{
 const {readFile}=await import('node:fs/promises');
 const root=JSON.parse(await readFile(new URL('./map-studio/screen-object-master.json',import.meta.url)));
 const actions=JSON.parse(await readFile(new URL('./action-master.json',import.meta.url)));
 const html=await readFile(new URL('./map-studio/viewer.html',import.meta.url),'utf8');
 assert.equal(root.components.find(c=>c.id==='walk-test-button').events.press,'start_walk_test');
 assert.ok(actions.actions.some(a=>a.id==='start_walk_test'));
 assert.match(html,/componentId:'walk-test-button',eventId:'press'/);
});

test('avatar selection is a master-routed action rejecting deleted assets',async()=>{
 const {readFile}=await import('node:fs/promises');
 const root=JSON.parse(await readFile(new URL('./map-studio/screen-object-master.json',import.meta.url)));
 const actions=JSON.parse(await readFile(new URL('./action-master.json',import.meta.url)));
 const html=await readFile(new URL('./map-studio/viewer.html',import.meta.url),'utf8');
 assert.equal(root.components.find(c=>c.id==='test-avatar-select').events.change,'select_test_avatar');
 assert.ok(actions.actions.some(a=>a.id==='select_test_avatar'));
 assert.match(html,/componentId:'test-avatar-select',eventId:'change',objectId:id\|\|undefined/);
 assert.match(html,/if\(id&&!asset\)return \{ok:false,reason:'deletedOrUnknownObject'\}/);
});

test('screen root guard rejects unknown and duplicated components before UI starts',async()=>{
 const {validateRegisteredScreen}=await import('./map-studio/screen-root-guard.mjs');
 const root={components:[{id:'ok'}],screens:[{id:'demo',components:[{ref:'ok'}]}]};
 assert.equal(validateRegisteredScreen(root,'demo').id,'demo');
 assert.throws(()=>validateRegisteredScreen(root,'missing'));
 assert.throws(()=>validateRegisteredScreen({...root,screens:[...root.screens,...root.screens]},'demo'));
 assert.throws(()=>validateRegisteredScreen({...root,components:[...root.components,...root.components]},'demo'));
 assert.throws(()=>validateRegisteredScreen({...root,screens:[{id:'demo',components:[{ref:'unknown'}]}]},'demo'));
 assert.throws(()=>validateRegisteredScreen({...root,screens:[{id:'demo',components:[{ref:'ok'},{ref:'ok'}]}]},'demo'));
});

test('router rejects UI bindings to missing actions and validates actual masters',async()=>{
 const {readFile}=await import('node:fs/promises');
 assert.throws(()=>createScreenActionRouter({screenMaster:{screens:[{id:'x',components:[{ref:'b'}]}],components:[{id:'b',events:{press:'missing_action'}}]},actionMaster,objectMaster,dispatch:async()=>({ok:true})}),/unregistered action binding/);
 const root=JSON.parse(await readFile(new URL('./map-studio/screen-object-master.json',import.meta.url)));
 const actions=JSON.parse(await readFile(new URL('./action-master.json',import.meta.url)));
 assert.doesNotThrow(()=>createScreenActionRouter({screenMaster:root,actionMaster:actions,objectMaster,dispatch:async()=>({ok:true})}));
});

test('map editor back navigation routes through screen and action masters',async()=>{
 const {readFile}=await import('node:fs/promises');
 const root=JSON.parse(await readFile(new URL('./map-studio/screen-object-master.json',import.meta.url)));
 const actions=JSON.parse(await readFile(new URL('./action-master.json',import.meta.url)));
 const html=await readFile(new URL('./map-studio/viewer.html',import.meta.url),'utf8');
 assert.equal(root.components.find(c=>c.id==='map-editor-back').events.press,'open_map_editor');
 assert.ok(actions.actions.some(a=>a.id==='open_map_editor'));
 assert.match(html,/componentId:'map-editor-back',eventId:'press'/);
});

test('world hierarchy add/save/import/export are routed through the common action master',async()=>{
 const {readFile}=await import('node:fs/promises');
 const root=JSON.parse(await readFile(new URL('./map-studio/screen-object-master.json',import.meta.url)));
 const master=JSON.parse(await readFile(new URL('./action-master.json',import.meta.url)));
 const html=await readFile(new URL('./map-studio/hierarchy.html',import.meta.url),'utf8');
 for(const [id,event,action] of [['hierarchy-add','press','hierarchy_add'],['hierarchy-save','press','hierarchy_save'],['hierarchy-export','press','hierarchy_export'],['hierarchy-import','change','hierarchy_import']]){
  assert.equal(root.components.find(x=>x.id===id).events[event],action);
  assert.ok(root.screens.find(x=>x.id==='objects/map-studio/hierarchy').components.some(x=>x.ref===id));
  assert.ok(master.actions.some(x=>x.id===action));
  assert.ok(html.includes("'"+id+"','"+action+"'"));
 }
 assert.match(html,/router\.invoke\(/);
});

test('world hierarchy map links navigate to the 3D viewer through a registered action',async()=>{
 const {readFile}=await import('node:fs/promises');
 const root=JSON.parse(await readFile(new URL('./map-studio/screen-object-master.json',import.meta.url)));
 const actions=JSON.parse(await readFile(new URL('./action-master.json',import.meta.url)));
 const html=await readFile(new URL('./map-studio/hierarchy.html',import.meta.url),'utf8');
 assert.equal(root.components.find(x=>x.id==='hierarchy-open-map').events.press,'open_compiled_map');
 assert.ok(actions.actions.some(x=>x.id==='open_compiled_map'));
 assert.match(html,/a\.href='viewer\.html\?compiled='/);
 assert.match(html,/componentId:'hierarchy-open-map',eventId:'press'/);
 assert.doesNotMatch(html,/a\.href='index\.html\?compiled='/);
});

test('inactive nature candidate may be opened only by an explicitly master-registered review action',async()=>{
 const screenMaster={screens:[{id:'s',components:[{ref:'review'},{ref:'place'}]}],components:[{id:'review',events:{click:'review'}},{id:'place',events:{click:'place'}}]};
 const actionMaster={actions:[{id:'review',access:'candidate-review'},{id:'place'}]};
 const candidate={id:'new',status:'candidate',active:false,approved:false,viewerEnabled:true,generationRecipeKey:'test',candidateRevision:'hash'};
 const objectMaster={items:[candidate,{...candidate,id:'deleted',status:'deleted'}]};
 const router=createScreenActionRouter({screenMaster,actionMaster,objectMaster,dispatch:async()=>({ok:true})});
 assert.equal(router.resolveObject('new'),null);
 assert.equal((await router.invoke({screenId:'s',componentId:'review',eventId:'click',objectId:'new'})).ok,true);
 assert.equal((await router.invoke({screenId:'s',componentId:'place',eventId:'click',objectId:'new'})).ok,false);
 assert.equal((await router.invoke({screenId:'s',componentId:'review',eventId:'click',objectId:'deleted'})).ok,false);
});

test('both isolated 3D diagnostic screens are registered and block runtime before scene initialization',async()=>{
 const {readFile}=await import('node:fs/promises');
 const root=JSON.parse(await readFile(new URL('./map-studio/screen-object-master.json',import.meta.url),'utf8'));
 for(const [file,id] of [['environment-action-3d-preview.html','objects/environment-action-3d-preview'],['motion-audio-logic-preview.html','objects/motion-audio-logic-preview']]){
  const page=await readFile(new URL('./'+file,import.meta.url),'utf8');
  const entry=root.screens.find(s=>s.id===id);
  assert.equal(entry?.path,'../'+file);
  assert.equal(entry.registrationStatus,'registered-review-only');
  assert.ok(page.includes('screen-root-guard.mjs'));
  assert.ok(page.indexOf('await requireRegisteredScreen(')>=0);
  assert.ok(page.indexOf('await requireRegisteredScreen(')<page.indexOf('const scene='),'screen guard must run before the renderer starts');
  assert.ok(page.includes('catch(error)')&&page.includes('throw error;'));
 }
});
