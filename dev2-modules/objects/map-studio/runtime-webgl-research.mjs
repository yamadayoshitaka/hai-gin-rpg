// Research only: no registry or canonical map mutations; use frozen local GLBs.
import {createServer} from 'node:http';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {compilePlacements} from './compile.mjs';
import {mapPreviewObjects} from '../object-graph.mjs';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.DEV2_PLAYWRIGHT_PATH||'playwright');
const root=process.cwd(),out=resolve(root,'runtime-research');
await mkdir(out,{recursive:true});
const registry=JSON.parse(await readFile('dev2-modules/objects/registry.json','utf8'));
const eligible=mapPreviewObjects(registry);
const pinned={
 NATURE_REBUILD_COBBLESTONE:'42f974aa051456b09322c1850d14e808a318eaff1156143930fc577abac5b4ec',
 NATURE_REBUILD_LAVA:'9ffe44cc2f67a98c4dd7b2c153b368520d69d908d2780f341c39c3ed4f57b92d'
};
const assets=new Map();
for(const [id,sha] of Object.entries(pinned)){
 const row=registry.items.find(r=>r.id===id);
 assert.equal(row.candidateRevision,sha);assert.equal(eligible.has(id),false);
 const path=row.candidateLodModels.near.repoPath;
 assert.equal(createHash('sha256').update(await readFile(path)).digest('hex'),sha);
 assets.set(id,{...row,model:path.replace(/^dev2-modules\/objects\//,''),approved:false});
}
const ids=[...assets.keys()];
function fixture(mixed){
 const placements=Array.from({length:4},(_,i)=>({assetId:ids[mixed?i%2:0],x:i%2,z:Math.floor(i/2),height:0,layer:0}));
 const compiled=compilePlacements(placements,assets,{width:2,height:2,cellSizeM:4});
 assert.equal(compiled.diagnostics.length,0);
 return {...compiled,actionMaster:{policy:{locomotion:{}}}};
}
const html='<!doctype html><meta charset=utf-8><link rel=icon href=data:,><style>body{margin:0;background:#1d3040;color:white}#view{width:960px;height:660px}canvas{display:block}</style><div id=view></div><script type=module>import{showCompiled}from "/runtime-research/scene.bundle.js";try{const c=await fetch("/fixture.json"+location.search).then(r=>r.json());window.viewer=await showCompiled(document.querySelector("#view"),c);window.ready=true}catch(e){window.failure=String(e);throw e}</script>';
const server=createServer(async(req,res)=>{
 try{
  const u=new URL(req.url,'http://localhost');
  if(u.pathname==='/dev2-modules/objects/map-studio/research-fixture.html'){res.setHeader('Content-Type','text/html');return res.end(html);}
  if(u.pathname==='/fixture.json'){res.setHeader('Content-Type','application/json');return res.end(JSON.stringify(fixture(u.searchParams.get('mode')==='mixed')));}
  const path=resolve(root,'.'+decodeURIComponent(u.pathname));if(!path.startsWith(root+sep))throw Error('invalid path');
  const type={'.js':'text/javascript','.glb':'model/gltf-binary'}[extname(path)];if(!type)throw Error('not permitted');
  res.setHeader('Content-Type',type);res.end(await readFile(path));
 }catch(e){res.statusCode=404;res.end(String(e));}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const report={pinned,productionPlacementApproved:false,deviceClass:'CI software WebGL (not Pixel 8a)',cases:[]};
let browser;
try{
 browser=await chromium.launch({headless:true,...(process.env.DEV2_CHROMIUM_EXECUTABLE?{executablePath:process.env.DEV2_CHROMIUM_EXECUTABLE}:{}),args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 for(const mode of ['mixed','single']){
  const page=await browser.newPage({viewport:{width:960,height:720},deviceScaleFactor:1});
  const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
  try{
   await page.goto('http://127.0.0.1:'+server.address().port+'/dev2-modules/objects/map-studio/research-fixture.html?mode='+mode);
   await page.waitForFunction(()=>window.failure||window.ready,{},{timeout:60000});
   assert.equal(await page.evaluate(()=>window.failure),undefined);
   await page.waitForFunction(()=>window.DEV2_TERRAIN_SHADER_DIAGNOSTICS?.().render.calls>0);
   const initial=await page.evaluate(()=>window.DEV2_TERRAIN_SHADER_DIAGNOSTICS());
   await page.screenshot({path:resolve(out,mode+'-actual.png')});
   await page.locator('select').nth(1).selectOption('rain');
   await page.waitForTimeout(300);
   const weather=await page.evaluate(()=>window.DEV2_TERRAIN_SHADER_DIAGNOSTICS());
   await page.locator('select').nth(0).selectOption('winter');
   await page.waitForTimeout(300);
   const season=await page.evaluate(()=>window.DEV2_TERRAIN_SHADER_DIAGNOSTICS());
   const viewerErrors=await page.evaluate(()=>window.viewer.errors);
   report.cases.push({mode,initial,weather,season,viewerErrors,errors});
   assert.deepEqual(viewerErrors,[]);assert.deepEqual(errors,[]);
   assert.equal(initial.materialCount,mode==='mixed'?2:1);
   assert.ok(initial.groundMeshes>0);
   assert.equal(weather.seasonMaterialWrites,initial.seasonMaterialWrites);
   assert.ok(season.seasonMaterialWrites>weather.seasonMaterialWrites);
   assert.equal(season.render.programs,initial.render.programs);
   if(mode==='mixed'){assert.equal(initial.groundMeshes,initial.blendedGroundMeshes);assert.ok(initial.compiled?.hasAtlas&&initial.compiled?.hasTerrainIndex);assert.match(initial.cacheKey,/-glow-true$/);}
   await page.evaluate(()=>window.viewer.dispose());
   assert.equal(await page.evaluate(()=>typeof window.DEV2_TERRAIN_SHADER_DIAGNOSTICS),'undefined');
  }finally{await page.close();}
 }
}finally{await writeFile(resolve(out,'webgl-report.json'),JSON.stringify(report,null,2));if(browser)await browser.close();server.close();}
