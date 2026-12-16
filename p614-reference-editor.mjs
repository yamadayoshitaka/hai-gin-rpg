import {recognizeReviewed,segmentReviewed,reviewedGuides,measurements,sourceTopology,applyReviewed,reviewedConstraint,rectFor,sourceColors,reviewedCalibration} from './p614-part-analysis.mjs';
import {compareParts} from './p614-part-score.mjs';
import * as THREE from 'three';
import {analyzeTopology,applyTopology,validTopology,topologyScore} from './p613-topology.mjs';
import {cpuCompare} from './p614-cpu-score.mjs';
import {inferGuides,estimateForehead} from './p612-source-analysis.mjs';
import {measureForehead,fitForehead} from './p611-landmarks.mjs';
import {shapeScalp,baseGeometry} from './p609-base.mjs';
import {analyzeHair,initialFromViews,flowAgreement} from './p608-auto-analysis.mjs';
import {VIEWS,SIZE,extractMask,scoreViews,guideFromTwo} from './p604-reference.mjs';
import {PARTS,buildGroom,FRINGE_LOCKS,LOCK_DEFAULTS} from './p614-groom.mjs';
const labels={front:'正面',left:'左側面',right:'右側面',back:'背面'};
export function installReferenceEditor(api){
 const $=id=>document.getElementById(id),panel=$('referencePanel'),canvas=$('referenceCanvas'),ctx=canvas.getContext('2d',{willReadFrequently:true});canvas.width=canvas.height=SIZE;
 const refs={};for(const v of VIEWS)refs[v]={cal:{x:64,y:12,scale:84},samples:[],stroke:[],mask:new Uint8Array(SIZE*SIZE),image:null,pred:null};
 let partAnalysis=null,reviewed=null,lastPartReport=null;let current='front',mode='sample',drag=false,running=false,manual=false,landmarks=[];const msg=s=>$('refMessage').textContent=s;
 const target=new THREE.WebGLRenderTarget(SIZE,SIZE,{depthBuffer:true,stencilBuffer:false});const white=new THREE.MeshBasicMaterial({color:0xffffff,side:THREE.DoubleSide}),black=new THREE.MeshBasicMaterial({color:0x000000,side:THREE.DoubleSide});
 function currentRef(){return refs[current]}
 function draw(){const r=currentRef();ctx.fillStyle='#283442';ctx.fillRect(0,0,SIZE,SIZE);if(r.image)ctx.putImageData(r.image,0,0);const show=$('refOverlay').checked;if($('partOverlay')?.checked&&partAnalysis?.[current]){const p=partAnalysis[current],im=ctx.getImageData(0,0,SIZE,SIZE),colors=[[0,0,0],[255,168,73],[238,90,180],[45,180,220],[90,231,125],[190,120,255],[180,210,70],[248,80,65]];for(let y=0;y<SIZE;y++)for(let x=0;x<SIZE;x++){const k=(y*SIZE+x)*4,l=p.labels[Math.floor(y*p.height/SIZE)*p.width+Math.floor(x*p.width/SIZE)];if(l)for(let n=0;n<3;n++)im.data[k+n]=Math.round(im.data[k+n]*.50+colors[l][n]*.50)}ctx.putImageData(im,0,0)}else if(show){const im=ctx.getImageData(0,0,SIZE,SIZE);for(let i=0;i<r.mask.length;i++){const a=r.mask[i],b=r.pred?.[i]||0;if(!a&&!b)continue;const k=i*4;const col=a&&b?[70,210,100]:a?[255,160,45]:[40,190,250];for(let c=0;c<3;c++)im.data[k+c]=Math.round(im.data[k+c]*.58+col[c]*.42)}ctx.putImageData(im,0,0)}ctx.strokeStyle='#f8e18a';ctx.beginPath();ctx.moveTo(r.cal.x-5,r.cal.y);ctx.lineTo(r.cal.x+5,r.cal.y);ctx.moveTo(r.cal.x,r.cal.y-5);ctx.lineTo(r.cal.x,r.cal.y+5);ctx.stroke();ctx.strokeStyle='#ff8aeb';ctx.lineWidth=1.5;if(r.stroke.length){ctx.beginPath();r.stroke.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.stroke()}ctx.lineWidth=1;if(current==='front'){ctx.fillStyle='#ffbd59';landmarks.forEach((p,i)=>{ctx.beginPath();ctx.arc(p[0],p[1],1.8,0,Math.PI*2);ctx.fill();if(i%2===1){ctx.beginPath();ctx.moveTo(...landmarks[i-1]);ctx.lineTo(...p);ctx.stroke()}})}}
 function sync(){const r=currentRef();if(lastPartReport?.views?.[current])$('partScores').textContent='パーツ別推定 '+Object.entries(lastPartReport.views[current]).filter(([,v])=>v).map(([k,v])=>k+' '+Math.round(v.iou*100)+'%').join('・');$('refX').value=r.cal.x;$('refY').value=r.cal.y;$('refScale').value=r.cal.scale;for(const b of $('refTabs').children)b.setAttribute('aria-pressed',String(b.dataset.view===current));$('refReady').textContent=VIEWS.map(v=>labels[v]+(refs[v].image?' ✓':' 未読込')).join(' / ');draw()}
 for(const v of VIEWS){const b=document.createElement('button');b.textContent=labels[v];b.dataset.view=v;b.onclick=()=>{current=v;sync()};$('refTabs').append(b);const l=document.createElement('label');l.textContent=labels[v]+'原画';const f=document.createElement('input');f.type='file';f.accept='image/*';f.dataset.referenceFile=v;f.onchange=async()=>{try{const file=f.files[0];if(!file||running)return;if(!manual){manual=true;loadEpoch++;measured=null;landmarks=[];$('landmarkStatus').textContent='未採寸';for(const key of VIEWS){refs[key].image=null;refs[key].mask.fill(0);refs[key].pred=null;refs[key].stroke=[];refs[key].samples=[];refs[key].sourceKind='manual'}api.referencesChanged?.();}const ticket=loadEpoch;const im=await createImageBitmap(file),c=document.createElement('canvas');c.width=c.height=SIZE;const x=c.getContext('2d');x.fillStyle='#ffffff';x.fillRect(0,0,SIZE,SIZE);const high=highImage(im),highRect=rectFor(im.width,im.height);const k=Math.min(SIZE/im.width,SIZE/im.height),w=im.width*k,h=im.height*k;x.drawImage(im,(SIZE-w)/2,(SIZE-h)/2,w,h);im.close();if(ticket!==loadEpoch)return;const r=refs[v];r.sourceKind='manual';r.high=high;r.highRect=highRect;r.highMask=null;partAnalysis=null;reviewed=null;r.image=x.getImageData(0,0,SIZE,SIZE);r.samples=[];r.stroke=[];r.mask.fill(0);r.pred=null;try{r.mask=analyzeHair(r.image).mask}catch(e){}current=v;sync();api.referencesChanged?.();msg(VIEWS.every(v=>refs[v].image)?'4枚読込完了。「4方向から自動作成」を押してください。':'残りの方向の画像を選択してください。')}catch(e){msg(e.message)}};l.append(f);$('refFiles').append(l)}
 function remask(){partAnalysis=null;reviewed=null;measured=null;const r=currentRef();if(r.image){r.mask=extractMask(r.image.data,SIZE,SIZE,r.samples,Number($('refTolerance').value));r.sourceKind='manual-mask';api.referencesChanged?.()}draw()}
 $('refTolerance').oninput=remask;$('refOverlay').onchange=draw;$('partOverlay').onchange=draw;
 for(const [id,k] of [['refX','x'],['refY','y'],['refScale','scale']])$(id).oninput=()=>{currentRef().cal[k]=Number($(id).value);currentRef().pred=null;draw()};
 for(const b of document.querySelectorAll('[data-refmode]'))b.onclick=()=>{mode=b.dataset.refmode;for(const x of document.querySelectorAll('[data-refmode]'))x.setAttribute('aria-pressed',String(x===b));msg(mode==='guide'?'毛束の根元から毛先へ経路を描いてください。':'画像上で髪領域を指定してください。')};
 function point(e){const b=canvas.getBoundingClientRect();return [Math.max(0,Math.min(SIZE-1,(e.clientX-b.left)/b.width*SIZE)),Math.max(0,Math.min(SIZE-1,(e.clientY-b.top)/b.height*SIZE))]}
 function paint(e,start){const r=currentRef();if(!r.image)return;const p=point(e),x=Math.round(p[0]),y=Math.round(p[1]);if(mode==='landmark'){if(start&&current==='front'&&landmarks.length<6){landmarks.push(p);$('landmarkStatus').textContent=landmarks.length+'/6点：'+(landmarks.length%2?'眉上端を指定':'次の生え際を指定');draw()}return}if(mode==='sample'){if(!start)return;const k=(y*SIZE+x)*4;r.samples.push(Array.from(r.image.data.slice(k,k+3)));remask();return}if(mode==='guide'){if(start)r.stroke=[];r.stroke.push(p);draw();return}const rad=Number($('refBrush').value);for(let yy=Math.max(0,y-rad);yy<=Math.min(SIZE-1,y+rad);yy++)for(let xx=Math.max(0,x-rad);xx<=Math.min(SIZE-1,x+rad);xx++)if((xx-x)**2+(yy-y)**2<=rad**2)r.mask[yy*SIZE+xx]=mode==='erase'?0:1;r.sourceKind='manual-mask';partAnalysis=null;reviewed=null;measured=null;api.referencesChanged?.();draw()}
 canvas.onpointerdown=e=>{drag=true;canvas.setPointerCapture(e.pointerId);paint(e,true)};canvas.onpointermove=e=>{if(drag)paint(e,false)};canvas.onpointerup=canvas.onpointercancel=()=>drag=false;
 $('refClear').onclick=()=>{const r=currentRef();r.samples=[];r.stroke=[];r.mask.fill(0);r.pred=null;draw()};
 $('landmarkStart').onclick=()=>{current='front';mode='landmark';landmarks=[];$('refOverlay').checked=false;sync();$('landmarkStatus').textContent='画像左・中央・右の順に、生え際→眉上端を指定（計6点）。隠れている場合は採寸しないでください。'};
 $('landmarkApply').onclick=()=>{try{if(landmarks.length!==6)throw Error('6点必要です');const d=api.getGroom();if(!d)throw Error('頭部未読込');const q=measureForehead([0,2,4].map(i=>({hairline:landmarks[i],brow:landmarks[i+1]})),refs.front.cal),s=api.getSettings(),fit=fitForehead(d,s.global,q);api.apply(s.settings,{...s.global,forehead:fit.forehead,hairlineHeight:fit.hairlineHeight,foreheadMeasurement:q,foreheadFitError:fit.error},s.parting);$('landmarkStatus').textContent='額の比率 '+(q.ratio*100).toFixed(1)+'%・生え際残差 '+(fit.error*100).toFixed(1)+'%H'+(fit.requiresReview?'（要調整）':'');mode='sample'}catch(e){$('landmarkStatus').textContent=e.message}};
 function check(){if(!api.getGroom())throw Error('頭部の読込が終わっていません');for(const v of VIEWS){const r=refs[v];if(!r.image||r.mask.reduce((a,b)=>a+b,0)<20)throw Error(labels[v]+'の原画と髪領域を指定してください')}}
 function cameraFor(v){const d=api.getGroom().meta,H=d.head_height,[cx,top,cz]=d.center,c=refs[v].cal,s=H/c.scale;const cam=new THREE.OrthographicCamera(-c.x*s,(SIZE-c.x)*s,c.y*s,(c.y-SIZE)*s,.01,20);const vec={front:[0,0,1],back:[0,0,-1],left:[-1,0,0],right:[1,0,0]}[v];cam.position.set(cx+vec[0]*5,top,cz+vec[2]*5);cam.lookAt(cx,top,cz);cam.updateProjectionMatrix();cam.updateMatrixWorld();return cam}
 function renderMasks(data,shaped){const {renderer,scene,head,base,stubble,hairRoot,root,guideOverlay}=api.getScene();const temp=new THREE.Group(),saved=[],oldBG=scene.background,oldT=renderer.getRenderTarget(),oldAuto=renderer.autoClear,oldTone=renderer.toneMapping;const vstate=[head,base,stubble,hairRoot,guideOverlay].filter(Boolean).map(o=>[o,o.visible]);
 try{scene.background=new THREE.Color(0);renderer.autoClear=true;renderer.toneMapping=THREE.NoToneMapping;if(guideOverlay)guideOverlay.visible=false;head.visible=true;base.visible=false;stubble.visible=false;hairRoot.visible=false;for(const [o,mat] of [[head,black],[base,white]])o.traverse(x=>{if(x.isMesh){saved.push([x,x.material]);x.material=mat}});const bg=baseGeometry(shaped),bm=new THREE.BufferGeometry();bm.setAttribute('position',new THREE.BufferAttribute(bg.position,3));bm.setIndex(new THREE.BufferAttribute(bg.index,1));temp.add(new THREE.Mesh(bm,black));for(const id of PARTS){const p=data[id];if(!p.count)continue;const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p.position,3));g.setIndex(new THREE.BufferAttribute(p.index,1));temp.add(new THREE.Mesh(g,white))}root.add(temp);const out={};for(const v of VIEWS){renderer.setRenderTarget(target);renderer.render(scene,cameraFor(v));const pix=new Uint8Array(SIZE*SIZE*4);renderer.readRenderTargetPixels(target,0,0,SIZE,SIZE,pix);const m=new Uint8Array(SIZE*SIZE);for(let y=0;y<SIZE;y++)for(let x=0;x<SIZE;x++)m[y*SIZE+x]=pix[((SIZE-1-y)*SIZE+x)*4]>127?1:0;out[v]=m}return out}
 finally{temp.traverse(o=>o.geometry?.dispose());temp.removeFromParent();for(const [o,m] of saved)o.material=m;for(const [o,v] of vstate)o.visible=v;scene.background=oldBG;renderer.autoClear=oldAuto;renderer.toneMapping=oldTone;renderer.setRenderTarget(oldT)}
 }
 let measured=null;
 function evaluate(settings,global,parting,count=800){if(!measured)measured=Object.fromEntries(VIEWS.map(v=>[v,analyzeHair(refs[v].image,refs[v].mask,true)]));const d=api.getGroom();const g=buildGroom(d,settings,parting,Math.min(count,2400),true,global);const result=cpuCompare(g,d.meta,Object.fromEntries(VIEWS.map(v=>[v,refs[v].cal])),measured,global,settings),topology=topologyScore(g,settings.rear.arrange);result.metrics.topology=topology;const parts=partAnalysis?compareParts(g,d.meta,Object.fromEntries(VIEWS.map(v=>[v,refs[v].cal])),partAnalysis,!!global.sourceViewSwap):null;result.metrics.parts=parts;result.objective=parts?.mean!=null?.55*parts.mean+.35*result.objective+.10*topology.score:.65*result.objective+.35*topology.score;return result}
 function highImage(im){const c=document.createElement('canvas');c.width=c.height=512;const x=c.getContext('2d',{willReadFrequently:true});x.fillStyle='#fff';x.fillRect(0,0,512,512);const k=Math.min(512/im.width,512/im.height),w=im.width*k,h=im.height*k;x.drawImage(im,(512-w)/2,(512-h)/2,w,h);return x.getImageData(0,0,512,512)}
 function highAnalysis(r){if(!r.high)return analyzeHair(r.image,r.mask,true);const w=r.high.width,h=r.high.height;if(r.highMask&&r.sourceKind!=='manual-mask')return analyzeHair(r.high,r.highMask,true);const prior=new Uint8Array(w*h);for(let y=0;y<h;y++)for(let x=0;x<w;x++)prior[y*w+x]=r.mask[Math.min(127,Math.floor(y*128/h))*128+Math.min(127,Math.floor(x*128/w))];return analyzeHair(r.high,prior,true)}
 function report(r){const p=r.metrics.parts;lastPartReport=p;if(p&&p.mean!=null){$('partScores').textContent='パーツ別推定一致：'+Math.round(p.mean*100)+'%（256px）／'+Object.entries(p.views[current]).filter(([,v])=>v).map(([k,v])=>k+' '+Math.round(v.iou*100)+'%').join('・')}else $('partScores').textContent='パーツ照合未実施';for(const v of VIEWS)refs[v].pred=r.pred[v];draw();$('refScores').textContent='CPU推定輪郭IoU: '+VIEWS.map(v=>labels[v]+' '+Math.round(r.result.views[v].iou*100)+'%').join(' / ')+'　平均 '+Math.round(r.result.mean*100)+'%'}
 $('refCompare').onclick=()=>{try{check();const s=api.getSettings();report(evaluate(s.settings,s.global,s.parting,12000))}catch(e){msg(e.message)}};
 $('refGuide').onclick=()=>{try{const d=api.getGroom();if(!d)throw Error('頭部未読込');const side=refs.left.stroke.length>=2?'left':'right';const g=guideFromTwo(refs.back.stroke,refs[side].stroke,side,d.meta,refs.back.cal,refs[side].cal);api.setGuide(api.getSelected(),g);msg('選択パーツに3D経路を登録。結髪方式を選択して確認してください。')}catch(e){msg(e.message)}};
 async function autoFit(character,progress=()=>{},alive=()=>true){
 if(running)throw Error('生成中です');running=true;$('refFit').disabled=true;
 try{
  const d=api.getGroom();if(!d)throw Error('専用頭部モデル未登録');
  const state=api.getSettings(),clone=x=>JSON.parse(JSON.stringify(x)),analysis={},hi={};
  progress('4方向原画を分析中');
  for(const v of VIEWS){const r=refs[v];if(!r.image)throw Error(labels[v]+'の原画なし');analysis[v]=analyzeHair(r.image,r.mask,['assy','manual-mask','registered-mask'].includes(r.sourceKind));r.mask=analysis[v].mask;r.pred=null;hi[v]=highAnalysis(r);await new Promise(r=>setTimeout(r,0))}
  measured=analysis;
  const match=recognizeReviewed(refs);
  if(!match.verified||match.profile.id!==character){partAnalysis=null;reviewed=null;$('partStatus').textContent='4方向の確認済みパーツ資料と一致しません。未認識の髪型で自動置換しません。';throw Error('原画パーツ未確認：既存モデルを維持。手動調整または確認済み登録アッシーを選択してください')}
  reviewed=match.profile;partAnalysis=segmentReviewed(reviewed,refs,hi,match.viewMap);
  $('partStatus').textContent=reviewed.label+'／付属品：'+reviewed.accessory+'（原画上で分類・生成は未対応）';
  const initial=initialFromViews(analysis,d.meta,state.settings,state.global,character);
  initial.cal=reviewedCalibration(reviewed,refs,match.viewMap);
  const source=inferGuides(hi,initial.cal,d.meta);
  initial.global.sourceGuides=reviewedGuides(reviewed,refs.front.highRect,initial.cal.front,d.meta,partAnalysis,initial.cal,match.sourceViewSwap);
  initial.global.sourceGuideConfidence=null; // reviewed guides, not an automatic confidence
  initial.global.sourceViewSwap=match.sourceViewSwap; // match each actual side image against the reviewed orientation
  initial.settings.fringe.fringeStyle=reviewed.fringe;
  const est=estimateForehead(refs.front.high||refs.front.image,hi.front.mask,initial.cal.front);initial.global.autoForeheadEstimate=est;
  if(est.confidence>=.55&&!state.global.foreheadMeasurement){try{const q=measureForehead(est.pairs,initial.cal.front);q.source='automatic-visible-edge-estimate';const fit=fitForehead(d,initial.global,q);if(!fit.requiresReview){Object.assign(initial.global,{forehead:fit.forehead,hairlineHeight:fit.hairlineHeight,foreheadMeasurement:q,foreheadFitError:fit.error});$('landmarkStatus').textContent='自動推定：額 '+(q.ratio*100).toFixed(1)+'%（要確認）'}}catch(e){}}
  if(!initial.global.foreheadMeasurement)$('landmarkStatus').textContent='自動採寸の確信度不足：手動6点で確認してください。';
  // No rear deletion in automatic fitting: a zero/undercut is only an explicit manual choice.
  const minRear=Math.max(.45,Math.min(1.5,initial.settings.rear.length*.78));
  initial.settings.rear.length=Math.max(minRear,initial.settings.rear.length);initial.settings.rear.cut='natural';initial.settings.rear.visible=true;
  initial.global.nape='natural';
  // Separate frontal lock estimates using local edge height and source tangent.
  const ff=analysis.front,mid=(ff.bounds.x0+ff.bounds.x1)*.5,span=Math.max(1,ff.bounds.x1-ff.bounds.x0);
  initial.global.fringeLocks=Object.fromEntries(FRINGE_LOCKS.map((id,i)=>{
   const side=i<3?-1:1,k=i%3,x=mid+side*span*(.055+k*.105);
   const edges=ff.edgeProfile.filter(p=>Math.abs(p[0]-x)<span*.10);
   const depth=edges.length?edges.reduce((n,p)=>n+p[1],0)/edges.length:ff.bounds.y0+ff.upperWidth*.5;
   const length=Math.max(.50,Math.min(1.3,(depth-initial.cal.front.y)/initial.cal.front.scale/Math.max(.15,initial.settings.fringe.length)));
   let vx=0,vy=0,w=0;for(let y=ff.bounds.y0;y<Math.min(ff.bounds.y1,depth);y++)for(let xx=Math.max(0,Math.round(x-span*.07));xx<Math.min(ff.width,Math.round(x+span*.07));xx++){const p=(y*ff.width+xx)*3,q=ff.flow[p+2];if(q>.25){vx+=ff.flow[p]*q;vy+=ff.flow[p+1]*q;w+=q}}
   const angle=w?Math.max(-25,Math.min(25,(Math.PI/2-Math.abs(.5*Math.atan2(vy,vx)))*180/Math.PI*side*.45)):0;
   return [id,{...LOCK_DEFAULTS[id],length,angle,curve:side*.08,tipCurve:.12+k*.08,taper:.97,shaggy:.30+k*.08}]
  }));
  const frontCal=initial.cal.front,backCal=initial.cal.back;
  const boxOf=(view,k)=>{const m=measurements(partAnalysis)[view][k];return m.bounds};
  const rearBox=boxOf('back',reviewed.halfBun?'rearFree':'bun'),antennaBox=boxOf('front','antenna');
  if(rearBox)initial.settings.rear.length=Math.max(.35,Math.min(2.5,(rearBox[3]/4-backCal.y)/backCal.scale));
  if(antennaBox)initial.settings.antenna.length=Math.max(.2,Math.min(2.5,(antennaBox[3]/4-frontCal.y)/frontCal.scale));
  const required=reviewed.bilateral;
  const topology=sourceTopology(reviewed,initial.settings,state.global,partAnalysis,initial.cal,refs);
  applyReviewed(reviewed,initial.settings,initial.global,topology);const colors=sourceColors(partAnalysis,refs);for(const id of PARTS){const key=id==='rear'?(reviewed.halfBun?'rearFree':'bun'):id;const c=colors[key]||colors.fringe;if(c)initial.settings[id].color=initial.settings[id].tip=c}
  if(reviewed.halfBun)initial.settings.fringe.length=Math.min(.55,Math.max(.35,initial.settings.fringe.length));
  initial.global.topologyAnalysis=topology;progress('画像照合済み：'+reviewed.label+'／パーツ別評価開始');
  for(const v of VIEWS)refs[v].cal=initial.cal[v];sync();check();
  const pause=()=>new Promise(r=>setTimeout(r,0)),density=720;
  let best=clone(initial.settings),part=initial.parting,global=clone(initial.global),bestR=evaluate(best,global,part,density),trial=0;
  const baseline=bestR.result.mean;
  const attempt=async(candidate,pp,gg=global)=>{
   if(!alive())throw Error('生成を中止しました');
   if(trial>=64)return;if(!validTopology(candidate,gg,topology)||!reviewedConstraint(reviewed,candidate,gg))return;
   if(candidate.rear.length<minRear||['fade','undercut'].includes(candidate.rear.cut)||gg.nape==='undercut')return;const r=evaluate(candidate,gg,pp,density);trial++;
   if(r.metrics.topology.valid&&(!bestR.metrics.topology.valid||r.objective>bestR.objective+.0002)){best=clone(candidate);part=pp;global=clone(gg);bestR=r}
   if(trial%3===0){progress('髪型候補 '+trial+'件比較中・輪郭 '+Math.round(bestR.result.mean*100)+'%');await pause()}
  };
  // Initial source-measured style is a real candidate, followed by a
  // bounded coordinate search, not a predetermined character hairstyle.
  await attempt(initial.settings,initial.parting,initial.global);
  if(topology.mode!=='loose'){
   for(const y of [initial.settings.rear.tieY-.045,initial.settings.rear.tieY,initial.settings.rear.tieY+.045]){const c=clone(best);c.rear.tieY=c.side.tieY=Math.max(.25,Math.min(.92,y));await attempt(c,part)}
   for(const gather of [.65,.8,.95]){const c=clone(best);c.side.gather=gather;await attempt(c,part)}
   if(topology.mode==='half')for(const rearGather of [.4,.6,.8])await attempt(best,part,{...global,rearGather});
   if(topology.mode==='bun'||reviewed.halfBun)for(const bunRadius of [.08,.12,.18])await attempt(best,part,{...global,bunRadius});else for(const tieTailLength of [.2,.36,.55])await attempt(best,part,{...global,tieTailLength});
  }
  // Part-wise candidate rounds. All parts are visited before local guide tweaks.
  for(const id of PARTS){
   const seed=initial.settings[id].length;
   for(const length of [Math.max(.14,seed*.82),seed,Math.min(2.5,seed*1.18)]){const c=clone(best);if(id==='rear'&&length<minRear)continue;if(id==='fringe'&&(length>.57||length<.12))continue;c[id].length=length;await attempt(c,part)}
   for(const width of [.75,1.15]){const c=clone(best);c[id].width=width;await attempt(c,part)}
  }
  for(const width of [.045,.07,.09])await attempt(best,part,{...global,braidLeftWidth:width,braidRightWidth:width});
  for(const antennaCurve of [-.5,0,.5]){const c=clone(best);c.antenna.antennaCurve=antennaCurve;await attempt(c,part)}
  for(const id of FRINGE_LOCKS){for(const scale of [.87,1.13]){const next=clone(global);next.sourceGuides[id].points=next.sourceGuides[id].points.map((p,i)=>[p[0],p[1]*(1+(scale-1)*i/5),p[2],p[3]]);await attempt(best,part,next)}}
  for(const p of [initial.parting-.08,initial.parting+.08])await attempt(best,p);
  if(!alive())throw Error('生成を中止しました');
  progress('CPU 2,400本で最終比較中（表示モデル維持）');await pause();
  const old=evaluate(state.settings,{...state.global,sourceViewSwap:initial.global.sourceViewSwap},state.parting,12000),next=evaluate(best,global,part,12000);
  // A low-resolution search must not overwrite a better full-density
  // candidate. Keep source-derived colors independently of geometry.
  if(!next.metrics.topology.valid||!reviewedConstraint(reviewed,best,global)||next.metrics.parts?.mean==null)throw Error('結髪構造検査不合格：既存モデルを維持');
  const oldValid=reviewedConstraint(reviewed,state.settings,state.global)&&validTopology(state.settings,state.global,topology)&&old.metrics.topology.valid&&!!state.global.partReviewId;
  global.partReviewId=reviewed.id;const accepted=!oldValid||next.objective>=old.objective-.0001,chosen=accepted?best:clone(state.settings);
  for(const id of PARTS){chosen[id].color=initial.settings[id].color;chosen[id].tip=initial.settings[id].tip}
  api.apply(chosen,accepted?global:state.global,accepted?part:state.parting);const final=accepted?next:old;report(final);
  const result={character,mean:final.result.mean,views:Object.fromEntries(VIEWS.map(v=>[v,final.result.views[v].iou])),trials:trial,baseline:old.result.mean,accepted,reviewOnly:true,requiredBilateralBraids:required,source:manual?'manual-four-views':(refs.front.sourceKind||'registered'),topologyReviewRequired:true,foreheadMeasurement:global.foreheadMeasurement||null,splineRevision:'P614',partReviewId:reviewed.id,partRecognition:{method:match.method,distances:match.distances,measurements:measurements(partAnalysis),sourceLabel:reviewed.label,sourceViewSwap:match.sourceViewSwap,viewMap:match.viewMap,calibration:initial.cal,sourceColors:colors,accessoryGeometry:false,reviewRequired:true},topologyAnalysis:topology,topologyGeometry:final.metrics.topology,sourceGuideConfidence:null,sourceStyle:reviewed.fringe,metrics:final.metrics,approximate:true,flowAgreement:final.flow,combinedScore:final.objective};
  msg('結髪 '+topology.mode+' / 自動生成完了・輪郭 '+Math.round(result.mean*100)+'% / 毛流れ '+Math.round(result.flowAgreement*100)+'%（推定）');return result;
 }finally{running=false;$('refFit').disabled=false}
 }
 $('refFit').onclick=async()=>{try{await api.autoGenerate()}catch(e){msg(e.message)}};
 let loadEpoch=0;
 async function loadRegistered(entry,baseUrl){
  measured=null;partAnalysis=null;reviewed=null;lastPartReport=null;manual=false;landmarks=[];$('partStatus').textContent='原画読込中';$('partScores').textContent='';$('landmarkStatus').textContent='未採寸';const epoch=++loadEpoch;for(const el of document.querySelectorAll('[data-reference-file]'))el.value='';for(const v of VIEWS){const r=refs[v];r.image=null;r.mask.fill(0);r.samples=[];r.stroke=[];r.pred=null}
  sync();$('refScores').textContent='';msg('登録済み原画を取得中');
  const rows=await Promise.all(VIEWS.map(async v=>{
   const item=entry.hair.views[v],get=async url=>{const res=await fetch(new URL(url,baseUrl));if(!res.ok)throw Error(url);return createImageBitmap(await res.blob())};
   const im=await get(item.url),c=document.createElement('canvas');c.width=c.height=SIZE;const x=c.getContext('2d',{willReadFrequently:true});x.fillStyle='#ffffff';x.fillRect(0,0,SIZE,SIZE);const high=highImage(im),highRect=rectFor(im.width,im.height);const k=Math.min(SIZE/im.width,SIZE/im.height),w=im.width*k,h=im.height*k,ox=(SIZE-w)/2,oy=(SIZE-h)/2;x.drawImage(im,ox,oy,w,h);im.close();const image=x.getImageData(0,0,SIZE,SIZE),mask=new Uint8Array(SIZE*SIZE);let highMask=null;
   if(item.mask){const mi=await get(item.mask);const hc=document.createElement('canvas');hc.width=hc.height=512;const hx=hc.getContext('2d');hx.fillStyle='#000';hx.fillRect(0,0,512,512);hx.drawImage(mi,highRect.x,highRect.y,highRect.w,highRect.h);const hd=hx.getImageData(0,0,512,512).data;highMask=new Uint8Array(512*512);for(let i=0;i<highMask.length;i++)highMask[i]=hd[i*4]>127?1:0;x.fillStyle='#000';x.fillRect(0,0,SIZE,SIZE);x.drawImage(mi,ox,oy,w,h);mi.close();const a=x.getImageData(0,0,SIZE,SIZE).data;for(let i=0;i<mask.length;i++)mask[i]=a[i*4]>127?1:0}
   const box=item.bbox||[0,0,item.native_size[0],item.native_size[1]];return [v,{image,high,highRect,highMask,mask,sourceKind:item.source_kind,samples:item.median_rgb?[item.median_rgb]:[],stroke:[],pred:null,cal:{x:ox+(box[0]+box[2])*.5*k,y:oy+box[1]*k,scale:Math.max(25,Math.min(180,(box[3]-box[1])*k*.85))}}]
  }));
  if(epoch!==loadEpoch)return;for(const [v,r] of rows)refs[v]=r;current='front';sync();msg('4方向原画を自動設定。輪郭マスク・位置は初期推定のため確認してください。');
 }
 sync();return {refs,loadRegistered,autoFit,isManual:()=>manual,dispose:()=>target.dispose()};
}

