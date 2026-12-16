import assert from 'node:assert/strict';import fs from 'node:fs';import {chromium} from 'playwright';
const url=process.argv[2]||'http://127.0.0.1:8765/',out=process.argv[3]||'/tmp/p615-browser';
fs.mkdirSync(out,{recursive:true});
const browser=await chromium.launch({headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1280,height:900},acceptDownloads:true});
 page.setDefaultTimeout(90000);const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(url,{waitUntil:'networkidle'});await page.waitForFunction(()=>document.querySelector('#score').textContent!=='—'&&!document.querySelector('#fit').disabled);
 const scores={};for(const [id,min] of [['fringe',.85],['braid',.78],['bun',.84]]){
  if(id!=='fringe')await page.locator('#part').selectOption(id);
  await page.waitForFunction(()=>document.querySelector('#score').textContent!=='—'&&!document.querySelector('#fit').disabled);
  const score=parseFloat(await page.locator('#score').innerText())/100,stats=await page.locator('#stats').innerText();scores[id]={score,stats};
  console.log('P615_BROWSER',id,score,stats);assert(score>=min,id+' actual renderer score regression');assert(stats.includes('辺検査合格'),id+' closure');
  await page.locator('#side').click();await page.screenshot({path:out+'/'+id+'-side.png'});await page.locator('#front').click();
  const [d]=await Promise.all([page.waitForEvent('download'),page.locator('#export').click()]);const glb=out+'/'+id+'.glb';await d.saveAs(glb);const b=fs.readFileSync(glb);assert.equal(b.readUInt32LE(0),0x46546c67);assert.equal(b.readUInt32LE(4),2);assert.equal(b.readUInt32LE(8),b.length);
 }
 await page.locator('#part').selectOption('lucia-front');await page.waitForFunction(()=>document.querySelector('#referenceNote').style.display==='grid');assert(await page.locator('#fit').isDisabled());
 await page.setViewportSize({width:412,height:860});await page.locator('#part').selectOption('fringe');await page.waitForFunction(()=>!document.querySelector('#fit').disabled);assert(!(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)),'mobile horizontal overflow');
 await page.screenshot({path:out+'/mobile.png',fullPage:true});
 const before=parseFloat(await page.locator('#score').innerText());await page.locator('#fit').click();await page.waitForFunction(()=>!document.querySelector('#fit').disabled,{},{timeout:180000});const after=parseFloat(await page.locator('#score').innerText());assert(after>=before-.11,'fitting must retain the previous visible score');console.log('P615_BROWSER_REGRESSION',before,after);
 assert.deepEqual(errors,[]);fs.writeFileSync(out+'/browser-audit.json',JSON.stringify({scores,before,after,errors},null,2));
}finally{await browser.close()}
