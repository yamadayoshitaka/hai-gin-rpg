import assert from 'node:assert/strict';
import {chromium} from 'playwright';

// DEV2 source of truth currently contains only candidate GLBs. Do not assume
// retired buildings, chairs or characters still exist in the common registry.
const browser=await chromium.launch({headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try {
 const page=await browser.newPage({viewport:{width:750,height:920}});
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 const base=process.argv[2]||'http://127.0.0.1:8841/objects/unified/engine/';
 await page.goto(new URL('../../registry.html',base).href);
 await page.waitForFunction(()=>/件（全登録対象／未承認レビュー対象/.test(document.querySelector('#status')?.textContent||'')||/読込失敗:/.test(document.querySelector('#status')?.textContent||''),{},{timeout:35000});
 const loadedStatus=await page.locator('#status').textContent();
 assert.match(loadedStatus,/件（全登録対象／未承認レビュー対象/,'Object registry must finish loading: '+loadedStatus);
 const status=await page.locator('#status').textContent();
 const links=page.locator('#list a[href*="viewer.html?objectId="]');
 assert(await links.count()>0,'Registered candidate quality-viewer links must exist');
 const target=await links.first().getAttribute('href');
 assert(target && target.includes('view=quality'),'Inventory must open standalone quality review');
 await links.first().click();
 await page.waitForURL(/viewer\.html\?objectId=/,{timeout:15000});
 await page.waitForFunction(()=>!/起動中|登録情報を取得しています/.test(document.querySelector('#status')?.textContent||''),{},{timeout:35000});
 const review=await page.locator('#review-mode').textContent();
 assert(/2D配置禁止|写実品質審査/.test(review),'Unapproved candidates cannot be placed into 2D');
 assert(!/合格・2D配置可能/.test(review),'Candidate preview must not masquerade as approved');
 await page.screenshot({path:(process.env.SR_SCREENSHOT||'browser-person.png').replace('person','building')});
 assert.deepEqual(errors,[],'No uncaught browser errors');
 console.log('PASS inventory '+status+' → registered individual GLB quality viewer; unapproved candidates remain unplaceable');
} finally {await browser.close();}
