import { chromium } from 'playwright';
import {mkdir,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const out=process.env.DEV2_VISUAL_OUTPUT||'/tmp/dev2-map-visual';
await mkdir(out,{recursive:true});
const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']});
const reports=[];
try{
 for(const label of ['before','after']){
  const page=await browser.newPage({viewport:{width:412,height:915},deviceScaleFactor:1,isMobile:true,hasTouch:true});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const report={label,execution:'GitHub CPU SwiftShader mobile viewport; not device FPS',errors};
  try{
   await page.goto('http://127.0.0.1:8841/'+label+'/objects/map-studio/index.html?layout=erindor-layout.json');
   await page.waitForFunction(expected=>document.querySelector('#status')?.textContent.includes(expected+' 件'),label==='after'?1208:1200,{timeout:30000});
   if(label==='after')await page.waitForFunction(()=>document.querySelectorAll('#legend span').length>=16&&!document.querySelector('#legend').textContent.includes('画像未取得'),{},{timeout:30000});
   await page.screenshot({path:out+'/'+label+'-2d.png',fullPage:true});
   const start=Date.now();await page.locator('#preview').click();
   await page.waitForFunction(()=>document.querySelector('#loading-progress')?.value===100||document.querySelector('#status')?.textContent.includes('表示できません'),{},{timeout:90000});
   report.loadMs=Date.now()-start;
   report.status=await page.locator('#status').textContent();
   if(await page.locator('#loading-overlay').isVisible())await page.locator('#loading-overlay').waitFor({state:'hidden',timeout:10000}).catch(()=>{});
   await page.screenshot({path:out+'/'+label+'-3d.png'});
   if(label==='after'){
    const scene=page.locator('#scene');
    await scene.screenshot({path:out+'/after-3d-scene-detail.png',scale:'css'});
    const sceneBox=await scene.boundingBox();
    if(sceneBox){const crop={x:Math.max(0,sceneBox.x+sceneBox.width*0.05),y:Math.max(0,sceneBox.y+sceneBox.height*0.18),width:sceneBox.width*0.9,height:sceneBox.height*0.55};await page.screenshot({path:out+'/after-3d-guardrail-crop.png',clip:crop});}
   }
   if(label==='after'){
    // Photograph a second, larger viewport without changing the 2D layout or 3D engine.
    await page.setViewportSize({width:1280,height:900});
    await page.waitForTimeout(500);
    await page.locator('#scene').screenshot({path:out+'/after-3d-desktop-scene.png'});
    // OrbitControls supports wheel dolly; keep the original camera intact for the overview.
    const target=page.locator('#scene');
    await target.hover({position:{x:500,y:350}});
    await page.mouse.wheel(0,-560);
    await page.waitForTimeout(500);
    await target.screenshot({path:out+'/after-3d-desktop-zoom.png'});
    await page.mouse.wheel(0,560);
    await page.setViewportSize({width:412,height:915});
    await page.waitForTimeout(400);
   }
   if(label==='after'){
    report.terrainShader=await page.evaluate(()=>window.DEV2_TERRAIN_SHADER_DIAGNOSTICS?.()??null);
    assert(report.terrainShader?.groundMeshes>0,'registered ground meshes missing');
    assert.equal(report.terrainShader.blendedGroundMeshes,report.terrainShader.groundMeshes,'registered ground did not receive PBR atlas');
    assert.equal(report.terrainShader.compiled?.hasWarp,true,'v19 warp absent from compiled terrain shader');
    assert.equal(report.terrainShader.compiled?.hasAtlas,true,'terrain atlas sampling absent from compiled shader');
    assert.equal(report.terrainShader.compiled?.hasTerrainIndex,true,'terrain index absent from compiled shader');
   }
   report.canvas=await page.locator('#scene canvas').count();
   report.renderer=await page.locator(label==='after'?'#scene canvas[data-dev2-renderer=webgl]':'#scene > canvas:first-child').count();
   report.weatherLayers=report.canvas-report.renderer;
   if(report.renderer===1&&await page.locator('#loading-overlay').isHidden()){
    report.rafFps=await page.evaluate(()=>new Promise(resolve=>{let n=0,start=performance.now();function tick(now){n++;if(now-start>=2000)resolve(n*1000/(now-start));else requestAnimationFrame(tick)}requestAnimationFrame(tick)}));
   }
   if(label==='after'){assert.equal(report.renderer,1);assert(await page.locator('#loading-overlay').isHidden());assert(!/代替なし|表示できません|地形 .*代替なし/.test(report.status));assert.deepEqual(errors,[]);const b=await page.locator('#scene').boundingBox();assert(b&&b.y+b.height<=915,'scene extends beyond mobile viewport');}
   await page.getByRole('button',{name:'俯瞰に戻る'}).click();await page.waitForTimeout(400);await page.screenshot({path:out+'/'+label+'-overview.png'});
   if(label==='after')await page.locator('#scene').screenshot({path:out+'/after-overview-scene-detail.png'});
  }catch(e){report.failure=String(e);await page.screenshot({path:out+'/'+label+'-failure.png'}).catch(()=>{});}
  reports.push(report);await writeFile(out+'/metrics.json',JSON.stringify(reports,null,2));await page.close();
 }
}finally{await browser.close()}
console.log(JSON.stringify(reports,null,2));if(reports.find(x=>x.label==='after')?.failure)process.exitCode=1;
