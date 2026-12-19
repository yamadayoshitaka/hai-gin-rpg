import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { mkdir,writeFile } from 'node:fs/promises';
const experimental=process.argv.includes('--near-stream'),fast=process.argv.includes('--fast-world');
const out='test-results/map-environment'+(fast?'/static-world':experimental?'/near-stream':'/legacy');await mkdir(out,{recursive:true});
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:800,height:450},deviceScaleFactor:1});
const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error'&&/shader|webgl|glsl/i.test(m.text()))errors.push(m.text())});
try{
 await page.goto('http://127.0.0.1:4173/qa/map-environment-fixture.html'+(experimental?'?nearStream=1':''));
 const report=await page.evaluate(async fast=>{
 const {compileMap,createMapRenderer,exportMapPackage,importMapPackage}=await import('/src/map-studio-renderer.mjs');
 const {resolveProfile}=await import('/src/map-studio-profiles.mjs');
 const load=n=>fetch('/data/map-studio/'+n+'.json').then(r=>{if(!r.ok)throw Error(n);return r.json()});
 const [tiles,profiles,objects]=await Promise.all(['tiles','common-profiles','objects'].map(load));
 for(const o of objects.objects)resolveProfile(o,'object',profiles);
 const defs=new Map(tiles.tiles.map(t=>[t.id,{...t,resolvedProfile:resolveProfile(t,'tile',profiles).resolved}]));
 const map={width:12,height:8,spawn:{x:5,z:4},tiles:Array.from({length:96},(_,i)=>i%12<3?'water':'grass')};
 const person={id:'qa-only',height:1.7,radius:.3,appearance:{color:'#657080'}};
 const p=await compileMap(map,defs,person,5);const unchanged=await compileMap(map,defs,person,5,()=>{},objects,p);if(unchanged.metrics.reusedChunks!==p.chunks.length)throw Error('Unchanged chunk reuse failed');const edited={...map,tiles:[...map.tiles]};edited.tiles[5]='water';const delta=await compileMap(edited,defs,person,5,()=>{},objects,p);if(delta.metrics.rebuiltChunks!==1||delta.metrics.reusedChunks!==1)throw Error('Single chunk edit reuse failed');edited.tiles[7]='water';const boundary=await compileMap(edited,defs,person,5,()=>{},objects,delta);if(boundary.metrics.rebuiltChunks!==2)throw Error('Boundary invalidation failed');const building=objects.objects.find(o=>o.model?.type==='building-assembly');if(!building)throw Error('Missing fixture building master');
 const populated={...map,buildings:[{id:'qa-building-1',objectId:building.id,position:[40,0,25],yaw:0,scale:1}],vegetation:Array.from({length:60},(_,i)=>({objectId:i%2?'tree-pine':'tree-oak',position:[18+(i%10)*4,0,4+Math.floor(i/10)*5],scale:1,yaw:0})),props:[{objectId:'signpost-wood',position:[30,0,20],scale:1,yaw:0}]};
 const populatedPackage=await compileMap(populated,defs,person,5,()=>{},objects);
 const imported=await importMapPackage(JSON.parse(await (await exportMapPackage(populatedPackage)).text()));
 const r=createMapRenderer(document.querySelector('canvas'),{fastWorld:fast});await r.prepare(imported,()=>{},{environmentOnly:true});
 const results=[];
 for(const [season,weather] of [['summer','clear'],['winter','snow'],['autumn','storm']]){
 r.setEnvironment({season,weather,hour:12});const samples=[];let last=performance.now(),metrics;
 for(let i=0;i<36;i++){await new Promise(requestAnimationFrame);const now=performance.now();metrics=r.draw({w:800,h:450,map,defs,person,x:5+i*.13,z:4,yaw:1.5,bodyYaw:1.5,groundSpeed:5,tileSize:5,packageData:imported});if(i>5)samples.push(now-last);last=now;}
 results.push({season,weather,meanFrameMs:samples.reduce((a,b)=>a+b,0)/samples.length,maxFrameMs:Math.max(...samples),...metrics});
 }
 return {scope:'software WebGL environment only; not Pixel 8a or heroine benchmark',incremental:{unchanged:unchanged.metrics,edited:delta.metrics,boundary:boundary.metrics},chunks:p.chunks.length,maskBytes:p.chunks.reduce((n,c)=>n+c.environmentMask.length+c.waterEdges.length,0),shoreEdges:p.chunks.reduce((n,c)=>n+[...c.waterEdges].filter(x=>x!=='0').length,0),results};
 },fast);
 await page.screenshot({path:out+'/environment.png'});await writeFile(out+'/report.json',JSON.stringify({...report,mode:experimental?'near-stream':'legacy',errors},null,2));
 assert.equal(errors.length,0,errors.join('\n'));assert.ok(report.shoreEdges>0);assert.ok(report.results.every(r=>r.grassClumps<=1000&&r.footprints<=128&&Number.isFinite(r.meanFrameMs)));if(fast){assert.ok(report.results.every(r=>r.nearStreamMode==='static-batched'&&r.grassClumps===0&&r.footprints===0&&r.terrainUploadPending===0));}else assert.ok(report.results[1].footprints>0,'snow footprints missing');
 console.log(JSON.stringify(report,null,2));
}finally{await browser.close()}
