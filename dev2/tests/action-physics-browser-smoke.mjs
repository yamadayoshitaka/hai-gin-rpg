// Real existing studio and field, using the same generated GLB; no mocks.
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {writeFile,mkdir} from 'node:fs/promises';
import {join} from 'node:path';
const {chromium}=await import(process.env.PLAYWRIGHT_MODULE?pathToFileURL(process.env.PLAYWRIGHT_MODULE).href:'playwright');
const browser=await chromium.launch({headless:true,...(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{}),args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--no-sandbox']});
const base=process.env.DEV2_QA_URL||'http://127.0.0.1:8765',evidence=process.env.DEV2_QA_EVIDENCE||'/tmp/dev2-walk-browser-evidence';
await mkdir(evidence,{recursive:true});
const p=await browser.newPage({viewport:{width:393,height:852},deviceScaleFactor:1,isMobile:true,hasTouch:true});
const report={checks:[],errors:[]};
p.on('pageerror',e=>report.errors.push(e.message));
try{
 await p.goto(base+'/action-management.html?profile=test',{waitUntil:'domcontentloaded'});
 for(const id of ['fall','land','down','recover','swim','dive','drown']){
  const button=p.locator('button[data-action-id="'+id+'"]');
  await button.waitFor({timeout:120000});assert.ok(await button.isEnabled(),id+' missing actual assigned clip');
  await button.click();
  await p.waitForFunction(id=>{const d=document.querySelector('#canvas')?.dataset;return (d?.clipName||'').toLowerCase()===id&&Number(d.clipTime)>.03},id,{timeout:30000});
  report.checks.push('existing pawn actual clip '+id);
 }
 await p.locator('#stop-action').click();
 await p.screenshot({path:join(evidence,'action-management-real-clips.png'),timeout:30000});
 await p.goto(base+'/erindor-walk-prototype.html?qa=1&x=2&z=2',{waitUntil:'domcontentloaded'});
 await p.waitForFunction(()=>{const d=document.querySelector('#direction-status')?.dataset;return d?.modelReady==='true'&&d.swimming==='true'&&['swim','swim_tread'].includes(d.activeAction)},null,{timeout:120000});
 report.checks.push('actual field registered swim or idle tread clip');
 await p.keyboard.down('Space');
 await p.waitForFunction(()=>{const d=document.querySelector('#direction-status')?.dataset;return d?.activeAction==='dive'&&Number(d.underwaterSeconds)>1},null,{timeout:30000});
 await p.keyboard.up('Space');
 await p.waitForFunction(()=>{const d=document.querySelector('#direction-status')?.dataset;return d?.faceSubmerged==='false'&&Number(d.underwaterSeconds)===0},null,{timeout:30000});
 report.checks.push('dive clip, surface reset');
 await p.keyboard.down('Space');
 await p.waitForFunction(()=>{const d=document.querySelector('#direction-status')?.dataset;return Number(d?.underwaterSeconds)>=30&&Number(d.hp)===0&&d.activeAction==='drown'},null,{timeout:120000});
 await p.keyboard.up('Space');
 report.checks.push('30 second death with actual drown clip');
 await p.screenshot({path:join(evidence,'field-drown.png'),timeout:30000});
 assert.deepEqual(report.errors,[]);
 report.pass=true;
}catch(e){report.pass=false;report.failure=String(e.stack||e);try{report.state=await p.evaluate(()=>({action:document.querySelector('#canvas')?.dataset.clipName,field:{...document.querySelector('#direction-status')?.dataset},status:document.querySelector('#status')?.textContent}))}catch{};throw e}
finally{await writeFile(join(evidence,'action-physics-report.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));await browser.close()}
