import {createRequire} from 'node:module';
import {readFileSync,existsSync,mkdirSync} from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import assert from 'node:assert/strict';
const require=createRequire(join(process.env.QA_DEPS,'package.json'));
const {chromium}=require('playwright');
const threeRoot=dirname(dirname(require.resolve('three')));
const output=resolve('qa-artifacts/provisional-placement');
mkdirSync(output,{recursive:true});
const root='http://127.0.0.1:8765/dev2-modules/objects/';
const unit=root+'map-tiles/common-terrain-base/';
const browser=await chromium.launch({args:['--no-sandbox','--enable-unsafe-swiftshader']});
const p=await browser.newPage({viewport:{width:412,height:915},deviceScaleFactor:1});
const errors=[];p.on('pageerror',e=>errors.push(e.message));
// The exact pinned Three.js package is served locally for reproducible browser QA.
// Candidate GLBs and all DEV2 source are actual repository files, not mocked.
await p.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**',async route=>{
 const rel=new URL(route.request().url()).pathname.split('/three@0.170.0/')[1];
 const file=resolve(threeRoot,rel);if(!file.startsWith(threeRoot+'/')||!existsSync(file))return route.abort();
 await route.fulfill({contentType:'application/javascript',body:readFileSync(file)});
});
try{
 await p.goto(root+'registry.html');
 await p.getByText('面別UV共通地形ベース（可変サイズ・試作） (COMMON_TERRAIN_LAYERED_V1)',{exact:true}).waitFor({timeout:30000});
 await p.screenshot({path:join(output,'01-registry.png'),fullPage:true});
 await p.getByRole('link',{name:'エリンドル面別2D配置検査'}).click();
 await p.waitForFunction(()=>document.querySelector('#sector').options.length===800);
 assert.equal(await p.locator('#sector option').count(),800);
 await p.locator('#asset').selectOption('P1_STUMP_V1');
 await p.locator('#plane').click({position:{x:80,y:80}});
 assert.equal(await p.locator('#layers li').count(),1);
 assert.equal(await p.locator('#view').isVisible(),false);
 await p.locator('#save').click();
 await p.waitForFunction(()=>document.querySelector('#status').textContent.includes('10,800'));
 assert.equal(await p.locator('#sectorView').isVisible(),true);
 await p.screenshot({path:join(output,'02-saved-source.png'),fullPage:true});
 await p.reload();
 await p.waitForFunction(()=>document.querySelector('#layers li')?.textContent.includes('P1_STUMP_V1'));
 await p.locator('#sectorView').click();
 await p.waitForFunction(()=>document.querySelector('#status')?.textContent.includes('実GLB読込成功 1件'),{},{timeout:90000});
 assert.equal(await p.locator('canvas').count(),1);
 assert.match(await p.locator('#status').innerText(),/10800セル/);
 await p.screenshot({path:join(output,'03-sector-3d.png'),fullPage:true});
 await p.getByRole('link',{name:'2D編集へ戻る'}).click();
 await p.waitForFunction(()=>document.querySelector('#layers li'));
 await p.locator('#clearAll').click();
 assert.equal(await p.locator('#sectorView').isVisible(),false);
 await p.locator('#save').click();
 assert.match(await p.locator('#status').innerText(),/中心セル 0配置/);
 assert.deepEqual(errors,[]);
 console.log('actual browser: registry, 800-sector selection, explicit save, saved source reload, shared terrain, real GLB, bulk revocation PASS');
}finally{await browser.close();}
