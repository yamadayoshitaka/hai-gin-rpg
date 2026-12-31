const $=id=>document.getElementById(id);
const PARTS={eye_R:'画像左目',eye_L:'画像右目',iris_R:'左虹彩',iris_L:'右虹彩',pupil_R:'左瞳孔',pupil_L:'右瞳孔',forehead:'額・前髪'};
const COLOR={eye_R:'#47f1ff',eye_L:'#47f1ff',iris_R:'#ffdd62',iris_L:'#ffdd62',pupil_R:'#fd89e2',pupil_L:'#fd89e2',forehead:'#69ffb4'};
let connected=false,job=null,polygons={},notes={},selected='eye_R',draft=null,busy=false,runActive=false,img=null,imageToken=0,modelToken=0,timer=null;
let renderer,scene,camera,controls,root,THREE,GLTFLoader,OrbitControls,head=null,distance=.9;
const canvas=$('trace'),ctx=canvas.getContext('2d');
const remember=id=>{try{if(id)sessionStorage.setItem('sr-face-job',id);else sessionStorage.removeItem('sr-face-job')}catch{}};
const remembered=()=>{try{return sessionStorage.getItem('sr-face-job')}catch{return null}};
const status=(id,msg,error=false)=>{const e=$(id);e.textContent=msg;e.dataset.error=String(error)};
const fileUrl=(id,name)=>'./api/jobs/'+id+'/'+name;
async function api(path,options={}){
 const r=await fetch('./api/'+path,{...options,headers:{'X-SR-Request':'face-viewer-v1',...(options.headers||{})}});
 if(!r.ok){let e;try{e=(await r.json()).error}catch{}throw Error(e||'HTTP '+r.status)}
 return r.json();
}
function valid(){return Object.keys(PARTS).every(k=>Array.isArray(polygons[k])&&polygons[k].length>=3)}
function refresh(){
 for(const b of $('parts').children){b.setAttribute('aria-pressed',String(b.dataset.key===selected));b.dataset.complete=String((polygons[b.dataset.key]?.length||0)>=3);b.disabled=!img||runActive}
 $('redraw').disabled=!img||runActive;$('undo').disabled=!draft?.length||runActive;$('closePolygon').disabled=(draft?.length||0)<3||runActive;
 $('run').disabled=!connected||!job||!valid()||!$('approve').checked||busy||runActive||draft!==null;
 $('image').disabled=busy||runActive;$('approve').disabled=runActive;$('rounds').disabled=runActive;
}
function draw(){
 ctx.clearRect(0,0,750,750);
 if(img){const scale=Math.min(750/img.width,750/img.height);const w=img.width*scale,h=img.height*scale;ctx.drawImage(img,(750-w)/2,(750-h)/2,w,h)}
 for(const k of Object.keys(PARTS)){
 const points=k===selected&&draft!==null?draft:polygons[k];if(!points?.length)continue;
 ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));if(!(k===selected&&draft!==null))ctx.closePath();
 ctx.strokeStyle=COLOR[k];ctx.lineWidth=k===selected?2.5:1.6;ctx.stroke();
 if(k===selected&&draft!==null){ctx.fillStyle=COLOR[k];for(const [x,y] of points){ctx.beginPath();ctx.arc(x,y,3,0,Math.PI*2);ctx.fill()}}
 }
 refresh();
}
function choose(k){if(draft!==null&&draft.length&&!window.confirm('編集中の輪郭を破棄しますか？'))return;draft=null;selected=k;status('measureStatus',notes[k]||PARTS[k]+'：必要なら輪郭を描き直してください。');draw()}
for(const [k,name] of Object.entries(PARTS)){const b=document.createElement('button');b.type='button';b.textContent=name;b.dataset.key=k;b.addEventListener('click',()=>choose(k));$('parts').append(b)}
$('redraw').onclick=()=>{draft=[];status('measureStatus',PARTS[selected]+'：輪郭に沿って順にタップ。閉じるには「輪郭確定」。');draw()};
$('undo').onclick=()=>{if(draft?.length)draft.pop();draw()};
$('closePolygon').onclick=()=>{if(draft?.length>=3){polygons[selected]=draft;notes[selected]='手動輪郭（確認済み）';draft=null;let next=Object.keys(PARTS).find(k=>!polygons[k]);if(next)selected=next;status('measureStatus',valid()?'7部位入力済み。原画と確認してください。':PARTS[selected]+'を入力してください。');draw()}};
canvas.addEventListener('pointerdown',e=>{if(draft===null||runActive||draft.length>=256)return;const b=canvas.getBoundingClientRect();draft.push([Math.max(0,Math.min(749.999,(e.clientX-b.left)*750/b.width)),Math.max(0,Math.min(749.999,(e.clientY-b.top)*750/b.height))]);draw()});
$('approve').onchange=refresh;
function loadImage(url,token){return new Promise((resolve,reject)=>{const i=new Image();i.onload=()=>{if(token===imageToken){img=i;$('referenceEmpty').hidden=true;draw()}resolve()};i.onerror=()=>reject(Error('画像表示に失敗'));i.src=url})}
$('image').onchange=async()=>{
 const f=$('image').files[0];if(!f)return;const token=++imageToken;job=null;remember(null);polygons={};notes={};draft=null;img=null;$('referenceEmpty').hidden=false;if(root)status('modelStatus','前回のGLB（今回の画像は未生成）');$('approve').checked=false;$('results').hidden=true;$('downloads').hidden=true;busy=true;draw();
 try{
 if(f.size>16*1024*1024)throw Error('画像は16MBまで');
 if(!connected){const u=URL.createObjectURL(f);try{await loadImage(u,token)}finally{URL.revokeObjectURL(u)};status('runStatus','画像プレビューのみ。回帰には計算サーバーが必要です。');return}
 status('measureStatus','画像読み込み・自動採寸中…');
 const data=await api('jobs',{method:'POST',headers:{'Content-Type':f.type||'application/octet-stream'},body:f});if(token!==imageToken)return;
 job=data.id;polygons=data.trace.polygons||{};notes=data.trace.notes||{};await loadImage(fileUrl(job,'reference.png'),token);
 status('measureStatus',data.trace.warning||'自動推定を原画で確認してください。未入力部位は手動で描いてください。');
 status('runStatus','7部位の輪郭確認後、回帰枠を許可して実行してください。');
 }catch(e){status('measureStatus',e.message,true)}finally{busy=false;draw()}
};
$('run').onclick=async()=>{
 if(!job||!valid()||!$('approve').checked||runActive)return;
 runActive=true;const id=job;refresh();$('results').hidden=true;$('downloads').hidden=true;
 try{
 await api('jobs/'+id+'/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({approve_new_frame:true,rounds:Number($('rounds').value),polygons})});
 $('approve').checked=false;remember(id);status('runStatus','回帰バッチ実行中。履歴は独立保存されます。');poll(id);
 }catch(e){runActive=false;status('runStatus',e.message,true);refresh()}
};
async function poll(id){
 if(id!==job)return;
 try{
 const data=await api('jobs/'+id);if(id!==job)return;
 $('progress').max=data.rounds_cap||Number($('rounds').value);$('progress').value=data.rounds_done||0;$('log').textContent=data.log||'';
 status('runStatus',data.message,['failed','interrupted'].includes(data.state));
 if(data.state==='running'){timer=setTimeout(()=>poll(id),1500);return}
 runActive=false;$('approve').checked=false;refresh();
 if(data.state==='completed'){showResult(data);job=null;refresh();await showModel(fileUrl(id,'review.glb'))}
 else {job=null;refresh()}
 }catch(e){status('runStatus','接続確認中：'+e.message,true);timer=setTimeout(()=>poll(id),3000)}
}
const pct=v=>Number.isFinite(v)?(100*v).toFixed(1)+'%':'—';
function showResult(data){
 const r=data.receipt; $('results').hidden=false;$('downloads').hidden=false;
 $('summary').textContent='7領域平均 '+pct(r.baseline.all_7_mean)+' → '+pct(r.metrics.all_7_mean)+' / '+r.rounds_used+'回実行 / '+(r.review_bytes/1048576).toFixed(1)+' MiB / '+(r.all_visible_parts_90?'局所90%達成':'90%未達')+'（正式未承認）';
 $('scores').replaceChildren();
 for(const [k,name] of Object.entries(PARTS)){const tr=document.createElement('tr');for(const text of [name,pct(r.baseline.visible_iou[k]),pct(r.metrics.visible_iou[k])]){const td=document.createElement('td');td.textContent=text;tr.append(td)}tr.lastChild.className=r.metrics.visible_iou[k]>=.9?'ok':'pending';$('scores').append(tr)}
 $('preview').src=fileUrl(data.id,'projection.png');$('downloads').replaceChildren();
 for(const [f,title] of [['review.glb','表示用GLBを保存'],['editable.glb','編集用GLBを保存'],['receipt.json','測定結果JSON'],['history.json','回帰履歴'],['projection.png','投影比較画像'],['front.png','実レンダリング']]){
 if(!data.files.includes(f))continue;const a=document.createElement('a');a.href=fileUrl(data.id,f);a.download=f;a.textContent=title;$('downloads').append(a)}
}
async function init3d(){
 if(renderer)return;
 THREE=await import('three');({GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js'));({OrbitControls}=await import('three/addons/controls/OrbitControls.js'));
 renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'low-power'});renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.35));renderer.setClearColor(0x101722);renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;
 scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(30,1,.005,100);camera.position.set(0,1.6,.9);controls=new OrbitControls(camera,renderer.domElement);
 controls.enableDamping=false;controls.addEventListener('change',render);$('model').prepend(renderer.domElement);
 scene.add(new THREE.HemisphereLight(0xe8f4ff,0x655048,2.0));
 const key=new THREE.DirectionalLight(0xfff0e1,2.1);key.position.set(-2,3,4);scene.add(key);
 const fill=new THREE.DirectionalLight(0xc2dfff,1.15);fill.position.set(3,1,2);scene.add(fill);
 new ResizeObserver(()=>{const e=$('model');if(!e.clientWidth||!e.clientHeight)return;renderer.setSize(e.clientWidth,e.clientHeight,false);camera.aspect=e.clientWidth/e.clientHeight;camera.updateProjectionMatrix();render()}).observe($('model'));
}
function render(){if(renderer&&scene&&camera)renderer.render(scene,camera)}
function dispose(obj){const used=new Set();obj.traverse(n=>{if(n.geometry&&!used.has(n.geometry)){used.add(n.geometry);n.geometry.dispose()}for(const m of (Array.isArray(n.material)?n.material:[n.material])){if(!m||used.has(m))continue;used.add(m);for(const t of Object.values(m))if(t?.isTexture&&!used.has(t)){used.add(t);t.dispose()}m.dispose()}})}
function cameraView(deg){
 if(!head)return;const a=deg*Math.PI/180;camera.position.set(head.x+distance*Math.sin(a),head.y,head.z+distance*Math.cos(a));controls.target.copy(head);controls.update();render()
}
function isHair(n){for(let p=n;p;p=p.parent)if(/^Hair_/i.test(p.name))return true;return false}
async function showModel(url){
 const token=++modelToken;status('modelStatus','GLB読み込み中…');
 try{
 await init3d();const gltf=await new GLTFLoader().loadAsync(url);if(token!==modelToken){dispose(gltf.scene);return}
 if(root){scene.remove(root);dispose(root)}root=gltf.scene;scene.add(root);root.updateMatrixWorld(true);
 const a=root.getObjectByName('eye.L'),b=root.getObjectByName('eye.R');
 if(a&&b){const pa=a.getWorldPosition(new THREE.Vector3()),pb=b.getWorldPosition(new THREE.Vector3());head=pa.clone().add(pb).multiplyScalar(.5);const ipd=pa.distanceTo(pb);head.y-=ipd*.09;distance=Math.max(.13,ipd*4.64/(2*Math.tan(15*Math.PI/180)));controls.minDistance=ipd*.75;controls.maxDistance=ipd*30}
 else {const box=new THREE.Box3().setFromObject(root);head=box.getCenter(new THREE.Vector3());distance=Math.max(.1,box.getSize(new THREE.Vector3()).length()*1.2);controls.minDistance=distance*.08;controls.maxDistance=distance*5}
 $('modelEmpty').hidden=true;$('hair').disabled=false;$('hair').setAttribute('aria-pressed','false');$('hair').textContent='髪を隠す';
 for(const b of document.querySelectorAll('[data-view]'))b.disabled=false;
 cameraView(0);status('modelStatus','実GLB表示中。ドラッグ回転・ピンチ拡大縮小。');
 }catch(e){if(token===modelToken)status('modelStatus','GLB表示失敗：'+e.message+'。保存リンクからGLBを取得できます。',true)}
}
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>cameraView(Number(b.dataset.view));
$('hair').onclick=()=>{if(!root)return;const hide=$('hair').getAttribute('aria-pressed')!=='true';root.traverse(n=>{if(n.isMesh&&isHair(n))n.visible=!hide});$('hair').setAttribute('aria-pressed',String(hide));$('hair').textContent=hide?'髪を表示':'髪を隠す';render()};
$('glb').onchange=async()=>{const file=$('glb').files[0];if(!file)return;const url=URL.createObjectURL(file);try{await showModel(url)}finally{URL.revokeObjectURL(url)}};
async function boot(){
 try{const h=await api('health');if(h.service!=='silver-reign-face-viewer-v1')throw Error('Wrong service');connected=true;status('connection','計算サーバー接続済み · 共通GLB '+h.source_sha256.slice(0,12)+' · 最大5回×100候補')}
 catch{connected=false;$('offline').hidden=false;status('connection','閲覧モード — 計算サーバー未接続')}
 if(connected){const saved=remembered();if(saved&&/^[a-f0-9]{32}$/.test(saved)){try{const d=await api('jobs/'+saved);if(d.state==='running'||d.state==='completed'){job=saved;runActive=true;refresh();await loadImage(fileUrl(saved,'reference.png'),imageToken);poll(saved)}}catch{remember(null)}}}
 refresh()
}
boot();
