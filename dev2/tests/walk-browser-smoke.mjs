// Real Chromium, real production HTML/JSON/GLB modules and synthetic mobile input.
// Run against an HTTP root containing the DEV2 publish payload. No rendering mocks.
import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
const {chromium}=await import(process.env.PLAYWRIGHT_MODULE?pathToFileURL(process.env.PLAYWRIGHT_MODULE).href:'playwright');
const base=process.env.DEV2_QA_URL||'http://127.0.0.1:8765';
const evidence=process.env.DEV2_QA_EVIDENCE||'/tmp/dev2-walk-browser-evidence';
await mkdir(evidence,{recursive:true});
const browser=await chromium.launch({
 headless:true,
 ...(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{}),
 args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--no-sandbox']
});
const report={checks:[],errors:[],networkWarnings:[]};
const ctx=await browser.newContext({viewport:{width:393,height:852},deviceScaleFactor:1,isMobile:true,hasTouch:true});
const page=await ctx.newPage();
page.setDefaultTimeout(30000);
page.on('pageerror',e=>report.errors.push(e.message));
page.on('requestfailed',r=>report.networkWarnings.push(r.url()+': '+r.failure()?.errorText));
await page.addInitScript(()=>{
 try {
  if(!sessionStorage.getItem('walk-browser-qa-init')){
   localStorage.setItem('sr-commander-movement-test','{"horizontalSign":-1,"verticalSign":-1,"modelForwardOffsetDeg":0}');
   localStorage.setItem('sr-commander-movement-schema','3');
   localStorage.setItem('sr-radar-mode','near');
   sessionStorage.setItem('walk-browser-qa-init','1');
  }
 }catch{}
});
const session=await ctx.newCDPSession(page);
const status=page.locator('#direction-status');
async function snapshot(){
 const d=await status.evaluate(el=>({...el.dataset}));
 return Object.fromEntries(Object.entries(d).map(([k,v])=>[k,v==='true'?true:v==='false'?false:Number(v)]));
}
const near=(a,b,eps=.015)=>assert.ok(Math.abs(a-b)<eps,`${a} != ${b}`);
function verifyOrientation(s){
 assert.equal(s.modelReady,true);
 assert.ok(s.renderCalls>0);
 near(s.cameraForwardX,Math.sin(s.viewHeading));near(s.cameraForwardZ,-Math.cos(s.viewHeading));
 near(s.modelForwardX,Math.sin(s.bodyHeading));near(s.modelForwardZ,-Math.cos(s.bodyHeading));
}
async function touch(type,points){
 await session.send('Input.dispatchTouchEvent',{type,touchPoints:points});
}
async function moveStick(dx,dy,name){
 const r=await page.locator('#stick').boundingBox();assert.ok(r);
 const x=r.x+r.width/2,y=r.y+r.height/2,before=await snapshot();
 await touch('touchStart',[{x,y,id:1}]);
 await touch('touchMove',[{x:x+dx,y:y+dy,id:1}]);
 await page.waitForFunction(({x,z})=>{
  const d=document.querySelector('#direction-status')?.dataset;
  return d&&d.moving==='true'&&Math.hypot(Number(d.x)-x,Number(d.z)-z)>3;
 },{x:before.x,z:before.z},{timeout:30000});
 const moving=await snapshot();
 await touch('touchEnd',[]);
 await page.waitForFunction(()=>document.querySelector('#direction-status')?.dataset.moving==='false');
 const after=await snapshot(),mx=after.x-before.x,mz=after.z-before.z,length=Math.hypot(mx,mz);
 // Input is DOM screen vector; project actual world displacement through
 // the actual rendered camera bearing, not through a model Euler rotation.
 const vx=mx*Math.cos(before.viewHeading)+mz*Math.sin(before.viewHeading);
 const vy=-mx*Math.sin(before.viewHeading)+mz*Math.cos(before.viewHeading);
 near(vx/length,dx/Math.hypot(dx,dy),.08);
 near(vy/length,dy/Math.hypot(dx,dy),.08);
 near(Math.sin(after.bodyHeading),mx/length,.08);near(-Math.cos(after.bodyHeading),mz/length,.08);
 verifyOrientation(moving);verifyOrientation(after);
 report.checks.push({name,before,moving,after});
 // Avoid synchronous GPU readback between consecutive CDP touch events.
 // Capture once at the final stable map state instead.
 report.checks.push({name:'evidence-deferred-'+name});
}
async function captureEvidence(name){
 try { await page.screenshot({path:join(evidence,name),timeout:4000,animations:'allow'}); }
 catch(e) { report.networkWarnings.push('Optional screenshot '+name+': '+String(e.message||e)); }
}
async function tap(x,y){await touch('touchStart',[{x,y,id:1}]);await touch('touchEnd',[]);}
try {
 await page.goto(base+'/erindor-walk-prototype.html?qa=1&x=5248&z=2688',{waitUntil:'domcontentloaded',timeout:120000});
 await page.waitForFunction(()=>document.querySelector('#direction-status')?.dataset.modelReady==='true'&&Number(document.querySelector('#direction-status').dataset.renderCalls)>0,null,{timeout:120000});
 await page.waitForFunction(()=>document.querySelector('#performance')?.textContent.includes('地形 15/15'),null,{timeout:120000});
 await page.waitForFunction(()=>document.documentElement.dataset.vegetationReady==='true',null,{timeout:120000});
 const start=await snapshot();verifyOrientation(start);assert.ok(start.renderCalls<1500,'draw call regression '+start.renderCalls);near(start.viewHeading,0);near(start.bodyHeading,0);near(start.x,5248);near(start.z,2688);
 assert.equal(await page.evaluate(()=>localStorage.getItem('sr-commander-movement-test')),null);
 assert.equal(await page.evaluate(()=>localStorage.getItem('sr-commander-movement-schema')),'4');
 // Initial screenshot is optional and can stall software WebGL before touch QA.
 report.checks.push({name:'00-real-model-and-initial-north',start});
 await moveStick(0,-43,'01-north');
 await moveStick(43,0,'02-east');
 await moveStick(0,43,'03-south');
 await moveStick(-43,0,'04-west');
 // A user swipe on the right-side scene rotates only camera bearing.
 const orbitStart=await snapshot(),px=275,py=440;
 await touch('touchStart',[{x:px,y:py,id:1}]);
 await touch('touchMove',[{x:px+90,y:py,id:1}]);await touch('touchEnd',[]);
 await page.waitForFunction(h=>Number(document.querySelector('#direction-status').dataset.viewHeading)>h+.25,orbitStart.viewHeading);
 const orbit=await snapshot();verifyOrientation(orbit);
 near(orbit.bodyHeading,orbitStart.bodyHeading);near(orbit.x,orbitStart.x);near(orbit.z,orbitStart.z);
 near(orbit.radarHeading,orbit.viewHeading);
 report.checks.push({name:'05-orbit-no-avatar-translation',orbitStart,orbit});
 await moveStick(0,-43,'06-forward-after-orbit');
 // Double-tap toggles near camera-up to far north-up and back.
 const radar=await page.locator('#radar').boundingBox();assert.ok(radar);
 const rx=radar.x+radar.width/2,ry=radar.y+radar.height/2;
 const radarHit=await page.evaluate(([x,y])=>{const e=document.elementFromPoint(x,y);return {tag:e?.tagName,id:e?.id,closestPanel:Boolean(e?.closest('#radar-panel'))}},[rx,ry]);
  report.radarHit=radarHit;assert.ok(radarHit.closestPanel,'Radar center is obscured by '+JSON.stringify(radarHit));
  // Dispatch the physical touch timestamps explicitly. Software rendering can
  // delay each CDP response by >1 second; that is not a physical tap interval.
  // The production event handler still uses the original 900ms threshold.
  const tapStart=Date.now()/1000;
  for(const [type,offset] of [['touchStart',0],['touchEnd',.04],['touchStart',.16],['touchEnd',.20]]){
   await session.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchStart'?[{x:rx,y:ry,id:1}]:[],timestamp:tapStart+offset});
  }
 await page.waitForFunction(()=>Math.abs(Number(document.querySelector('#direction-status').dataset.radarHeading))<1e-8,null,{timeout:8000});
 const tapTiming=await page.locator('#radar-panel').evaluate(e=>({...e.dataset}));report.radarTouchTiming=tapTiming;
 assert.ok(Number(tapTiming.lastTouchInterval)>=0&&Number(tapTiming.lastTouchInterval)<900,'actual touch timestamp interval not respected');
 const far=await snapshot();near(far.radarHeading,0);await captureEvidence('07-far-north-up.png');
 report.checks.push({name:'07-far-north-up',far});
 // Keyboard right arrow follows same bearing convention and idle body stays unchanged.
 const keyStart=await snapshot();await page.keyboard.down('ArrowRight');
 await page.waitForFunction(h=>Number(document.querySelector('#direction-status').dataset.viewHeading)>h+.15,keyStart.viewHeading);
 await page.keyboard.up('ArrowRight');
 const keyEnd=await snapshot();near(keyEnd.bodyHeading,keyStart.bodyHeading);assert.ok(keyEnd.viewHeading>keyStart.viewHeading);
 verifyOrientation(keyEnd);
 report.checks.push({name:'08-keyboard-orbit',keyStart,keyEnd});
 // Warp from actual position back to the 2D sector map without reflecting Z.
 const before=await snapshot();
 await page.locator('#warp').click();
 await page.waitForURL('**/erindor-2d.html?*');
 const url=new URL(page.url());near(Number(url.searchParams.get('x')),before.x);near(Number(url.searchParams.get('z')),before.z);
 await page.waitForFunction(()=>document.querySelector('#info')?.textContent.startsWith('ERD-L-'));
 const expected='ERD-L-'+String(Math.floor(before.z/256)*40+Math.floor(before.x/256)+1).padStart(4,'0');
 assert.ok((await page.locator('#info').textContent()).startsWith(expected));
 await captureEvidence('09-map-warp.png');
 report.checks.push({name:'09-map-warp',expected,info:await page.locator('#info').textContent()});
 assert.deepEqual(report.errors,[],'Browser page errors');
 report.pass=true;
} catch(e) {
 report.pass=false;report.failure=String(e.stack||e);
 try { report.failureState=await page.evaluate(()=>({direction:{...document.querySelector('#direction-status')?.dataset},performance:document.querySelector('#performance')?.textContent,radarPanel:document.querySelector('#radar-panel')?.getBoundingClientRect().toJSON(),radarHit:document.elementFromPoint(320,130)?.outerHTML?.slice(0,250),radarDataset:{...document.querySelector('#radar-panel')?.dataset},radarStorage:localStorage.getItem('sr-radar-mode')})); } catch {}
 // Preserve JSON diagnostic state even if the renderer/browser has crashed.
 throw e;
} finally {
 await writeFile(join(evidence,'report.json'),JSON.stringify(report,null,2)+'\n');
 console.log(JSON.stringify({pass:report.pass,checks:report.checks.map(c=>c.name),errors:report.errors,networkWarnings:report.networkWarnings,failure:report.failure},null,2));
 await browser.close();
}
