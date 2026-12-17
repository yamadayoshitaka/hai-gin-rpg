import { chromium } from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1000,height:760},acceptDownloads:true});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:4173/building-studio.html');
 await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('3D変換完了'));
 for(const id of ['arch-assembly-bridge','arch-assembly-dam','arch-assembly-house','arch-assembly-tower','arch-assembly-castle']){
  await page.locator('#building').selectOption(id);await page.waitForFunction(()=>document.querySelector('#metrics').textContent.includes('3D同期済み'));
 }
 assert.ok(await page.locator('#parts').inputValue(),'part must be preselected');await page.locator('#position0').fill('1');await page.locator('#apply').click();assert.match(await page.locator('#metrics').innerText(),/3D未更新/);await page.locator('#convert').click();assert.match(await page.locator('#metrics').innerText(),/3D同期済み/);
 await page.locator('#save').click();assert.match(await page.locator('#status').innerText(),/下書き保存/);
 const exported=page.waitForEvent('download');await page.locator('#export').click();assert.equal((await exported).suggestedFilename(),'objects.json');
 const glb=page.waitForEvent('download');await page.locator('#glb').click();assert.equal((await glb).suggestedFilename(),'arch-assembly-castle.glb');
 await page.screenshot({path:'test-results/map-environment/building-studio.png',fullPage:true});assert.deepEqual(errors,[]);
}finally{await browser.close()}
