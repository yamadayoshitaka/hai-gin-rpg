import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
const out='test-results/capital-runtime';
await mkdir(out,{recursive:true});
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try {
 const page=await browser.newPage({viewport:{width:800,height:450}});
 const errors=[],legacyRequests=[],failedRequests=[];page.on('pageerror',e=>errors.push(e.message));page.on('requestfailed',r=>failedRequests.push({url:r.url(),error:r.failure()?.errorText}));page.on('response',r=>{if(r.status()>=400)failedRequests.push({url:r.url(),status:r.status()})});await page.route(/\/world-preview\//,route=>{legacyRequests.push(route.request().url());return route.abort()});
 try {
 await page.goto('http://127.0.0.1:4173/map-studio.html?capital=celestia-capital&mode=world');
 await page.locator('#world3d').waitFor({state:'visible',timeout:180000});
 await page.locator('#worldBoot').waitFor({state:'hidden',timeout:180000});
 await page.screenshot({path:out+'/before.png'});
 await page.keyboard.down('w');await page.waitForTimeout(3000);await page.keyboard.up('w');
 await page.screenshot({path:out+'/after.png'});
 const hud=await page.locator('#fieldLocation').boundingBox();
 const report={errors,hud,legacyRequests,failedRequests,scope:'actual game page startup and keyboard input smoke; displacement, stairs and transition not yet asserted'};
 await writeFile(out+'/report.json',JSON.stringify(report,null,2));
 assert.deepEqual(errors,[]);assert.deepEqual(legacyRequests,[],'legacy world dependency forbidden');assert.ok(hud&&hud.x<400&&hud.y<225,'location HUD must be on upper left');
 }catch(e){await page.screenshot({path:out+'/failure.png'}).catch(()=>{});const status=await page.locator('#worldBootStatus').textContent().catch(()=>null);await writeFile(out+'/failure.json',JSON.stringify({error:String(e),errors,status,legacyRequests,failedRequests,url:page.url()},null,2));console.error({errors,status,legacyRequests,failedRequests});throw e;}
}finally{await browser.close()}
