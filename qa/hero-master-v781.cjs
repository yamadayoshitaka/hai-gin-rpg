const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path');
(async()=>{
 const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
 const page=await browser.newPage({viewport:{width:820,height:760},acceptDownloads:true});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',route=>route.fulfill({path:path.resolve('node_modules/three',new URL(route.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.goto('http://127.0.0.1:8791/glb-viewer.html',{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>document.querySelector('#castFace')?.options.length===23);
 const results=await page.evaluate(async()=>{
  const {masterRecord,registerMaster,deriveHero,HERO_MASTER_CAST,portraitWarp,PORTRAIT_FACE_REVISION}=await import('./src/hero-master-v781.js');
  const {createCastHead}=await import('./src/cast-face-model-v779.js');
  const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');
  const {GLTFExporter}=await import('three/addons/exporters/GLTFExporter.js');
  const loader=new GLTFLoader(),exporter=new GLTFExporter(),out={missing:false,master:[],rows:[]};
  const {Vector3}=await import('three'); const sample=new Vector3(.048,.080,.093); const a=portraitWarp(sample,HERO_MASTER_CAST.lucia),c=portraitWarp(sample,HERO_MASTER_CAST.iris);if(a.distanceTo(c)<.001||PORTRAIT_FACE_REVISION!=='p3-hair-788')throw Error('portrait orbital targets not distinct');
  if(HERO_MASTER_CAST.iris.eyeOpen>.05)throw Error('avoid exaggerated anime eyes');
  const neck=new Vector3(.025,-.065,.05);if(portraitWarp(neck,HERO_MASTER_CAST.garan).distanceTo(neck)>1e-8)throw Error('neck must remain fixed');
  // Fixture uses existing v779 mesh, NOT a claimed E103/E106 production asset.
  try{await deriveHero(loader,'commander-female')}catch(e){out.missing=/登録/.test(e.message)}
  const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b))).map(v=>v.toString(16).padStart(2,'0')).join('');
  const sceneInfo=async blob=>{const g=await loader.parseAsync(await blob.arrayBuffer(),'');const hair=[],skin=[],morph=new Set();const s=g.scene.getObjectByName('R8_SKIN');s?.traverse(o=>{if(o.isMesh)skin.push(o.geometry.attributes.position.array)});g.scene.traverse(o=>{if(o.isMesh){if(/HAIR|sublocks|wig/i.test(o.name+' '+o.parent?.name+' '+o.geometry.name+' '+[].concat(o.material).map(m=>m.name).join(' '))&&!/eyebrow|eyelash|brow_fiber|lash_fiber/i.test(o.name+' '+o.parent?.name))hair.push(o.geometry.attributes.position.array);Object.keys(o.morphTargetDictionary||{}).forEach(n=>morph.add(n))}});
   const hashes=async arr=>Promise.all(arr.map(a=>hash(a.buffer.slice(a.byteOffset,a.byteOffset+a.byteLength))));return {hair:(await hashes(hair)).sort(),skin:(await hashes(skin)).sort(),morph:[...morph].sort()}};
  for(const sex of ['female','male']){
   const id='commander-'+sex,c=await createCastHead(loader,id);let buf;try{buf=await exporter.parseAsync(c.root,{binary:true,onlyVisible:true})}finally{c.dispose()}
   const blob=new Blob([buf],{type:'model/gltf-binary'}),name=sex==='female'?'E106_HERO_WITH_HAIR_FIXTURE.glb':'MALE_HERO_TEST_FIXTURE.glb';
   if(sex==='female'){const db=await new Promise((ok,no)=>{const r=indexedDB.open('hai-gin-glb-viewer',1);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});try{await new Promise((ok,no)=>{const t=db.transaction('models','readwrite');t.objectStore('models').put({id:'fixture',name,blob,base:''});t.oncomplete=ok;t.onerror=()=>no(t.error)})}finally{db.close()}}
   const before=await masterRecord(sex);if(before)throw Error('Unselected saved record must not become master');await registerMaster(loader,sex,{name,blob,base:'',sourceModelId:'selected-'+sex,sourceHairStyle:'original'});
   const found=await masterRecord(sex);out.master.push({sex,name:found.name,source:found.source});
   const parent=await sceneInfo(blob),parentHash=await hash(buf);
   for(const [id,d] of Object.entries(HERO_MASTER_CAST).filter(([id,d])=>d.sex===sex)){
    const r=await deriveHero(loader,id),info=await sceneInfo(r.blob);
    out.rows.push({id,exact:r.exact,bytesExact:parentHash===await hash(await r.blob.arrayBuffer()),hairExact:JSON.stringify(parent.hair)===JSON.stringify(info.hair),skinExact:JSON.stringify(parent.skin)===JSON.stringify(info.skin),morphExact:JSON.stringify(parent.morph)===JSON.stringify(info.morph),hairCount:info.hair.length,source:r.source})
   }
  }
  return out;
 });
 assert(results.missing,'missing master must fail closed');assert.equal(results.master[0].source,'viewer-selected');assert.equal(results.rows.length,6);
 for(const r of results.rows){assert(r.morphExact&&r.hairCount>0,r.id+' must retain morph inventory and hair');if(r.id.startsWith('commander-'))assert(r.exact&&r.bytesExact&&r.skinExact&&r.hairExact,r.id+' exact parent');else assert(!r.exact&&!r.bytesExact&&!r.skinExact&&!r.hairExact,r.id+' distinct face and hair derivative');console.log('PASS master preservation with test fixture',r)}
 // A second saved model with a larger version number must never win over the displayed record.
 await page.evaluate(async()=>{const db=await new Promise((ok,no)=>{const r=indexedDB.open('hai-gin-glb-viewer',1);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});try{const rec=await new Promise((ok,no)=>{const r=db.transaction('models','readonly').objectStore('models').get('fixture');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});await new Promise((ok,no)=>{const t=db.transaction('models','readwrite');t.objectStore('models').put({...rec,id:'decoy',name:'E999_HERO_WITH_HAIR_DECOY.glb'});t.oncomplete=ok;t.onerror=()=>no(t.error)})}finally{db.close()}});
 await page.reload({waitUntil:'domcontentloaded'});await page.waitForFunction(()=>document.querySelector('#masterStatus')?.textContent.includes('E106_HERO_WITH_HAIR_FIXTURE.glb'));
 await page.selectOption('#models','fixture');await page.waitForFunction(()=>document.querySelector('#stats')?.textContent.includes('E106_HERO_WITH_HAIR_FIXTURE.glb'));
 await page.locator('#castControls').evaluate(e=>e.open=true);await page.click('#masterFemale');await page.waitForFunction(()=>document.querySelector('#status')?.textContent.includes('表示中の親モデルを登録'),{},{timeout:90000});
 const chosen=await page.evaluate(async()=>{const {masterRecord}=await import('./src/hero-master-v781.js');const m=await masterRecord('female');return {name:m.name,id:m.sourceModelId,style:m.sourceHairStyle}});assert.equal(chosen.id,'fixture');assert.equal(chosen.name,'E106_HERO_WITH_HAIR_FIXTURE.glb');assert.equal(chosen.style,'original');
 await page.selectOption('#castFace','commander-female');await page.click('#castFaceLoad');await page.waitForFunction(()=>document.querySelector('#stats')?.textContent.includes('E106_HERO_WITH_HAIR_FIXTURE.glb'),{},{timeout:90000});
 assert.equal(await page.evaluate(()=>window.__glbViewerLoadError),null);
 await page.click('#bodyActionLink');await page.waitForURL(/body-action-studio\.html.*cast=commander-female/);
 await page.waitForFunction(()=>{const a=window.__bodyActionAudit?.();return a?.ready&&a.castFaceReady==='commander-female'&&a.faceAttached&&a.hair.meshes>0},{},{timeout:120000});
 const durations=await page.evaluate(()=>window.__castActionDurations());assert.equal(durations.walk,1.18);assert.equal(durations.run,.78);
 const a=await page.evaluate(()=>window.__bodyActionAudit());assert(a.face.includes('E106_HERO_WITH_HAIR_FIXTURE.glb')&&a.bones===163);
 assert.deepEqual(errors,[]);console.log('PASS viewer and full-body route use parent fixture without hair replacement; real user masters require visual confirmation');
 if(process.env.HERO_BATCH_QA==='1'){
  await page.goto('http://127.0.0.1:8791/glb-viewer.html?v=3.8',{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>window.__glbViewerReady===true);
  await page.click('#batchAll');
  await page.waitForURL(/body-action-studio\.html.*batch=/,{timeout:240000});
  await page.waitForFunction(()=>document.querySelector('#batchFullStatus')?.textContent.startsWith('全身登録 '),{},{timeout:360000});
  const status=await page.locator('#batchFullStatus').textContent();assert.equal(status,'全身登録 6/6');
  const rows=await page.evaluate(async()=>{const {PRIORITY_ORDER,registeredHero}=await import('./src/hero-master-v781.js');const arr=[];
   for(const id of PRIORITY_ORDER){const r=await registeredHero(id);if(!r)throw Error('missing '+id);
    const glb=await r.fullBlob.arrayBuffer(),d=new DataView(glb),g=JSON.parse(new TextDecoder().decode(glb.slice(20,20+d.getUint32(12,true))));
    arr.push({id,source:r.masterSource,faceBytes:r.blob.size,fullBytes:r.fullBlob.size,revision:r.batchRevision,fullRevision:r.fullRevision,jpg:r.reviewJpg.type,fullJpg:r.fullJpg.type,skin:g.skins?.some(s=>s.joints.length>=100),cast:g.nodes.some(n=>n.name==='cast_insignia_'+id),hair:g.nodes.some(n=>/HAIR_/.test(n.name||'')),actions:(g.animations||[]).map(a=>a.name),actionRevision:r.actionRevision});
   }return arr;
  });
  assert.equal(rows.length,6);for(const r of rows){assert(r.skin&&r.cast&&r.hair&&r.faceBytes>20&&r.fullBytes>20);assert.equal(r.revision,r.fullRevision);assert.equal(r.jpg,'image/jpeg');assert.equal(r.fullJpg,'image/jpeg');for(const id of ['idle','walk','run','jump','hit_light','hit_heavy','fall_back','recover'])assert(r.actions.includes(id),r.id+' missing '+id);assert.equal(r.actionRevision,'cast-action-790');console.log('PASS fixture batch saved',r)}
  await page.goto('http://127.0.0.1:8791/glb-viewer.html?v=3.8',{waitUntil:'domcontentloaded'});await page.waitForFunction(()=>document.querySelector('#batchRoster')?.textContent.match(/全身登録済/g)?.length===6);
  await page.locator('#batchRoster button').first().click();await page.waitForFunction(()=>document.querySelector('#stats')?.textContent.includes('女性主人公_P3_v788.glb'));
  for(const id of ['batchFaceGlb','batchJpg','batchBodyGlb','batchBodyJpg']){const dl=page.waitForEvent('download',{timeout:90000});await page.click('#'+id);const f=await dl;assert(f.suggestedFilename().startsWith('commander-female_'))}
  await page.locator('#castControls').evaluate(e=>e.open=true);for(const id of ['castPartFace','castPartHair']){const dl=page.waitForEvent('download',{timeout:90000});await page.click('#'+id);assert((await dl).suggestedFilename().endsWith('.glb'))}
  assert.deepEqual(errors,[]);console.log('PASS six persistent fixture characters, full rigs, JPEGs, reload and downloads; no claim of user asset likeness');
  if(process.env.E106_DIRECT_QA==='1'){
   // Recreate screenshot scenario: current E106 filename, no parent registration.
   // Bytes are the synthetic fixture, not the user's actual E106.
   await page.evaluate(async()=>{
    const open=name=>new Promise((ok,no)=>{const r=indexedDB.open(name,1);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});
    const db=await open('hai-gin-glb-viewer');try{const rec=await new Promise((ok,no)=>{const q=db.transaction('models','readonly').objectStore('models').get('fixture');q.onsuccess=()=>ok(q.result);q.onerror=()=>no(q.error)});
     await new Promise((ok,no)=>{const t=db.transaction('models','readwrite'),s=t.objectStore('models');for(const id of ['commander-female','commander-male','lucia','garan','iris','shion'])s.delete('cast:'+id);s.put({...rec,id:'selected-e106',name:'E106_HERO_WITH_HAIR.glb'});t.oncomplete=ok;t.onerror=()=>no(t.error)});
    }finally{db.close()}
    const m=await open('hai-gin-viewer-masters-v782');try{await new Promise((ok,no)=>{const t=m.transaction('masters','readwrite');t.objectStore('masters').clear();t.oncomplete=ok;t.onerror=()=>no(t.error)})}finally{m.close()}
    localStorage.setItem('hai-gin-viewer-current-id','selected-e106');
   });
   await page.reload({waitUntil:'domcontentloaded'});await page.waitForFunction(()=>window.__glbViewerReady&&document.querySelector('#stats').textContent.includes('E106_HERO_WITH_HAIR.glb'));
   await page.setViewportSize({width:390,height:780});assert(await page.locator('#masterFemale').isVisible());
   await page.click('#batchFaces');
   await page.waitForFunction(()=>document.querySelector('#batchStatus').textContent.startsWith('顔登録 3/6'),{},{timeout:240000});
   const check=await page.evaluate(async()=>{const {registeredHero,masterRecord}=await import('./src/hero-master-v781.js');return {female:(await masterRecord('female'))?.sourceModelId,male:await masterRecord('male'),rows:await Promise.all(['commander-female','lucia','iris','commander-male','garan','shion'].map(async id=>!!await registeredHero(id))) }});
   assert.equal(check.female,'selected-e106');assert.equal(check.male,null);assert.deepEqual(check.rows,[true,true,true,false,false,false]);assert((await page.locator('#stats').textContent()).includes('リュシア_P3_v788.glb'));assert.deepEqual(errors,[]);
   console.log('PASS direct current E106 filename fixture batch without master setup; three female registrations, no male substitution');
   if(process.env.E106_OPEN_QA==='1'){
    await page.evaluate(async()=>{
     const open=name=>new Promise((ok,no)=>{const r=indexedDB.open(name,1);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});
     const db=await open('hai-gin-glb-viewer');try{await new Promise((ok,no)=>{const t=db.transaction('models','readwrite');for(const id of ['commander-female','lucia','iris'])t.objectStore('models').delete('cast:'+id);t.oncomplete=ok;t.onerror=()=>no(t.error)})}finally{db.close()}
     const m=await open('hai-gin-viewer-masters-v782');try{await new Promise((ok,no)=>{const t=m.transaction('masters','readwrite');t.objectStore('masters').clear();t.oncomplete=ok;t.onerror=()=>no(t.error)})}finally{m.close()}
     localStorage.setItem('hai-gin-viewer-current-id','selected-e106');
    });
    await page.goto('http://127.0.0.1:8791/glb-viewer.html?v=3.9&register=E106&full=1',{waitUntil:'domcontentloaded'});
    await page.waitForURL(/body-action-studio\.html.*returnBatch=1/,{timeout:240000});
    await page.waitForURL(/glb-viewer\.html.*batchReturn=1/,{timeout:360000});
    await page.waitForFunction(()=>document.querySelector('#status')?.textContent.includes('全身登録済み 3/6'),{},{timeout:90000});
    const checked=await page.evaluate(async()=>{const {registeredHero,masterRecord}=await import('./src/hero-master-v781.js');return {female:(await masterRecord('female'))?.sourceModelId,male:await masterRecord('male'),rows:await Promise.all(['commander-female','lucia','iris'].map(async id=>{const r=await registeredHero(id);return !!r?.fullRevision&&r.fullRevision===r.batchRevision&&r.reviewJpg.type==='image/jpeg'}))}});
    assert.equal(checked.female,'selected-e106');assert.equal(checked.male,null);assert.deepEqual(checked.rows,[true,true,true]);assert.deepEqual(errors,[]);
    if(process.env.MALE_CANDIDATE_QA==='1'){await page.click('#candidateMale');await page.waitForURL(/body-action-studio\.html.*returnBatch=1/,{timeout:240000});await page.waitForURL(/glb-viewer\.html.*batchReturn=1/,{timeout:360000});await page.waitForFunction(()=>document.querySelector('#status')?.textContent.includes('全身登録済み 6/6'),{},{timeout:90000});const male=await page.evaluate(async()=>{const {masterRecord,registeredHero}=await import('./src/hero-master-v781.js');const p=await masterRecord('male');return {source:p?.source,rows:await Promise.all(['commander-male','garan','shion'].map(async id=>{const r=await registeredHero(id);return !!r?.fullBlob&&r.actionNames.includes('walk')&&r.actionNames.includes('run')}))}});assert.equal(male.source,'male-candidate-unapproved');assert.deepEqual(male.rows,[true,true,true]);assert.deepEqual(errors,[]);const provenance=await page.evaluate(async()=>{const {masterRecord}=await import('./src/hero-master-v781.js');const f=await masterRecord('female'),m=await masterRecord('male');return {revision:m.maleRevision,derived:m.derivedFrom,female:f.revision,source:m.sourceModelId}});assert.equal(provenance.revision,'male-from-female-7917');assert.equal(provenance.derived,provenance.female);assert(provenance.source.startsWith('male-from-'));const groom=await page.evaluate(async()=>{const {registeredHero}=await import('./src/hero-master-v781.js');const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');const r=await registeredHero('commander-male'),g=await new GLTFLoader().parseAsync(await r.blob.arrayBuffer(),'');const names=[],parts=[];g.scene.traverse(o=>{if(o.isMesh&&/HAIR_/.test(o.name)){names.push(o.name);const p=o.geometry.attributes.position;parts.push({name:o.name,n:p.count,finite:Array.from(p.array).every(Number.isFinite)})}});return {names,parts}});for(const part of ['SCALP_UNDERLAYER','CROWN_SWIRL','FRINGE_TAPERED','TEMPLE_LEFT','TEMPLE_RIGHT','NAPE_BACK','FINE_STRANDS'])assert(groom.names.some(n=>n.includes(part)),part);assert(groom.parts.every(p=>p.finite&&p.n>100));assert(groom.parts.reduce((s,p)=>s+p.n,0)>30000);const eyes=await page.evaluate(async()=>{const {masterRecord,registeredHero,isEyeGlobe}=await import('./src/hero-master-v781.js');const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');const loader=new GLTFLoader();const collect=async r=>{const g=await loader.parseAsync(await r.blob.arrayBuffer(),'');const out=[];g.scene.traverse(o=>{if(o.isMesh&&isEyeGlobe(o)){out.push({name:o.name,p:Array.from(o.geometry.attributes.position.array),uv:Array.from(o.geometry.attributes.uv?.array||[])})}});return out};const f=await collect(await masterRecord('female'));const rows=[];for(const id of ['commander-male','garan','shion'])rows.push(JSON.stringify(f)===JSON.stringify(await collect(await registeredHero(id))));return {count:f.length,rows}});assert(eyes.count>0);assert.deepEqual(eyes.rows,[true,true,true]);console.log('PASS male eye geometry and UV exact',eyes);const lip=await page.evaluate(async()=>{const {neutralMaleLipRGB}=await import('./src/hero-master-v781.js');const src=[.58,.17,.15],out=neutralMaleLipRGB(...src);return {src,out,zero:neutralMaleLipRGB(...src,0)}});assert.deepEqual(lip.zero,lip.src);assert(lip.out[0]-lip.out[1]<(lip.src[0]-lip.src[1])*.30);assert(lip.out.every(x=>x>=0&&x<=1));console.log('PASS male lip red chroma reduction',lip);console.log('PASS P7 measured reference groom geometry',groom);const beard=await page.evaluate(async()=>{const {registeredHero,masterRecord}=await import('./src/hero-master-v781.js');const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');const r=await registeredHero('garan'),g=await new GLTFLoader().parseAsync(await r.blob.arrayBuffer(),'');const parts=[];g.scene.traverse(o=>{if(o.isMesh&&/^GARAN_(MOUSTACHE|CHIN_BEARD|SIDEBURN|EYEBROW)/.test(o.name)){const p=o.geometry.attributes.position;parts.push({name:o.name,vertices:p.count,finite:Array.from(p.array).every(Number.isFinite),morphs:Object.keys(o.morphTargetDictionary||{}),moves:o.geometry.morphAttributes.position?.some(a=>a.array.some(x=>Math.abs(x)>1e-6))})}});return {parts,revision:r.garanRevision}});assert.equal(beard.revision,'garan-beard-7916');assert.equal(beard.parts.length,6);for(const p of beard.parts){assert(p.finite&&p.vertices>100&&p.morphs.some(n=>/jaw|viseme|joy/i.test(n)));assert(p.moves)}console.log('PASS Garan 3D beard and skin morph attachment',beard);console.log('PASS male rebuilt from registered female master, three male full rigs');}
    console.log('PASS open URL only: E106 fixture auto registers three women, full rigs and JPG, then returns to face viewer');
   }
  }
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
