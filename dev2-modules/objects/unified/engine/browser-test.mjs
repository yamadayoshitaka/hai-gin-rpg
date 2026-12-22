import assert from 'node:assert/strict';
import {chromium} from 'playwright';
const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']});
try{
 const page=await browser.newPage({viewport:{width:750,height:920}});
 const errors=[];page.on('pageerror',e=>{errors.push(e.message);console.error('PAGE ERROR',e.message);});page.on('requestfailed',r=>console.error('REQUEST FAILED',r.url(),r.failure()));
 await page.goto(process.argv[2]||'http://127.0.0.1:8841/objects/unified/engine/');
 const ready=async()=>{try{await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('準備完了'),{},{timeout:30000});}catch(e){throw Error('Viewer ready failed: '+await page.locator('#status').textContent()+' / '+errors.join('; '),{cause:e});}};
 await ready();await page.locator('#sound').click();await page.waitForFunction(()=>document.querySelector('#audioStatus').textContent.includes('再生:'),{},{timeout:15000});
 const read=async()=>await page.locator('#readout').textContent();
 const position=async()=>Number((await read()).match(/位置 [^,]+, ([^,]+),/)[1]);
 await page.waitForTimeout(1000);let y=await position();await page.locator('[data-action=lift]').click();await page.waitForFunction(y=>Number(document.querySelector('#readout').textContent.match(/位置 [^,]+, ([^,]+),/)[1])>y+.7,y,{timeout:15000});
 await page.locator('[data-action=drop]').click();await page.waitForFunction(y=>Number(document.querySelector('#readout').textContent.match(/位置 [^,]+, ([^,]+),/)[1])<y+.25,y,{timeout:20000});
 await page.locator('[data-action=break]').click();await page.waitForFunction(()=>document.querySelector('#readout').textContent.includes('分離 1'),{},{timeout:15000});
 await page.locator('#asset').selectOption('BUILDING_DETAILED_001');await ready();await page.locator('#animate').click();await page.waitForTimeout(1100);await page.locator('#cutaway').check();
 await page.locator('#asset').selectOption('PERSON_RIGGED_HULL_001');await ready();assert(await page.locator('#clip option').count()>=3);await page.locator('#skeleton').check();await page.locator('#animate').click();await page.waitForTimeout(500);
 await page.screenshot({path:process.env.SR_SCREENSHOT||'browser-person.png'});assert.deepEqual(errors,[]);console.log('Browser actual GLB, audio playback promise, lifting/drop, part detach, building animation and rig display PASS');
}finally{await browser.close();}
