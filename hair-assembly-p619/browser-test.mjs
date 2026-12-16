import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch({headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:390,height:844}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(process.argv[2]);await page.waitForFunction(()=>window.p619Ready===true,{timeout:120000});
 for(const value of await page.locator('#mode option').evaluateAll(a=>a.map(o=>o.value).filter(v=>v!=='assembly'))){
   await page.selectOption('#mode',value);await page.waitForFunction(()=>document.querySelector('#status').textContent.startsWith('独立パーツ'));
   await page.waitForTimeout(250);
 }
 await page.selectOption('#mode','assembly');await page.waitForFunction(()=>document.querySelector('#status').textContent==='装着状態');
 await page.screenshot({path:process.argv[3]});assert.deepEqual(errors,[]);
}finally{await browser.close()}
