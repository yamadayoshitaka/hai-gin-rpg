import {chromium} from 'playwright';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const source=JSON.parse(await readFile('assets/product-game/intake/manifest.json','utf8'));
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']});
try{
 for(const [id,entry] of Object.entries(source.characters)){
  const ctx=await browser.newContext({viewport:{width:1000,height:900},acceptDownloads:true});const page=await ctx.newPage(),errors=[],legacy=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/\/world-preview\/|\/assets\/game\/characters\/test\/|face-viewer-registry|\/world-action-export\.html/.test(r.url()))legacy.push(r.url())});
  const target='prepared-building-regions/characters/product/'+id;await mkdir(target,{recursive:true});
  try{
   await page.goto('http://127.0.0.1:4173/product-character-export.html?stageExport=1',{timeout:120000});
   await page.waitForFunction(()=>typeof window.stageExportCast==='function',{},{timeout:120000});
   const pending=page.waitForEvent('download',{timeout:240000});
   await page.evaluate(async id=>{const bytes=await window.stageExportCast(id);const url=URL.createObjectURL(new Blob([bytes],{type:'model/gltf-binary'}));const a=document.createElement('a');a.href=url;a.download=id+'.glb';document.body.append(a);a.click();},id);
   await (await pending).saveAs(target+'/master.glb');
   const b=await readFile(target+'/master.glb');assert.equal(b.toString('ascii',0,4),'glTF');assert.equal(b.readUInt32LE(8),b.length);
   const g=JSON.parse(b.toString('utf8',20,20+b.readUInt32LE(12))),names=g.animations?.filter(a=>a.channels?.length).map(a=>a.name)||[];
   assert.ok(g.skins?.length>0,'skeletal rig required');const required=['idle','walk','crouch_idle','crouch_walk','step_up','ledge_climb',...(id==='commander-female'?['draw_sword','sheathe_sword','slash_diag','slash_down','high_heavy','step_slash','combat_idle','combat_walk']:[])];for(const name of required)assert.ok(names.includes(name),'missing '+name);
   const orig=await readFile('assets/product-game/intake/'+id+'/source.glb');const original=JSON.parse(orig.toString('utf8',20,20+orig.readUInt32LE(12)));for(const a of original.animations||[])assert.ok(names.includes(a.name),'face/hair action missing '+a.name);
   const hairNodes=(g.nodes||[]).filter(n=>/hair|wig|braid|fringe|ponytail/i.test(n.name||''));assert.ok(hairNodes.length,'hair nodes missing');
   assert.ok(g.nodes.some(n=>n.extras?.stageBodyProfile?.castId===id),'body identity missing');
   const shots=await page.evaluate(()=>window.productHeadViews());for(const [name,url] of Object.entries(shots)){assert.match(url,/^data:image\/jpeg;base64,/);await writeFile(target+'/head-'+name+'.jpg',Buffer.from(url.split(',')[1],'base64'));}
   assert.deepEqual(errors,[]);assert.deepEqual(legacy,[]);
   await writeFile(target+'/manifest.json',JSON.stringify({characterId:id,status:'rig-verified',sourceType:'library-intake',sourceFilename:entry.filename,sourceSha256:entry.sha256,sha256:createHash('sha256').update(b).digest('hex'),bytes:b.length,clips:names,hairNodes:hairNodes.map(n=>n.name),appearanceApproved:false},null,2)+'\n');
   console.log(id,{bytes:b.length,clips:names,hair:hairNodes.length});
  }catch(e){console.error(id,'export failed',await page.locator('#castStatus').textContent().catch(()=>null),await page.locator('#faceStatus').textContent().catch(()=>null),errors,legacy);throw e}finally{await ctx.close()}
 }
}finally{await browser.close()}
