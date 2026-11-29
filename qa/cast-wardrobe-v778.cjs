const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
(async()=>{
 const {CAST_WARDROBES}=await import('../src/equipment-studio-design.mjs');
 const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const faceRun=process.env.CAST_FACE_QA==='1',dir=faceRun?'cast-faces-v779':'cast-wardrobe-v778';fs.mkdirSync(dir,{recursive:true});const records=[];
 try{
 const page=await browser.newPage({viewport:{width:820,height:650},acceptDownloads:true});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',route=>route.fulfill({path:path.resolve('node_modules/three',new URL(route.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.goto('http://127.0.0.1:8791/body-action-studio.html',{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>window.__bodyActionAudit?.().ready,{},{timeout:60000});
 assert.equal(await page.locator('#castWardrobe option').count(),23);
 for(const [id,d] of Object.entries(CAST_WARDROBES)){
  await page.selectOption('#castWardrobe',id);
  await page.waitForFunction(id=>{const a=window.__bodyActionAudit?.(),e=a?.equipment;return a?.ready&&e?.castId===id&&e.castParts.length>=4&&document.querySelector('#equipStatus').textContent.includes('装備反映済み')},id,{timeout:90000});
  if(faceRun)await page.waitForFunction(id=>window.__bodyActionAudit()?.castFaceReady===id&&window.__bodyActionAudit().faceAttached,id,{timeout:120000});
  const a=await page.evaluate(()=>window.__bodyActionAudit());if(faceRun){assert(a.hair.meshes>0,id+' hair');assert(a.castMorphs.includes('emotionJoy')&&a.castMorphs.includes('blink_L')&&a.castMorphs.includes('viseme_A'),id+' morphs');}assert.equal(a.sex,d.sex);assert.equal(a.age,d.age);assert.equal(a.build,d.build);assert(Math.abs(a.heightCm-d.height)<.01);assert.equal(a.bones,163);assert.equal(a.equipment.outfit,d.armor);assert.equal(a.equipment.weapon,d.weapon);assert(a.finite);
  assert(a.equipment.castParts.some(x=>x==='cast_insignia_'+id),id);
  if(d.armor==='none'){assert(a.equipment.castParts.includes('cast_tailored_bodice'));assert(a.equipment.clothPanels.filter(x=>x.name.startsWith('cast_hem')).length===4);assert(a.equipment.soleContact.every(Number.isFinite))}
  if(d.drape!=='none')assert(a.equipment.castParts.includes('cast_shoulder_drape'));
  await page.click('[data-action=walk]');await page.waitForFunction(()=>window.__bodyActionAudit()?.action==='walk'&&window.__bodyActionAudit()?.gait?.errors?.length===2,{},{timeout:30000});
  assert((await page.evaluate(()=>window.__bodyActionAudit())).finite);await page.click('[data-action=idle]');
  const pending=page.waitForEvent('download',{timeout:120000});await page.click('#exportCastRig');const dl=await pending;const file=path.join(dir,id+(faceRun?'_character_v779.glb':'_wardrobe_v778.glb'));await dl.saveAs(file);
  const b=fs.readFileSync(file);assert.equal(b.toString('ascii',0,4),'glTF');assert.equal(b.readUInt32LE(8),b.length);const g=JSON.parse(b.toString('utf8',20,20+b.readUInt32LE(12)));assert(g.skins?.length>0&&g.skins[0].joints.length>=100&&g.meshes.length>=5,id+' skin inventory');assert(g.nodes.some(n=>n.name==='cast_insignia_'+id),id+' model marker');assert(g.accessors.every(x=>!x.min||x.min.every(Number.isFinite)));assert(g.accessors.every(x=>!x.max||x.max.every(Number.isFinite)));
  if(faceRun){assert(g.meshes.some(m=>m.extras?.targetNames?.includes('viseme_A')),id+' GLB facial morphs');assert(g.nodes.some(n=>/HAIR_/.test(n.name||'')),id+' GLB hair');}
  records.push({id,file:path.basename(file),bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex'),bones:g.skins[0].joints.length,meshes:g.meshes.length,castParts:a.equipment.castParts,reference:d.reference,review:d.review});
  console.log('PASS character fitted costume, walk and exported skinned GLB',id,b.length,g.meshes.length);
 }
 if(faceRun){await page.goto('http://127.0.0.1:8791/glb-viewer.html',{waitUntil:'domcontentloaded'});await page.waitForFunction(()=>document.querySelector('#castFace').options.length===23);for(const [id] of Object.entries(CAST_WARDROBES)){await page.selectOption('#castFace',id);for(const [button,part] of [['castPartFace','face'],['castPartHair','hair']]){const event=page.waitForEvent('download',{timeout:120000});await page.click('#'+button);const dl=await event;const file=path.join(dir,id+'_'+part+'_v779.glb');await dl.saveAs(file);const b=fs.readFileSync(file);assert.equal(b.toString('ascii',0,4),'glTF');const g=JSON.parse(b.toString('utf8',20,20+b.readUInt32LE(12)));if(part==='face')assert(g.meshes.some(m=>m.extras?.targetNames?.includes('blink_L')));else assert(g.nodes.some(n=>/HAIR_/.test(n.name||'')));}console.log('PASS separate face and hair GLB',id)}}
 assert.equal(new Set(records.map(x=>x.sha256)).size,22);assert.deepEqual(errors,[]);fs.writeFileSync(path.join(dir,'manifest.json'),JSON.stringify({version:faceRun?'7.7.9':'7.7.8',count:records.length,models:records,faceApproval:false,staticClips:'procedural runtime not baked'},null,2));console.log('PASS 22 independent character GLBs and role-specific fitted wardrobe');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
