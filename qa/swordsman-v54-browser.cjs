const {chromium}=require('playwright');const assert=require('node:assert/strict');const path=require('node:path');const fs=require('node:fs');
(async()=>{const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const dir='review-output';fs.mkdirSync(dir,{recursive:true});const reports=[];try{
 const page=await browser.newPage({viewport:{width:1200,height:900},acceptDownloads:true});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',route=>route.fulfill({path:path.resolve('node_modules/three',new URL(route.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.goto('http://127.0.0.1:8791/body-action-studio.html',{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>window.__bodyActionAudit?.().ready,{},{timeout:60000});
 await page.locator('#combatVoice').uncheck();await page.locator('#autoChant').uncheck();
 for(const sex of ['female','male']){
 await page.selectOption('#sex',sex);await page.waitForFunction(s=>window.__bodyActionAudit?.().ready&&window.__bodyActionAudit().sex===s,sex,{timeout:60000});
 await page.selectOption('#equipJob','swordsman');await page.selectOption('#equipWeapon','steel_sword');await page.selectOption('#equipOutfit','plate');
 await page.waitForFunction(()=>window.__bodyActionAudit?.().equipment.parts.includes('sabaton_toe_r'),{},{timeout:60000});
 const a=await page.evaluate(()=>window.__bodyActionAudit());for(const p of ['gorget','chest','backplate','waist','fauld_3','tasset_l_0','tasset_r_2','belt_upper','belt_lower','front_cloth','back_cloth','side_cloth_l','side_cloth_r','poleyn_l','poleyn_r','sabaton_toe_l','sabaton_toe_r','sole_contact_l_heel','sole_contact_r_toe','scabbard','weapon'])assert(a.equipment.parts.includes(p),'missing '+p);
 assert.equal(a.equipment.fingerPlates,30);
 for(const hand of ['r','l']){
 await page.selectOption('#equipHand',hand);await page.waitForFunction(h=>window.__bodyActionAudit()?.equipment.hand===h&&window.__bodyActionAudit().equipment.parts.includes('sabaton_toe_r'),hand,{timeout:60000});
 for(const [action,detail] of [['ready_sword','focus'],['sword_guard','clench'],['parry','clench'],['retreat_guard','clench'],['riposte','attack'],['hit_react','pain'],['victory','relief']]){
 await page.click('[data-action='+action+']');await page.waitForFunction(id=>window.__bodyActionAudit()?.combat?.id===id&&window.__bodyActionAudit().combat.phase>.72,action,{timeout:15000});await page.click('#pause');await page.waitForTimeout(100);
 const v=await page.evaluate(()=>window.__bodyActionAudit());assert(v.finite);assert.equal(v.expression.detail,detail);assert(v.combat.feet.some(f=>f.contact));assert(v.combat.feet.every(f=>Number.isFinite(f.soleError)));reports.push({sex,hand,action,feet:v.combat.feet,expression:v.expression});
 if(hand==='r'){for(const view of ['front','side','back']){await page.click('[data-view='+view+']');await page.waitForTimeout(250);await page.locator('#stage').screenshot({path:dir+'/'+sex+'_'+action+'_'+view+'.png'})}
 if(action==='ready_sword'){const bytes=await page.evaluate(async()=>Array.from(new Uint8Array(await window.__exportReviewPose())));const glb=Buffer.from(bytes);assert.equal(glb.toString('ascii',0,4),'glTF');assert.equal(glb.readUInt32LE(8),glb.length);fs.writeFileSync(dir+'/'+sex+'_swordsman_v54_POSE.glb',glb);}}
 }}
 }
 assert.deepEqual(errors,[]);const max=Math.max(...reports.flatMap(r=>r.feet.filter(f=>f.contact).map(f=>Math.abs(f.soleError))));console.log('Maximum supporting foot error (m):',max);assert(max<.025,'supporting foot error exceeds 25 mm');
 }finally{fs.writeFileSync(dir+'/audit.json',JSON.stringify(reports,null,2));await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
