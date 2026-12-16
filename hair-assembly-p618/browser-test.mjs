import {chromium} from 'playwright';import assert from 'node:assert/strict';
const browser=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{const page=await browser.newPage({viewport:{width:393,height:851}});const errors=[];page.on('pageerror',e=>errors.push(String(e)));
await page.goto(process.argv[2]);await page.waitForFunction(()=>window.p618Ready===true,{timeout:90000});
for(const part of ['fringe','braid','bun','assembly']){await page.selectOption('#mode',part);await page.waitForFunction(k=>document.querySelector('#status').textContent.includes(k==='assembly'?'装着モデル':'独立パーツ'),part);await page.waitForTimeout(500)}
for(const v of ['front','left','right','rear','crown']){await page.click('[data-view="'+v+'"]');await page.waitForTimeout(150)}
await page.locator('#head').uncheck();await page.locator('#head').check();assert.equal(errors.length,0,errors.join('\n'));
assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));await page.screenshot({path:process.argv[3],fullPage:true});
}finally{await browser.close()}
