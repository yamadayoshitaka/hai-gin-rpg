// Same-runner baseline/candidate comparison; software WebGL is a relative regression gate,
// not a substitute for the Pixel 8a acceptance measurement.
import {chromium} from 'playwright';
import fs from 'node:fs/promises';
import {writeFileSync} from 'node:fs';
const [url,output,baseline]=process.argv.slice(2);
const quality=process.env.WORLD_PERF_QUALITY==='2'?'2':'1';
const report={environment:'same GitHub runner, Chromium SwiftShader, 411x915, fixed quality '+quality,quality,target:{workloadReductionPercent:50},profiles:[],errors:[],violations:[]};
let browser,phase='startup';
const save=()=>writeFileSync(output,JSON.stringify(report,null,2));
const progress=(name)=>{phase=name;report.phase=name;save();console.log('[world-perf] '+name);};
const bounded=async(name,ms,fn)=>{progress(name);let timer;try{return await Promise.race([Promise.resolve().then(fn),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('Timed out: '+name)),ms);})]);}finally{clearTimeout(timer);}};
const watchdog=setTimeout(()=>{report.errors.push('Hard watchdog expired: '+phase);save();console.error(JSON.stringify(report));process.exit(1);},25*60*1000);
const interrupted=()=>{report.errors.push('Interrupted: '+phase);save();process.exit(1);};
process.once('SIGTERM',interrupted);process.once('SIGINT',interrupted);
const quantile=(a,q)=>{a=a.filter(Number.isFinite).sort((x,y)=>x-y);return a.length?a[Math.floor((a.length-1)*q)]:null;};
try{
 browser=await bounded('launch browser',60000,()=>chromium.launch({headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']}));
 const page=await bounded('new page',60000,()=>browser.newPage({viewport:{width:411,height:915},deviceScaleFactor:2.625,isMobile:true,hasTouch:true}));
 page.setDefaultTimeout(60000);
 page.on('pageerror',e=>report.errors.push(e.message));
 progress('navigate');await page.goto(url+'silver-reign-field.html?perfAudit='+Date.now(),{waitUntil:'domcontentloaded',timeout:90000});
 progress('wait for world startup');await page.waitForFunction(()=>typeof window.castlePerformance==='function'&&document.querySelector('#walkPad')&&!document.querySelector('#walkPad').hidden,null,{timeout:240000});
 await page.getByRole('combobox',{name:'描画品質'}).selectOption(quality);
 // Identical weather and sunlight eliminate wall-clock driven changes in shadow/light load.
 await bounded('set environment',90000,()=>page.evaluate(()=>{for(const [id,value] of [['dayPhase','12'],['stageWeather','clear']]){const e=document.getElementById(id);if(!e)throw Error('Missing comparison control '+id);e.value=value;e.dispatchEvent(new Event('change',{bubbles:true}));}}));report.conditions={hour:12,weather:'clear'};
 report.portalAudit=await bounded('portal audit',90000,()=>page.evaluate(()=>window.castlePortalAudit?.()??null));
 async function sample(name,slot){
  progress('sample '+name);if(slot!==null){const ok=await bounded('enter '+name,120000,()=>page.evaluate(s=>window.castleAuditFloor?.(s)??false,slot));if(!ok)throw Error('Safe floor entry failed: '+name);}
  await page.waitForTimeout(10000);
  const deadline=Date.now()+240000;
  let rows=[];
  do {
   await page.waitForTimeout(10000);
   const all=await bounded('read samples '+name,60000,()=>page.evaluate(()=>window.castlePerformance().slice(-12)));
   rows=slot===null?all:all.filter(r=>r.area==='castle'&&r.streamFloor===slot);
   if(rows.length>=12)break;
  }while(Date.now()<deadline);
  if(rows.length<8)throw Error('Insufficient samples: '+name+' count='+rows.length);
  const p={name,samples:rows.length};
  for(const [field,key,q] of [['fpsMedian','fps',.5],['fpsP10','fps',.1],['cpuP95','frameCpuMs',.95],['callsP95','drawCalls',.95],['trianglesP95','triangles',.95],['texturesP95','textures',.95],['geometriesP95','geometries',.95]])p[field]=quantile(rows.map(r=>r[key]),q);
  if(Object.values(p).some(v=>v===null))throw Error('Invalid metrics: '+name);
  p.reductionFromInitial2000000=Number((100*(1-p.trianglesP95/2000000)).toFixed(2));
  p.categories=await bounded('category triangles '+name,60000,()=>page.evaluate(()=>window.worldCategoryAudit?.()??null));report.profiles.push(p);progress('completed '+name);
 }
 await sample('town-start',null);
 for(const [name,slot] of [['1F',2],['B1',1],['B2',0]])await sample(name,slot);
 if(baseline){
  const old=JSON.parse(await fs.readFile(baseline,'utf8'));
  if(old.errors.length||old.profiles.length!==report.profiles.length)throw Error('Incomplete baseline; refuse publication');
  if((old.quality??'1')!==quality||JSON.stringify(old.conditions)!==JSON.stringify(report.conditions))throw Error('Comparison conditions mismatch with baseline');
  const prev=new Map(old.profiles.map(p=>[p.name,p]));report.workloadReduction=[];
  for(const p of report.profiles){
   const b=prev.get(p.name);if(!b)throw Error('Missing baseline '+p.name);
   const reduction={profile:p.name};for(const metric of ['cpuP95','callsP95','trianglesP95'])reduction[metric]=b[metric]>0?Number((100*(1-p[metric]/b[metric])).toFixed(1)):null;reduction.fpsChangePercent=b.fpsMedian>0?Number((100*(p.fpsMedian/b.fpsMedian-1)).toFixed(1)):null;report.workloadReduction.push(reduction);
   for(const metric of ['cpuP95','callsP95','trianglesP95','texturesP95','geometriesP95']){
    // CPU timing has runner noise. Deterministic draw/triangle/memory counters have a tighter tolerance.
    const factor=metric==='cpuP95'?1.10:1.05;
    if(p[metric]>b[metric]*factor+1)report.violations.push({profile:p.name,metric,before:b[metric],after:p[metric]});
   }
   for(const metric of ['fpsMedian','fpsP10'])if(p[metric]<b[metric]*.90)report.violations.push({profile:p.name,metric,before:b[metric],after:p[metric]});
  }
  if(!report.portalAudit||!report.portalAudit.basementStairs||report.portalAudit.blocked.length)report.violations.push({metric:'basement opening'});
  if(report.errors.length)report.violations.push({metric:'browser errors'});
  report.halfWorkloadAchieved=report.workloadReduction.every(r=>r.cpuP95>=50&&r.callsP95>=50&&r.trianglesP95>=50);
 }
}catch(e){report.errors.push(String(e));}
finally{report.phase=report.errors.length?'failed: '+phase:'complete';save();console.log(JSON.stringify(report));if(browser){let timer;try{await Promise.race([browser.close(),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('Browser close timed out')),15000);})]);}catch(e){report.errors.push(String(e));save();process.exit(1);}finally{clearTimeout(timer);}}clearTimeout(watchdog);}
if(report.errors.length||report.violations.length||report.profiles.length!==4)process.exitCode=1;
