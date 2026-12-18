import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
const drawDiagnostics=process.env.ERYNDOR_DRAW_DIAGNOSTICS!=='0';
const out='test-results/eryndor-performance'+(drawDiagnostics?'':'-runtime');
await mkdir(out,{recursive:true});
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try {
 const page=await browser.newPage({viewport:{width:800,height:450},deviceScaleFactor:1});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error'&&/shader|webgl|glsl/i.test(m.text()))errors.push(m.text())});
 await page.goto('http://127.0.0.1:4173/qa/map-environment-fixture.html?nearStream=1');
 const report=await page.evaluate(async(drawDiagnostics)=>{
 const {compileMap,createMapRenderer}=await import('/src/map-studio-renderer.mjs');
 const {regionMap}=await import('/src/map-studio-eryndor.mjs');
 const {resolveProfile}=await import('/src/map-studio-profiles.mjs');
 const load=async n=>{const r=await fetch('/data/map-studio/'+n+'.json');if(!r.ok)throw Error(n);return r.json()};
 const [d,t,tiles,profiles,objects]=await Promise.all(['chapter-01-eryndor-map2d','chapter-01-eryndor-terrain','tiles','common-profiles','objects'].map(load));
 for(const o of objects.objects)resolveProfile(o,'object',profiles);
 const defs=new Map(tiles.tiles.map(t=>[t.id,{...t,resolvedProfile:resolveProfile(t,'tile',profiles).resolved}]));
 const map=regionMap(d,t,275,209,96);
 const person={id:'qa-only',height:1.7,radius:.3,appearance:{color:'#657080'}};
 const start=performance.now();const p=await compileMap(map,defs,person,5,()=>{},objects);const compileMs=performance.now()-start;
 const r=createMapRenderer(document.querySelector('canvas'),{drawDiagnostics});const prep=performance.now();await r.prepare(p,()=>{},{environmentOnly:true});const prepareMs=performance.now()-prep;
 const samples=[];let last=performance.now();const begin=last;let metrics;
 for(let i=0;i<120;i++){await new Promise(requestAnimationFrame);const now=performance.now();const x=Math.min(map.width-1,map.spawn.x+(now-begin)/1000);const drawStart=performance.now();metrics=r.draw({w:800,h:450,map,defs,person,x,z:map.spawn.z,yaw:1.5,bodyYaw:1.5,groundSpeed:5,tileSize:5,packageData:p});samples.push({frameMs:now-last,drawMs:performance.now()-drawStart,x,metrics});last=now;}
 const phaseTimings={};for(const sample of samples){for(const [key,value] of Object.entries(sample.metrics?.optimizationTimings??{})){if(!Number.isFinite(value)||key.startsWith('fallbackBatch'))continue;const p=phaseTimings[key]??={totalMs:0,maxMs:0,count:0};p.totalMs+=value;p.maxMs=Math.max(p.maxMs,value);p.count++;}}for(const p of Object.values(phaseTimings))p.meanMs=p.totalMs/p.count;const incrementalBuildingTimings=[...new Map(samples.map(s=>s.metrics?.incrementalBuildingTiming).filter(Boolean).map(t=>[t.placementId,t])).values()];const maxTerrainUploadPending=Math.max(0,...samples.map(s=>s.metrics?.terrainUploadPending??0));
 const batchSamples=samples.map(s=>s.metrics?.optimizationTimings??{});
 const peak=key=>Math.max(0,...batchSamples.map(s=>s[key]??0));
 const fallbackBatchStats={rebuilds:peak('fallbackBatchBuilds'),peakBatches:peak('fallbackBatchCount'),peakRetainedPlacements:peak('fallbackBatchRetainedPlacements'),peakActivePlacements:peak('fallbackBatchActivePlacements'),peakInactivePlacements:Math.max(0,...batchSamples.map(s=>(s.fallbackBatchRetainedPlacements??0)-(s.fallbackBatchActivePlacements??0)))};
 const categoryDrawCalls={};for(const sample of samples){for(const [category,count] of Object.entries(sample.metrics?.drawCategories??{})){const entry=categoryDrawCalls[category]??={total:0,max:0};entry.total+=count;entry.max=Math.max(entry.max,count);}}for(const entry of Object.values(categoryDrawCalls))entry.mean=entry.total/samples.length;
 const slowFrames=[...samples].sort((a,b)=>b.frameMs-a.frameMs).slice(0,10).map(s=>({frameMs:s.frameMs,drawMs:s.drawMs,x:s.x,triangles:s.metrics?.triangles,drawCalls:s.metrics?.drawCalls,drawCategories:s.metrics?.drawCategories,textures:s.metrics?.textures,geometries:s.metrics?.geometries,quality:s.metrics?.environmentQuality,phases:s.metrics?.optimizationTimings}));
 const sorted=samples.map(s=>s.frameMs).sort((a,b)=>a-b);const mean=sorted.reduce((a,b)=>a+b,0)/sorted.length;
 return {drawDiagnostics,scope:'real Eryndor region, software WebGL, lightweight character; not mobile hardware',width:map.width,height:map.height,buildings:map.buildings.length,vegetation:map.vegetation.length,compileMs,prepareMs,fallbackBatchStats,categoryDrawCalls,slowFrames,phaseTimings,incrementalBuildingTimings,architectureTiming:samples.at(-1)?.metrics?.architectureTiming??null,maxTerrainUploadPending,meanFrameMs:mean,fps:1000/mean,p95FrameMs:sorted[Math.ceil(sorted.length*.95)-1],maxFrameMs:sorted.at(-1),framesOver100Ms:sorted.filter(x=>x>100).length,samples};
 },drawDiagnostics);
 const performanceTargets={fps:60,p95FrameMs:16.67,worldCpuMs:12};const performanceChecks={fps:report.fps>=performanceTargets.fps,p95:report.p95FrameMs<=performanceTargets.p95FrameMs,cpuHeadroom:Number.isFinite(report.phaseTimings.worldCpuMs?.meanMs)&&report.phaseTimings.worldCpuMs.meanMs<=performanceTargets.worldCpuMs};const cpuSamples=report.samples.map(s=>s.metrics?.optimizationTimings?.worldCpuMs).filter(Number.isFinite).sort((a,b)=>a-b);const cpuP95=cpuSamples[Math.ceil(cpuSamples.length*.95)-1]??null;performanceChecks.cpuHeadroom=cpuSamples.length===report.samples.length&&cpuP95<=performanceTargets.worldCpuMs;report.performanceAssessment={targets:performanceTargets,checks:performanceChecks,cpuP95Ms:cpuP95,passed:Object.values(performanceChecks).every(Boolean),mobileAcceptance:'not-tested',hardware:'software WebGL; mobile acceptance requires device measurement'};
 await writeFile(out+'/report.json',JSON.stringify({...report,errors},null,2));await page.screenshot({path:out+'/region.png'});
 console.log(JSON.stringify({...report,samples:undefined,errors},null,2));assert.deepEqual(errors,[]);assert.equal(report.width,96);assert.equal(report.samples.length,120);assert.ok(Number.isFinite(report.fps));
}finally{await browser.close()}
