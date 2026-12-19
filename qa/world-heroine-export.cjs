const {chromium}=require('playwright');
const fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
 const page=await browser.newPage();
 page.on('pageerror',e=>console.error(e.message));
 page.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.error('Browser:',m.text());});
 page.on('requestfailed',r=>console.error('Request failed:',r.url(),r.failure()?.errorText));
 page.on('response',r=>{if(r.status()>=400)console.error('HTTP',r.status(),r.url());});
 await page.goto('http://127.0.0.1:8765/world-action-export.html?stageExport=1&motion=pose8-trs9',{waitUntil:'domcontentloaded'});
 try{await page.waitForFunction(()=>typeof window.stageExportCast==='function',null,{timeout:120000});}catch(e){console.error('Export initialization:',await page.evaluate(()=>({url:location.href,title:document.title,status:document.getElementById('status')?.textContent,readyState:document.readyState})));throw e;}
 const bytes=await page.evaluate(async()=>Array.from(new Uint8Array(await window.stageExportCast('commander-female'))));
 const buf=Buffer.from(bytes);
 if(buf.toString('ascii',0,4)!=='glTF'||buf.readUInt32LE(8)!==buf.length)throw Error('Invalid GLB');
 const g=JSON.parse(buf.subarray(20,20+buf.readUInt32LE(12)).toString('utf8'));
 if(!g.skins?.length||!['walk','idle'].every(n=>g.animations?.some(a=>a.name===n)))throw Error('Missing rig or motion');
 fs.mkdirSync('qa-output/world-heroine',{recursive:true});
 fs.writeFileSync('qa-output/world-heroine/source.glb',buf);
 console.log('Animated heroine export bytes',buf.length);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
