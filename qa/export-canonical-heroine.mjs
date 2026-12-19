import {chromium} from 'playwright';
import {createHash} from 'node:crypto';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const bodyRoot='assets/game/characters/test/commander-female/model/body';
const bodyManifest=JSON.parse(await readFile(bodyRoot+'/manifest.json','utf8'));
const bodyBytes=await readFile(bodyRoot+'/master.glb');
assert.equal(bodyBytes.length,bodyManifest.bytes);
assert.equal(createHash('sha256').update(bodyBytes).digest('hex'),bodyManifest.sha256);
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage();
 const errors=[],legacy=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.route(/\/world-preview\//,r=>{legacy.push(r.request().url());return r.abort()});
 await page.goto('http://127.0.0.1:4173/world-action-export.html?stageExport=1&motion=master-job-v1&testSource=r53');
 await page.waitForFunction(()=>typeof window.stageExportCast==='function',{},{timeout:120000});
 let bytes;try{bytes=Buffer.from(await page.evaluate(async()=>Array.from(new Uint8Array(await window.stageExportCast('commander-female')))));}catch(error){console.error('Heroine export diagnostics',await page.locator('#castStatus').textContent().catch(()=>null),{faceStatus:await page.locator('#faceStatus').textContent().catch(()=>null),errors,legacy});throw error;}
 assert.equal(bytes.toString('ascii',0,4),'glTF');
 assert.equal(bytes.readUInt32LE(8),bytes.length);
 const gltf=JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)));
 assert.ok(gltf.skins?.length,'skeletal rig required');
 const names=gltf.animations?.map(a=>a.name)||[];
 for(const n of ['idle','walk','run','crouch_idle','crouch_walk','draw_sword','sheathe_sword'])assert.ok(names.includes(n),'missing '+n);
 assert.deepEqual(legacy,[]);assert.deepEqual(errors,[]);
 const root='assets/game/characters/test/commander-female';
 const manifest=JSON.parse(await readFile(root+'/manifest.json','utf8'));
 assert.equal(manifest.assetClass,'test');
 for(const dir of ['model','dialogue/instances','actions/instances'])await mkdir(root+'/'+dir,{recursive:true});
 await writeFile(root+'/master.glb',bytes);
 await writeFile(root+'/manifest.json',JSON.stringify({...manifest,status:'ready',validated:true,productionApproved:false,sourceCandidate:'r53',master:'master.glb',sha256:createHash('sha256').update(bytes).digest('hex'),bytes:bytes.length,clips:names},null,2)+'\n');
 console.log({bytes:bytes.length,names});
}finally{await browser.close()}
