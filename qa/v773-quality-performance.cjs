const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const output='v773-quality-performance';fs.mkdirSync(output,{recursive:true});
const versions=[{name:'v7.7.2',port:8792,root:'/tmp/v772'},{name:'v7.7.3',port:8791,root:process.cwd()}];
const report={environment:'same CI runner, Chromium SwiftShader, 640x360; stage-only fixed camera and 100-soldier CPU benchmark; not phone FPS',versions:{},limits:{roofCalls:1.25,roofTriangles:1.35,roofNavigation:1.10,simulationCPU:1.5,indoorCalls:1.10,outdoorCalls:1.10,indoorNavigation:1.15,outdoorNavigation:1.15},limitations:['No artist or reference-image similarity approval','No physical Android GPU timing','Navigation uses seven 4000-call indoor/outdoor batches and 40-call roof batches after warmup; same per-mode workload and thresholds on both revisions. Roof baseline is extremely costly; separate per-mode iteration counts avoid spending minutes per batch. Stage render samples exclude character meshes; VAT LOD is covered by the separate combat regression']};
const save=()=>fs.writeFileSync(path.join(output,'comparison.json'),JSON.stringify(report,null,2));
(async()=>{const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swshader']});
try{
for(const v of versions){
 const page=await browser.newPage({viewport:{width:640,height:360},deviceScaleFactor:1});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error'&&/THREE.WebGLProgram|GL_INVALID_OPERATION|THREE.WebGLTextures/.test(m.text()))errors.push(m.text())});
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',r=>r.fulfill({path:path.resolve('node_modules/three',new URL(r.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.route('**/__perf.html',r=>r.fulfill({contentType:'text/html',body:'<!doctype html><html><head><script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.1/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.1/examples/jsm/"}}</script><style>body{margin:0}</style></head><body></body></html>'}));
 // Identical QA-only location injection on both checked-out revisions. No production code is rewritten.
 await page.route('**/src/swordsman-arena-stage-v68.js*',async r=>{
  let js=fs.readFileSync(path.join(v.root,'src/swordsman-arena-stage-v68.js'),'utf8');
  assert(js.includes('function withRoofTest(fn)')&&js.includes('return fn(p,()=>({house:b,level,travel:null}))'));
  js=js.replace('function withRoofTest(fn)','function withRoofTest(fn,mode="roof")').replace('return fn(p,()=>({house:b,level,travel:null}))','if(mode==="indoor"){level=st.floors.length;p.z=b.z-cz+Math.min(4,b.d*.20)}else if(mode==="outdoor"){floorHouse=null;level=1;p.set(0,0,-1.4)}return fn(p,()=>({house:b,level,travel:null}))');
  await r.fulfill({body:js,contentType:'application/javascript'});
 });
 await page.goto('http://127.0.0.1:'+v.port+'/__perf.html');
 await page.evaluate(async()=>{
 const T=await import('three'),{makeArenaStage}=await import('/src/swordsman-arena-stage-v68.js');
 const renderer=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true});renderer.setSize(640,360);document.body.append(renderer.domElement);
 const scene=new T.Scene();scene.background=new T.Color(0xa7b8c8);scene.add(new T.HemisphereLight(0xffffff,0x706253,2));const sun=new T.DirectionalLight(0xfff1d9,2);sun.position.set(8,20,9);scene.add(sun);
 const stage=makeArenaStage('royal-castle',true);scene.add(stage.group);const camera=new T.PerspectiveCamera(55,640/360,.05,300),gl=renderer.getContext(),median=a=>a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)];
 window.measureStage=mode=>stage.withRoofTest(p=>{
  const initial=stage.floorInfo(p),y=stage.playerGround(p);let now=10000+(mode==='outdoor'?0:mode==='indoor'?100:200);
  for(let i=0;i<40;i++)stage.stream(p,now+i);
  const eye=p.clone().add(new T.Vector3(0,1.65,0));eye.y+=y;camera.position.copy(eye);camera.lookAt(eye.clone().add(new T.Vector3(.25,-.12,6)));camera.updateMatrixWorld(true);
  stage.visibility(camera.position,[p.clone().add(new T.Vector3(0,y+1,0))]);
  const nav=[],iterations=mode==='roof'?40:4000;for(let warm=0;warm<iterations;warm++){stage.playerGround(p);stage.floorInfo(p)}for(let batch=0;batch<7;batch++){const t=performance.now();let sum=0;for(let i=0;i<iterations;i++){sum+=stage.playerGround(p)+stage.floorInfo(p).level}if(!Number.isFinite(sum))throw Error('invalid navigation');nav.push(performance.now()-t)}
  for(let i=0;i<2;i++){renderer.render(scene,camera);gl.finish()}const times=[];
  for(let i=0;i<5;i++){const t=performance.now();renderer.render(scene,camera);gl.finish();times.push(performance.now()-t)}
  const pixels=new Uint8Array(4*16*16);gl.readPixels(312,172,16,16,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
  return {mode,level:initial.level,roof:!!initial.roof,y,calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,geometries:renderer.info.memory.geometries,textures:renderer.info.memory.textures,medianDrawMs:median(times),drawSamplesMs:times,medianNavigationMs:median(nav),navigationSamplesMs:nav,navigationIterations:iterations,centerColor:Array.from(pixels.slice(0,4)),contextLost:gl.isContextLost()};
 },mode);
 window.measureSimulation=async()=>{const {makeSimulation}=await import('/src/arena-simulation-v76.mjs');const times=[];let audit;for(let r=0;r<4;r++){const sim=makeSimulation({passable:()=>true,indoor:()=>false,ground:()=>0});const t=performance.now();for(let i=0;i<600;i++)sim.step(.05);times.push(performance.now()-t);audit=sim.audit()}return {medianMs:median(times.slice(1)),samplesMs:times,damageEvents:audit.damageEvents,alive:audit.alive}};
 });
 const result={};report.versions[v.name]=result;
 for(const mode of ['outdoor','indoor','roof']){const m=await page.evaluate(mode=>window.measureStage(mode),mode);result[mode]=m;save();assert(m&&m.calls>0&&m.triangles>0&&!m.contextLost,JSON.stringify(m));assert(mode!=='roof'||m.roof,'roof probe is not on a roof');await page.screenshot({path:path.join(output,v.name+'-'+mode+'.png')});console.log(v.name,mode,JSON.stringify(m))}
 result.simulation=await page.evaluate(()=>window.measureSimulation());save();assert(result.simulation.damageEvents>0);assert.deepEqual(errors,[]);await page.close();
}
const b=report.versions['v7.7.2'],c=report.versions['v7.7.3'];report.ratios={roofCalls:c.roof.calls/b.roof.calls,roofTriangles:c.roof.triangles/b.roof.triangles,roofNavigation:c.roof.medianNavigationMs/Math.max(.1,b.roof.medianNavigationMs),simulationCPU:c.simulation.medianMs/Math.max(.1,b.simulation.medianMs),indoorCalls:c.indoor.calls/b.indoor.calls,outdoorCalls:c.outdoor.calls/b.outdoor.calls,indoorNavigation:c.indoor.medianNavigationMs/Math.max(.1,b.indoor.medianNavigationMs),outdoorNavigation:c.outdoor.medianNavigationMs/Math.max(.1,b.outdoor.medianNavigationMs)};
report.gate=Object.entries(report.ratios).every(([key,value])=>Number.isFinite(value)&&value<=report.limits[key])?'PASS':'FAIL';save();console.log('QUALITY PERFORMANCE COMPARISON',JSON.stringify(report));assert.equal(report.gate,'PASS',JSON.stringify(report.ratios));
}finally{await browser.close()}})().catch(e=>{report.error=String(e.stack||e);save();console.error(e);process.exitCode=1});
