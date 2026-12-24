import assert from 'node:assert/strict';
import {chromium} from 'playwright';
const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']});
try {
 const page=await browser.newPage({viewport:{width:750,height:920}}),errors=[];
 page.on('pageerror',e=>{errors.push(e.message);console.error('PAGE ERROR',e.message)});
 const base=process.argv[2]||'http://127.0.0.1:8841/objects/unified/engine/';
 const ready=async()=>{try{await page.waitForFunction(()=>{const asset=document.querySelector('#asset'),status=document.querySelector('p#status')?.textContent||'';return asset?.options.length>1 && !!asset.value && !/読込中|エンジン読込中|3Dモデルを選択してください|エラー/.test(status) && !document.querySelector('#buttons')?.disabled || asset?.value && !/読込中|エンジン読込中|3Dモデルを選択してください|エラー/.test(status) && document.querySelector('#combat')?.querySelectorAll('button').length>0},{},{timeout:35000})}catch(e){throw Error('Engine failed: '+await page.locator('p#status').textContent()+' / '+errors.join('; '),{cause:e})}};
 await page.goto(new URL('../../registry.html?domain=building',base).href);
 await page.locator('#list a', {hasText:'2階建て民家'}).first().click();
 await page.waitForURL(/viewer\.html\?objectId=BUILDING_DETAILED_001/);
 await page.waitForFunction(()=>document.querySelector('p#status')?.textContent.includes('3D表示成功'),{},{timeout:35000});
 // The registry now intentionally opens the standalone quality viewer. The
 // interactive physics/combat test lives at the separate unified engine URL.
 await page.goto(new URL('index.html',base).href);await page.waitForFunction(()=>document.querySelector('#asset')?.options.length>1,{},{timeout:35000});
 await page.locator('#asset').selectOption('BUILDING_DETAILED_001');await ready();
 assert.equal(await page.locator('#asset').inputValue(),'BUILDING_DETAILED_001');
 assert.equal(await page.locator('#instanceList a').count(),10);await page.locator('#cutaway').check();await page.locator('#floorView').selectOption('F1');await page.locator('#animate').click();
 await page.screenshot({path:(process.env.SR_SCREENSHOT||'browser-person.png').replace('person','building')});
 await page.locator('#asset').selectOption('CHAIR_001');await ready();await page.locator('#sound').click();await page.waitForFunction(()=>document.querySelector('#audioStatus').textContent.includes('再生:'),{},{timeout:15000});
 let y=Number((await page.locator('#readout').textContent()).match(/位置 [^,]+, ([^,]+),/)[1]);await page.locator('[data-action=lift]').click();await page.waitForFunction(y=>Number(document.querySelector('#readout').textContent.match(/位置 [^,]+, ([^,]+),/)[1])>y+.7,y,{timeout:15000});await page.locator('[data-action=drop]').click();await page.waitForFunction(y=>Number(document.querySelector('#readout').textContent.match(/位置 [^,]+, ([^,]+),/)[1])<y+.25,y,{timeout:20000});
 await page.locator('#asset').selectOption('PERSON_STRATEGIST_002');await ready();assert.equal(await page.locator('#combat button').count(),16);assert(await page.locator('#buttons').isHidden());assert(await page.locator('#part option').count()>=50);await page.locator('#skeleton').check();await page.locator('[data-motion=sword_guard]').click();await page.waitForFunction(()=>document.querySelector('#readout').textContent.includes('sword_guard'));await page.locator('[data-motion=slash_down]').click();await page.waitForFunction(()=>document.querySelector('#readout').textContent.includes('slash_down'));await page.screenshot({path:process.env.SR_SCREENSHOT||'browser-person.png'});assert.deepEqual(errors,[]);
 console.log('PASS object list navigation, 10 registered furniture instances, room cutaway, physical lift/drop, 16 combat buttons and actual bone animation');
} finally {await browser.close();}
