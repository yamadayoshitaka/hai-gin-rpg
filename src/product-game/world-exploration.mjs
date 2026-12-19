import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
export function bindExplorationInput(stick,knob,canvas){
 let sx=0,sy=0,pointer=null,drag=null,yaw=0,pitch=-.12;const keys=new Set();
 function move(e){const b=stick.getBoundingClientRect(),travel=Math.max(16,(Math.min(b.width,b.height)-knob.offsetWidth)/2-3),x=(e.clientX-b.left-b.width/2)/travel,y=(e.clientY-b.top-b.height/2)/travel,l=Math.max(1,Math.hypot(x,y));sx=x/l;sy=y/l;knob.style.transform='translate('+sx*travel+'px,'+sy*travel+'px)';}
 function stop(e){if(e&&e.pointerId!==pointer)return;pointer=null;sx=sy=0;knob.style.transform='';}
 stick.addEventListener('pointerdown',e=>{if(pointer!==null)return;e.preventDefault();pointer=e.pointerId;stick.setPointerCapture(pointer);move(e);});
 stick.addEventListener('pointermove',e=>{if(e.pointerId===pointer){e.preventDefault();move(e);}});
 for(const event of ['pointerup','pointercancel','lostpointercapture'])stick.addEventListener(event,stop);
 canvas.addEventListener('pointerdown',e=>{if(drag)return;drag={id:e.pointerId,x:e.clientX,y:e.clientY};canvas.setPointerCapture(e.pointerId);});
 canvas.addEventListener('pointermove',e=>{if(drag?.id!==e.pointerId)return;yaw+=(e.clientX-drag.x)*.005;pitch=T.MathUtils.clamp(pitch-(e.clientY-drag.y)*.005,-.8,.8);drag.x=e.clientX;drag.y=e.clientY;});
 for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(event,e=>{if(drag?.id===e.pointerId)drag=null;});
 window.addEventListener('keydown',e=>{if(['w','a','s','d','shift','arrowup','arrowdown','arrowleft','arrowright'].includes(e.key.toLowerCase())){keys.add(e.key.toLowerCase());e.preventDefault();}});
 window.addEventListener('keyup',e=>keys.delete(e.key.toLowerCase()));window.addEventListener('blur',()=>{keys.clear();stop();drag=null;});
 return {read(){let x=sx+ +(keys.has('d')||keys.has('arrowright'))- +(keys.has('a')||keys.has('arrowleft')),y=sy+ +(keys.has('s')||keys.has('arrowdown'))- +(keys.has('w')||keys.has('arrowup'));const l=Math.hypot(x,y);if(l<.10)x=y=0;else if(l>1){x/=l;y/=l;}return {x,y,yaw,pitch,sprint:keys.has('shift'),dx:x*Math.cos(yaw)-y*Math.sin(yaw),dz:x*Math.sin(yaw)+y*Math.cos(yaw)};}};
}
import {loadProductCharacter} from './product-model-loader.mjs';
async function heroineBlob(report){report('女主人公の独立GLBを確認中');return (await loadProductCharacter('commander-female')).blob;}
export function createExplorationActor(scene,report){
 const root=new T.Group();scene.add(root);
 const placeholder=new T.Group(),body=new T.Mesh(new T.CapsuleGeometry(.24,.80,4,8),new T.MeshStandardMaterial({color:0x364d77})),head=new T.Mesh(new T.SphereGeometry(.16,12,8),new T.MeshStandardMaterial({color:0xd8b59a}));body.position.y=.77;head.position.y=1.48;placeholder.add(body,head);placeholder.visible=false;root.add(placeholder);
 let mixer=null,clips=[],action=null,loading=false;
 return {root,async load(){if(loading||mixer)return;loading=true;try{const blob=await heroineBlob(report),g=await new GLTFLoader().parseAsync(await blob.arrayBuffer(),'');if(!g.animations.some(a=>a.name==='walk')||!g.animations.some(a=>a.name==='idle'))throw Error('歩行・待機モーションなし');g.scene.updateMatrixWorld(true);const bounds=new T.Box3().setFromObject(g.scene);g.scene.position.y-=bounds.min.y;root.add(g.scene);placeholder.visible=false;mixer=new T.AnimationMixer(g.scene);clips=g.animations;const missing=['crouch_idle','crouch_walk'].filter(n=>!clips.some(a=>a.name===n));report(missing.length?'女主人公：潜伏モーション不足':'女主人公：読込完了');}catch(e){report('女主人公：'+e.message+'（人物未読込）');}finally{loading=false;}},update(feet,yaw,moving,crouching,speed,dt,gait){root.position.copy(feet);const target=Math.PI-yaw;root.rotation.y+=Math.atan2(Math.sin(target-root.rotation.y),Math.cos(target-root.rotation.y))*(1-Math.exp(-dt*16));if(!mixer){placeholder.scale.y=crouching?.75:1;return;}let name=crouching?(moving?'crouch_walk':'crouch_idle'):(moving?(gait==='run'?'run':'walk'):'idle');if(!clips.some(c=>c.name===name))name=moving?'walk':'idle';if(action?.getClip().name!==name){const next=mixer.clipAction(clips.find(c=>c.name===name));action?.fadeOut(.15);next.reset().setLoop(T.LoopRepeat,Infinity).fadeIn(.15).play();action=next;}if(moving)action.setEffectiveTimeScale(T.MathUtils.clamp(speed/(name==='crouch_walk'?2.65:name==='run'?4.2:2.1),.65,1.85));else action.setEffectiveTimeScale(1);mixer.update(dt);}};
}
