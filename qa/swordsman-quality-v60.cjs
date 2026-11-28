const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
(async()=>{
 const {candidate,score,DEFAULTS,ATTACKS}=await import('../src/swordsman-quality-v60.mjs');
 const out='quality-review';fs.mkdirSync(out,{recursive:true});
 const report={version:'6.2.1-review',goal:1000,attempted:0,accepted:0,history:[],coverage:{},gate:'NOT_RUN',limitations:['Reference image similarity and real face GLB not evaluated','No artist-level mesh regeneration','Optimization is limited to three combat parameters','Static GLB only']};
 const save=()=>fs.writeFileSync(out+'/quality-report.json',JSON.stringify(report,null,2));
 const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
  const page=await browser.newPage({viewport:{width:1200,height:900}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',route=>route.fulfill({path:path.resolve('node_modules/three',new URL(route.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
  await page.goto('http://127.0.0.1:8791/body-action-studio.html',{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>window.__bodyActionAudit?.().ready,{},{timeout:60000});
  await page.selectOption('#sex','female');await page.selectOption('#equipJob','swordsman');await page.selectOption('#equipWeapon','steel_sword');await page.selectOption('#equipOutfit','plate');
  await page.waitForFunction(()=>window.__bodyActionAudit?.().equipment.parts.includes('sabaton_toe_r'),{},{timeout:60000});
  await page.locator('#combatVoice').uncheck();await page.locator('#targetDistance').fill('1.25');await page.selectOption('#opponentMode','static');await page.locator('#twoHand').check();await page.evaluate(()=>window.__qualityFreeze());
  async function capture(view,file){const data=await page.evaluate(v=>window.__qualityCapture(v),view);assert(data.startsWith('data:image/png;base64,'),'invalid PNG capture');const png=Buffer.from(data.split(',')[1],'base64');assert(png.length>1000&&png.readUInt32BE(0)===0x89504e47&&png.readUInt32BE(16)>0&&png.readUInt32BE(20)>0,'invalid PNG');fs.writeFileSync(out+'/'+file,png);console.log('Captured',file,png.length);}
  const preflight=await page.evaluate(()=>['idle','walk','run','fall_front','fall_back','recover','talk'].map(id=>window.__qualityBasic(id,.45)));assert(preflight.every(x=>x.finite),'basic motion preflight');assert.deepEqual(errors,[],'browser preflight');report.preflight=preflight;save();
  const training=[['step_slash',.54],['jump_slash',.55],['thrust',.54],['slash_horizontal',.54],['double_slash',.70],['riposte',.69]];
  async function evaluate(params,phases){
   const rows=await page.evaluate(({params,phases})=>phases.map(([id,u])=>{const a=window.__qualitySample(id,u,params);return {id,u,distance:a.distance,grip:a.gripError,sole:Math.max(0,...a.feet.filter(f=>f.contact).map(f=>Math.abs(f.soleError))),hit:a.hit,root:a.rootPosition,blade:a.blade,hand:a.handSide}}),{params,phases});
   const valid=rows.every(r=>Number.isFinite(r.distance)&&Number.isFinite(r.grip)&&Number.isFinite(r.sole));
   return {params,rows,score:valid?score(rows):Infinity};
  }
  const baseline=await evaluate(DEFAULTS,training);report.baseline=baseline;let best=baseline;const start=Date.now();
  for(let i=1;i<=1000;i++){
   if(Date.now()-start>45*60*1000){report.stopReason='time budget';break}
   const c=await evaluate(candidate(i),training);report.attempted=i;
   const accepted=Number.isFinite(c.score)&&c.score<best.score-1e-8;
   if(accepted){best=c;report.accepted++;report.best=best}
   report.history.push({i,params:c.params,score:Number.isFinite(c.score)?c.score:null,accepted});
   if(i%25===0){console.log('candidate',i,'best',best.score);save()}
  }
  report.best=best;save();
  // Held-out attack and return validation, both hands; reject any per-action regression.
  const validation=ATTACKS.flatMap(id=>[.43,.54,.63,1].map(u=>[id,u]));
  let pass=true;
  for(const hand of ['r','l']){
   await page.selectOption('#equipHand',hand);await page.waitForFunction(h=>window.__bodyActionAudit()?.equipment.hand===h&&window.__bodyActionAudit().equipment.weaponAttached,hand);
   const before=await evaluate(DEFAULTS,validation),after=await evaluate(best.params,validation);assert(after.rows.every(r=>r.hand===hand),'hand side not applied '+hand);
   const perAction=ATTACKS.map(id=>{const a=after.rows.filter(r=>r.id===id&&r.u<1),b=before.rows.filter(r=>r.id===id&&r.u<1),d=Math.min(...a.map(r=>r.distance)),old=Math.min(...b.map(r=>r.distance));return {id,distance:d,baselineDistance:old,grip:Math.max(...a.map(r=>r.grip)),sole:Math.max(...a.map(r=>r.sole)),returned:after.rows.filter(r=>r.id===id&&r.u===1).every(r=>Math.hypot(r.root[0],r.root[2])<.001)}});
   const ok=perAction.every(x=>x.distance<=.12&&x.distance<=x.baselineDistance+.015&&x.grip<=.035&&x.sole<=.025&&x.returned);
   report.coverage[hand]={before:before.score,after:after.score,perAction,pass:ok};pass&&=ok;save();
  }
  await page.selectOption('#equipHand','r');await page.waitForFunction(()=>window.__bodyActionAudit()?.equipment.hand==='r'&&window.__bodyActionAudit().equipment.weaponAttached);
  const daily=['idle','walk','run','sit','stand_up','turn','talk','listen','greet','explain','think','surprise','laugh','hit_light','hit_heavy','hit_side','hit_back','knockback','kneel','fall_front','fall_back','recover','recover_prone','defeated','draw_sword','sheathe_sword'];
  report.coverage.basic=await page.evaluate(ids=>ids.map(id=>({id,frames:[0,.2,.4,.6,.8,1].map(u=>window.__qualityBasic(id,u))})),daily);
  assert(report.coverage.basic.every(a=>a.frames.every(f=>f.finite)));
  report.coverage.weaponActions=await page.evaluate(()=>['draw_sword','sheathe_sword','defeated'].map(id=>{window.__qualityBasic(id,.65);return {id,...window.__bodyActionAudit().equipment}}));assert(report.coverage.weaponActions.every(x=>x.weaponPosition?.every(Number.isFinite)&&x.weaponMode===x.id));report.coverage.armor=await page.evaluate(()=>window.__bodyActionAudit().equipment);assert(report.coverage.armor.parts.includes('belt_buckle_0'));assert(report.coverage.armor.parts.includes('chest_engraving_1_0'));
  report.errors=errors;report.metricGate=pass&&errors.length===0&&report.attempted===1000?'PASS':'FAIL';report.captureGate='PENDING';save();
  await page.locator('#targetOn').uncheck();
  for(const [id,u] of [['ready_sword',1],['step_slash',.54],['jump_slash',.55]]){
   await page.evaluate(({id,u,params})=>window.__qualitySample(id,u,params),{id,u,params:best.params});
   for(const view of ['front','side','back','hand']){await capture(view,id+'_'+view+'.png')}
   if(id==='ready_sword'){const bytes=await page.evaluate(async()=>Array.from(new Uint8Array(await window.__exportReviewPose())));const b=Buffer.from(bytes);assert.equal(b.toString('ascii',0,4),'glTF');assert.equal(b.readUInt32LE(8),b.length);fs.writeFileSync(out+'/female_v60_review_POSE.glb',b)}
  }
  for(const id of ['fall_front','fall_back','recover','recover_prone','defeated','talk','draw_sword','sheathe_sword']){await page.evaluate(id=>window.__qualityBasic(id,.65),id);await capture('side',id+'_side.png')}
  report.errors=errors;report.metricGate=pass&&errors.length===0&&report.attempted===1000?'PASS':'FAIL';report.captureGate='PASS';report.gate='MANUAL_VISUAL_REVIEW_REQUIRED';save();
  fs.writeFileSync(out+'/candidate-params.json',JSON.stringify(best.params,null,2));
  console.log('Candidates:',report.attempted,'accepted:',report.accepted,'metric gate:',report.metricGate);
  if(report.metricGate!=='PASS')process.exitCode=1;
 }catch(e){report.error=String(e.stack||e);if(report.captureGate==='PENDING')report.captureGate='FAIL';else report.metricGate='FAIL';save();throw e}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
