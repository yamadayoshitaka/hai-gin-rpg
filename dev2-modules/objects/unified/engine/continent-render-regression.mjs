import {chromium} from 'playwright';
import {mkdir,readFile,writeFile,readdir} from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
const root=process.env.DEV2_RENDER_ROOT,out=process.env.DEV2_RENDER_OUTPUT||'/tmp/dev2-continent-visual';
await mkdir(out,{recursive:true});
const registry=JSON.parse(await readFile(path.join(root,'objects/registry.json'),'utf8'));
const roles=new Map(registry.items.filter(x=>x.placementRole).map(x=>[x.id,x.placementRole]));
const dir=path.join(root,'objects/map-studio'),layouts=[];
for(const name of await readdir(dir))if(/^erindor-area-\d+\.json$/.test(name)){
 const data=JSON.parse(await readFile(path.join(dir,name),'utf8'));
 layouts.push({name,data});
}
assert.equal(layouts.length,50);
const targets=['map_passage','road_guardrail'].map(role=>({role,...layouts.find(({data})=>data.placements.some(p=>roles.get(p.assetId)===role))}));
const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']});
const reports=[];
try{for(const t of targets){
 const page=await browser.newPage({viewport:{width:412,height:915},deviceScaleFactor:1,isMobile:true,hasTouch:true});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error'&&/shader|WebGLProgram|THREE\.WebGL/i.test(m.text()))errors.push(m.text())});
 const report={role:t.role,layout:t.name,execution:'CPU software WebGL; not device FPS',errors};
 try{
  await page.goto('http://127.0.0.1:8841/objects/map-studio/index.html?layout='+t.name);
  await page.waitForFunction(n=>document.querySelector('#status')?.textContent.includes(n+' 件'),t.data.placements.length,{timeout:30000});
  await page.screenshot({path:out+'/'+t.role+'-2d.png',fullPage:true});
  if(t.role==='map_passage'){const assy=registry.items.find(r=>r.placementRole===t.role);await page.locator('#category').selectOption(assy.categoryId);await page.locator('#asset').selectOption(assy.id);assert.equal(await page.locator('#asset').inputValue(),assy.id);report.assemblySelection=true;const map=page.locator('#map'),box=await map.boundingBox();const point={x:box.x+box.width*.25,y:box.y+box.height*.25};await map.click({position:{x:box.width*.25,y:box.height*.25}});await page.waitForFunction(n=>document.querySelector('#status')?.textContent.includes(n+' 件'),t.data.placements.length+1,{timeout:10000});report.assemblyPlaced=true;await page.locator('#undo').click();await page.waitForFunction(n=>document.querySelector('#status')?.textContent.includes(n+' 件'),t.data.placements.length,{timeout:10000});report.assemblyUndo=true;}

  await page.locator('#preview').click();
  await page.waitForFunction(()=>document.querySelector('#loading-progress')?.value===100,{},{timeout:90000});
  await page.locator('#loading-overlay').waitFor({state:'hidden',timeout:10000});
  report.status=await page.locator('#status').textContent();
  assert.equal(await page.locator('#scene canvas[data-dev2-renderer=webgl]').count(),1);
  assert(!/代替なし|表示できません/.test(report.status));assert.deepEqual(errors,[]);
  await page.screenshot({path:out+'/'+t.role+'-3d.png'});
  await page.getByRole('button',{name:'俯瞰に戻る'}).click();
  await page.waitForTimeout(500);await page.screenshot({path:out+'/'+t.role+'-overview.png'});
 }catch(e){report.failure=String(e);await page.screenshot({path:out+'/'+t.role+'-failure.png'}).catch(()=>{});}
 reports.push(report);await page.close();
}}finally{await browser.close();await writeFile(out+'/metrics.json',JSON.stringify(reports,null,2));}
console.log(JSON.stringify(reports,null,2));if(reports.some(r=>r.failure))process.exitCode=1;
