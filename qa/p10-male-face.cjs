const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
(async()=>{const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:820,height:760},acceptDownloads:true});
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',route=>route.fulfill({path:path.resolve('node_modules/three',new URL(route.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.goto('http://127.0.0.1:8791/glb-viewer.html',{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>document.querySelector('#castFace')?.options.length===23);
 const result=await page.evaluate(async()=>{
  const {registerMaster,masterRecord,registeredHero}=await import('./src/hero-master-v781.js?v=7.8.20');
  const {createCastHead}=await import('./src/cast-face-model-v779.js');
  const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');
  const {GLTFExporter}=await import('three/addons/exporters/GLTFExporter.js');
  const c=await createCastHead(new GLTFLoader(),'commander-female');let blob;
  try{blob=new Blob([await new GLTFExporter().parseAsync(c.root,{binary:true,onlyVisible:true})],{type:'model/gltf-binary'})}finally{c.dispose()}
  await registerMaster(new GLTFLoader(),'female',{name:'P12_QA_FIXTURE_NOT_E106.glb',blob,sourceModelId:'p10-fixture'});
  const db=await new Promise((ok,no)=>{const q=indexedDB.open('hai-gin-glb-viewer',1);q.onsuccess=()=>ok(q.result);q.onerror=()=>no(q.error)});
  try{await new Promise((ok,no)=>{const t=db.transaction('models','readwrite'),s=t.objectStore('models');s.put({id:'cast:commander-male',name:'old',blob,batchRevision:'old',fullRevision:'old',fullBlob:new Blob(['preserve-full']),saved:true});s.put({id:'cast:lucia',name:'female unchanged',blob,batchRevision:'female',saved:true});t.oncomplete=ok;t.onerror=()=>no(t.error)})}finally{db.close()}
  return (await masterRecord('female')).revision;
 });
 await page.click('#candidateMale');await page.waitForFunction(()=>document.querySelector('#batchStatus')?.textContent.includes('顔登録 3/3'),{},{timeout:240000});
 assert(page.url().includes('glb-viewer.html'),'must stay in face viewer');
 const report=await page.evaluate(async()=>{const {masterRecord,registeredHero,isEyeGlobe}=await import('./src/hero-master-v781.js?v=7.8.20');const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');const loader=new GLTFLoader(),eyes=async r=>{const g=await loader.parseAsync(await r.blob.arrayBuffer(),'');const a=[];g.scene.traverse(o=>{if(o.isMesh&&isEyeGlobe(o))a.push([o.name,Array.from(o.geometry.attributes.position.array),Array.from(o.geometry.attributes.uv?.array||[])])});return JSON.stringify(a)};const f=await masterRecord('female'),ref=await eyes(f),rows=[];for(const id of ['commander-male','garan','shion']){const r=await registeredHero(id);rows.push({id,revision:r.maleRevision,eyesMatch:ref===await eyes(r),validation:r.validation,full:r.fullBlob?await r.fullBlob.text():null,fullRevision:r.fullRevision})}return {female:f.revision,otherFemale:(await registeredHero('lucia')).name,rows}});
 assert.equal(report.female,result);assert.equal(report.otherFemale,'female unchanged');assert.equal(report.rows[0].full,'preserve-full');assert.equal(report.rows[0].fullRevision,'old');
 for(const row of report.rows){assert.equal(row.revision,'male-from-female-7920');assert(row.eyesMatch);assert(row.validation.measurements.rows.length>10);assert(row.validation.groom.length>0);assert(row.validation.groom.reduce((n,x)=>n+x.triangles,0)<90000);}
 assert.equal(report.rows[1].validation.beard.parts.length,6);assert(report.rows[1].validation.beard.parts.every(p=>p.fibres>=Math.ceil(p.requested*.8)));assert(report.rows[1].validation.beard.parts.filter(p=>p.name.includes('SIDEBURN')).every(p=>p.adjusted>0));
 assert.equal(new Set(report.rows.map(r=>r.validation.groom.map(x=>x.name).join(','))).size,3,'three distinct authored hair assets');
 fs.mkdirSync('p10-face-qa',{recursive:true});fs.writeFileSync('p10-face-qa/report.json',JSON.stringify({source:'fixture, NOT E106',...report},null,2));
 console.log('PASS 3/3 fixture GLB generation, reload, eye geometry/UV, beard parts, and preservation checks');
 // The selector is inside a closed details panel by default. Wait until the
 // batch's finally block restores interaction, then open it as a user would.
 await page.waitForFunction(()=>!document.querySelector('main').inert,{},{timeout:90000});
 const controls=page.locator('#castControls');
 if(!(await controls.evaluate(el=>el.open)))await controls.locator(':scope > summary').click();
 await page.locator('#castFace').waitFor({state:'visible'});
 for(const id of ['commander-male','garan','shion']){
  await page.selectOption('#castFace',id);
  const dl=page.waitForEvent('download',{timeout:90000});await page.click('#batchFaceGlb');
  const download=await dl;assert.equal(download.suggestedFilename(),id+'_face_with_hair.glb');
  const file='p10-face-qa/'+id+'-FIXTURE.glb';await download.saveAs(file);
  const bytes=fs.readFileSync(file);assert(bytes.length>20);assert.equal(bytes.readUInt32LE(0),0x46546c67);assert.equal(bytes.readUInt32LE(4),2);assert.equal(bytes.readUInt32LE(8),bytes.length);
  const expected=await page.evaluate(async id=>{const {registeredHero}=await import('./src/hero-master-v781.js?v=7.8.20');const r=await registeredHero(id);return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await r.blob.arrayBuffer()))).map(x=>x.toString(16).padStart(2,'0')).join('')},id);
  assert.equal(require('node:crypto').createHash('sha256').update(bytes).digest('hex'),expected);
  console.log('PASS downloaded GLB header and exact saved bytes: '+id);
  await page.click('#castFaceLoad');await page.waitForFunction(id=>document.querySelector('#stats')?.textContent.includes(({ 'commander-male':'男性主人公',garan:'ガラン',shion:'シオン'})[id]+'_P12_v7920.glb')&&document.querySelector('#status')?.textContent.includes('読み込み完了'),id,{timeout:90000});
  for(const angle of ['0','90','180','top']){await page.click('#angles [data-view="'+angle+'"]');await page.locator('#stage').screenshot({path:'p10-face-qa/'+id+'-view-'+angle+'.png'});}
 
 }
 console.log('P12 fixture GLB reload, eye UV/position, beard morph inventory, female and full preservation passed');
 }finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
