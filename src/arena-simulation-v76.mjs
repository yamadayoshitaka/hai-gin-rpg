import * as T from 'three';
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const distance=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
const N=50,ATTACK_DURATION=.56,ATTACK_CONTACT=.29,FALL_DURATION=.85;
export function makeSimulation(stage){
 const soldiers=[];let elapsed=0,damageEvents=0,winner=null;
 const valid=(x,z)=>stage.passable(x,z)&&!stage.indoor(V(x,0,z));
 // Find the most open deployment patch near the stage entry; no overlapping spawns.
 const offsets=[];for(let team=0;team<2;team++)for(let i=0;i<N;i++)offsets.push({team,i,x:(i%10-4.5)*1.55,z:(team?1:-1)*(7.5+Math.floor(i/10)*1.55)});
 let best={x:0,z:0,score:-1};for(const z of [0,12,-12,24,-24,36,-36])for(const x of [0,12,-12,24,-24,36,-36]){const score=offsets.reduce((n,o)=>n+Number(valid(x+o.x,z+o.z)),0);if(score>best.score)best={x,z,score}}
 const center=V(best.x,0,best.z);
 for(const o of offsets){let x=best.x+o.x,z=best.z+o.z,found=false;for(let k=0;k<400;k++){const r=k===0?0:Math.ceil(k/12)*.65,a=k*2.399963;const xx=x+Math.cos(a)*r,zz=z+Math.sin(a)*r;if(valid(xx,zz)&&!soldiers.some(s=>Math.hypot(xx-s.x,zz-s.z)<1.05)){x=xx;z=zz;found=true;break}}if(!found)throw new Error('集団戦の配置可能地点が不足しています');soldiers.push({id:soldiers.length,team:o.team,x,z,hp:100,yaw:o.team?Math.PI:0,phase:(o.i*.173)%1,action:'idle',cooldown:.15+(o.i%7)*.11,attackTime:0,deadTime:0,target:-1,blocked:0})}
 const nearEnemy=s=>{let best=null,d=Infinity;for(const e of soldiers){if(e.team===s.team||e.hp<=0)continue;const q=(e.x-s.x)**2+(e.z-s.z)**2;if(q<d){best=e;d=q}}return best};
 const can=(s,x,z)=>valid(x,z)&&!soldiers.some(e=>e!==s&&e.hp>0&&(e.x-x)**2+(e.z-z)**2<.88**2);
 function step(dt=.1){dt=clamp(dt,0,.15);if(winner!==null){for(const s of soldiers)if(s.hp<=0&&s.action!=='down'){s.deadTime+=dt;if(s.deadTime>=FALL_DURATION)s.action='down'}return;}elapsed+=dt;const hits=[];
 for(const s of soldiers){if(s.hp<=0){s.deadTime+=dt;s.action=s.deadTime<FALL_DURATION?'fall':'down';continue}s.cooldown=Math.max(0,s.cooldown-dt);const e=nearEnemy(s);if(!e){s.action='idle';continue}s.target=e.id;const dx=e.x-s.x,dz=e.z-s.z,d=Math.hypot(dx,dz);s.yaw=Math.atan2(dx,dz);
 if(s.attackTime>0){s.attackTime=Math.max(0,s.attackTime-dt);s.action='attack';if(s.attackTime<=ATTACK_CONTACT&&!s.hit){s.hit=true;if(d<1.9){const block=(Math.floor(elapsed*10)+s.id*17+e.id*7)%11===0;hits.push([e,block?4:10+(s.id*13+e.id*3)%9]);damageEvents++}}continue}
 if(d<1.48){s.action='idle';if(!s.cooldown){s.attackTime=ATTACK_DURATION;s.cooldown=.72+(s.id%5)*.09;s.hit=false;s.action='attack'}continue}
 const pace=(2.45+(s.id%7)*.12)*dt,angle=Math.atan2(dx,dz);let moved=false;
 for(const off of [0,.55,-.55,1.15,-1.15,1.75,-1.75]){const a=angle+off*(s.id%2?1:-1),x=s.x+Math.sin(a)*Math.min(pace,d-1.1),z=s.z+Math.cos(a)*Math.min(pace,d-1.1);if(can(s,x,z)){s.x=x;s.z=z;s.phase=(s.phase+dt*1.85)%1;moved=true;break}}
 s.action=moved?'run':'idle';
 }
 for(const [s,n] of hits){if(s.hp<=0)continue;s.hp=Math.max(0,s.hp-n);if(!s.hp){s.action='fall';s.deadTime=0;s.attackTime=0}}
 const alive=[0,0];for(const s of soldiers)if(s.hp>0)alive[s.team]++;if(!alive[0]||!alive[1])winner=alive[0]?0:alive[1]?1:2;
 }
 function audit(){const alive=[0,0],hp=[0,0];for(const s of soldiers){alive[s.team]+=Number(s.hp>0);hp[s.team]+=s.hp}return {total:soldiers.length,teams:[50,50],alive,hp,elapsed,damageEvents,winner,positions:soldiers.map(s=>[s.x,s.z]),actions:soldiers.map(s=>s.action)}}
 return {soldiers,center,step,audit};
}
// Bake the currently equipped, skinned character into actual posed surface meshes.
// Spatial clustering reduces draw cost without replacing bodies by primitive figures.
function bake(actor,cell){
 actor.updateMatrixWorld(true);
 const pos=[],colors=[],indices=[],map=new Map(),point=V(),color=new T.Color();
 const vertex=(p,c)=>{const k=[Math.round(p.x/cell),Math.round(p.y/cell),Math.round(p.z/cell),Math.round(c.r*12),Math.round(c.g*12),Math.round(c.b*12)].join(',');let i=map.get(k);if(i===undefined){i=pos.length/3;map.set(k,i);pos.push(p.x,p.y,p.z);colors.push(c.r,c.g,c.b)}return i};
 actor.traverseVisible(o=>{if(!o.isMesh||!o.geometry?.attributes.position)return;const g=o.geometry,idx=g.index,mat=Array.isArray(o.material)?o.material:[o.material],groups=g.groups.length?g.groups:[{start:0,count:idx?idx.count:g.attributes.position.count,materialIndex:0}];for(const group of groups){const m=mat[group.materialIndex]||mat[0];if(!m||m.visible===false||m.opacity<.18)continue;color.copy(m.color||new T.Color(0xaab0b8));const cache=new Map();const get=i=>{if(cache.has(i))return cache.get(i);o.getVertexPosition(i,point);point.applyMatrix4(o.matrixWorld);const n=vertex(point,color);cache.set(i,n);return n};const max=Math.min(group.start+group.count,idx?idx.count:g.attributes.position.count);for(let i=group.start;i+2<max;i+=3){const a=get(idx?idx.getX(i):i),b=get(idx?idx.getX(i+1):i+1),c=get(idx?idx.getX(i+2):i+2);if(a!==b&&b!==c&&a!==c)indices.push(a,b,c)}}});
 if(!indices.length)throw Error('人物ポーズの生成に失敗');
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('color',new T.Float32BufferAttribute(colors,3));g.setIndex(indices);g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();return g;
}
export async function createBattleSimulation(api,stage,root,ui){
 let model=makeSimulation(stage),acc=0,paused=false,speed=1,view='wide',visualTime=0,lastDraw=-Infinity,focusId=-1,disposed=false,focusLive=false;
 const group=new T.Group(),material=new T.MeshStandardMaterial({vertexColors:true,roughness:.68,metalness:.12}),poses={},geometries=[],meshes=[];
 const batches=[['idle','ready_sword',[.1]],['run','run',[0,.25,.5,.75]],['attack','slash_diag',[.12,.36,.56,.82]],['fall','fall_back',[.22,.48,.76]],['down','down',[1]]];
 try{
 for(const [name,clip,phases] of batches){poses[name]=[];for(const phase of phases){await new Promise(r=>setTimeout(r,0));api.setFootContext(null);api.setLockMove(0,0,false,clip==='run'?2.55:null);api.sample(clip,phase);const far=bake(api.actor,.065),near=bake(api.actor,.035);const levels=[far,near].map(g=>{geometries.push(g);const m=new T.InstancedMesh(g,material,100);m.count=0;m.frustumCulled=false;m.instanceMatrix.setUsage(T.DynamicDrawUsage);group.add(m);meshes.push(m);return m});poses[name].push(levels);ui.status.textContent='人物ポーズ生成 '+geometries.length/2+'/13'} }
 }catch(e){for(const g of geometries)g.dispose();material.dispose();throw e}finally{api.restore()}
 const ringGeometry=new T.RingGeometry(.39,.50,16);ringGeometry.rotateX(-Math.PI/2);const ringMaterial=new T.MeshBasicMaterial({side:T.DoubleSide,transparent:true,opacity:.85,depthWrite:false});const rings=new T.InstancedMesh(ringGeometry,ringMaterial,100);rings.count=0;rings.frustumCulled=false;group.add(rings);root.add(group);
 const matrix=new T.Matrix4(),q=new T.Quaternion(),scale=V(1,1,1),axis=V(0,1,0),p=V();const tint=[new T.Color(0xb7dfff),new T.Color(0xffc3ba)],marker=[new T.Color(0x329fff),new T.Color(0xff4d45)];
 function camera(mode){view=mode;const center=model.center.clone();center.y=stage.ground(center.x,center.z)+1;if(mode==='near'){const living=model.soldiers.filter(s=>s.hp>0);const s=living.find(s=>s.action==='attack')||living[0];if(s){focusId=s.id;center.set(s.x,stage.ground(s.x,s.z)+1,s.z)}}else focusId=-1;api.controls.target.copy(center);api.camera.position.copy(center).add(mode==='near'?V(2.0,1.0,3.5):V(23,38,34));api.controls.update();lastDraw=-Infinity;if(mode!=='near'){api.actor.visible=false;focusLive=false}}
 function draw(force=false){if(!force&&visualTime-lastDraw<.05)return;lastDraw=visualTime;for(const m of meshes)m.count=0;const focus=view==='near'?model.soldiers[focusId]:null;focusLive=!!focus;api.actor.visible=focusLive;if(focus){const clip={idle:'ready_sword',run:'run',attack:'slash_diag',fall:'fall_back',down:'down'}[focus.action]||'ready_sword',phase=focus.action==='run'?focus.phase:focus.action==='attack'?1-focus.attackTime/ATTACK_DURATION:focus.action==='fall'?focus.deadTime/FALL_DURATION:focus.action==='down'?1:.5;api.setLockMove(0,0,false,focus.action==='run'?2.8:null);api.sample(clip,clamp(phase,0,1));const yawQ=new T.Quaternion().setFromAxisAngle(V(0,1,0),focus.yaw);api.actor.position.applyQuaternion(yawQ).add(V(focus.x,stage.ground(focus.x,focus.z),focus.z));api.actor.quaternion.premultiply(yawQ);api.actor.updateMatrixWorld(true);api.facePlane()}let count=0;const nearSet=new Set([...model.soldiers].sort((a,b)=>Math.hypot(a.x-api.camera.position.x,a.z-api.camera.position.z)-Math.hypot(b.x-api.camera.position.x,b.z-api.camera.position.z)).slice(0,8).filter(s=>Math.hypot(s.x-api.camera.position.x,s.z-api.camera.position.z)<18).map(s=>s.id));for(const s of model.soldiers){const list=poses[s.action]||poses.idle,phase=s.action==='run'?s.phase:s.action==='attack'?1-s.attackTime/ATTACK_DURATION:s.action==='fall'?s.deadTime/FALL_DURATION:0,index=Math.min(list.length-1,Math.floor(clamp(phase,0,.999)*list.length)),m=list[index][nearSet.has(s.id)?1:0],y=stage.ground(s.x,s.z);p.set(s.x,y,s.z);q.setFromAxisAngle(axis,s.yaw);matrix.compose(p,q,scale);if(!focus||s.id!==focus.id){m.setMatrixAt(m.count,matrix);m.setColorAt(m.count,tint[s.team]);m.count++}if(s.hp>0){matrix.makeTranslation(s.x,y+.027,s.z);rings.setMatrixAt(count,matrix);rings.setColorAt(count,marker[s.team]);count++}}for(const m of meshes){m.instanceMatrix.needsUpdate=true;if(m.instanceColor)m.instanceColor.needsUpdate=true}rings.count=count;rings.instanceMatrix.needsUpdate=true;if(rings.instanceColor)rings.instanceColor.needsUpdate=true;const a=model.audit();ui.blue.textContent=a.alive[0]+'/50';ui.red.textContent=a.alive[1]+'/50';ui.status.textContent=a.winner!==null?(a.winner===2?'引き分け':a.winner===0?'青軍 勝利':'赤軍 勝利'):Math.floor(a.elapsed)+'秒 ｜ '+a.damageEvents+' 命中';ui.pause.textContent=paused?'再開':'一時停止'}
 function tick(dt){visualTime+=dt;if(!paused){acc=Math.min(.8,acc+dt*speed);let n=0;while(acc>=.05&&n++<16){model.step(.05);acc-=.05}stage.world?.update(dt)}if(view==='near'&&focusId>=0){const s=model.soldiers[focusId];if(s&&s.hp>0){const target=V(s.x,stage.ground(s.x,s.z)+1,s.z),delta=target.sub(api.controls.target).multiplyScalar(Math.min(1,dt*2));api.controls.target.add(delta);api.camera.position.add(delta)}}api.controls.update();stage.stream(view==='near'?api.controls.target:model.center,visualTime);draw()}
 function reset(){model=makeSimulation(stage);acc=0;paused=false;camera(view);draw(true)}
 function dispose(){if(disposed)return;disposed=true;api.actor.visible=true;group.removeFromParent();for(const m of meshes)m.dispose();rings.dispose();for(const g of geometries)g.dispose();ringGeometry.dispose();ringMaterial.dispose();material.dispose()}
 camera('wide');draw(true);
 return {tick,reset,dispose,camera,audit:()=>({...model.audit(),bakedPoses:geometries.length/2,nearTriangles:geometries[1].index.count/3,farTriangles:geometries[0].index.count/3,focusLive,focusId,paused,speed}),pause(){paused=!paused;draw(true)},speed(n){speed=n},testAdvance(seconds){for(let i=0;i<seconds*10;i++)model.step(.1);draw(true);return model.audit()}};
}
