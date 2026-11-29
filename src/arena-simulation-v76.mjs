import * as T from 'three';
import {reduceHumanGeometry} from './arena-enemy-lod.js?v=7.6.4';
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const distance=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
const N=50,ATTACK_DURATION=.56,ATTACK_CONTACT=.29,FALL_DURATION=.85,RECOVER_DURATION=1.30,HIT_DURATION=.27;const attacks=['attack','attackLow','attackHigh'];const motion={idle:'ready_sword',run:'run',strafe:'walk',attack:'slash_diag',attackLow:'low_cut_true',attackHigh:'high_quick',guard:'sword_guard',hit:'hit_torso',fall:'fall_back',down:'down',recover:'recover'};const isAttack=s=>attacks.includes(s.action);
export function makeSimulation(stage){
 const soldiers=[];let elapsed=0,damageEvents=0,winner=null,knockdownEvents=0,recoveryEvents=0,guardEvents=0;const soundEvents=[];const emit=(kind,s,dead=false)=>{if(soundEvents.length<256)soundEvents.push({kind,id:s.id,x:s.x,z:s.z,dead})};const usedAttacks=new Set();let controlled=-1,command={x:0,z:0,guard:false,attack:-1};function select(id){if(id!==-1&&(!soldiers[id]||soldiers[id].hp<=0))return false;controlled=id;command={x:0,z:0,guard:false,attack:-1};return true}function input(p){command={...command,...p};command.x=clamp(Number(command.x)||0,-1,1);command.z=clamp(Number(command.z)||0,-1,1)}
 const valid=(x,z)=>stage.passable(x,z)&&!stage.indoor(V(x,0,z));
 // Find the most open deployment patch near the stage entry; no overlapping spawns.
 const offsets=[];for(let team=0;team<2;team++)for(let i=0;i<N;i++)offsets.push({team,i,x:(i%10-4.5)*1.55,z:(team?1:-1)*(7.5+Math.floor(i/10)*1.55)});
 let best={x:0,z:0,score:-1};for(const z of [0,12,-12,24,-24,36,-36])for(const x of [0,12,-12,24,-24,36,-36]){const score=offsets.reduce((n,o)=>n+Number(valid(x+o.x,z+o.z)),0);if(score>best.score)best={x,z,score}}
 const center=V(best.x,0,best.z);
 for(const o of offsets){let x=best.x+o.x,z=best.z+o.z,found=false;for(let k=0;k<400;k++){const r=k===0?0:Math.ceil(k/12)*.65,a=k*2.399963;const xx=x+Math.cos(a)*r,zz=z+Math.sin(a)*r;if(valid(xx,zz)&&!soldiers.some(s=>Math.hypot(xx-s.x,zz-s.z)<1.05)){x=xx;z=zz;found=true;break}}if(!found)throw new Error('集団戦の配置可能地点が不足しています');soldiers.push({id:soldiers.length,team:o.team,x,z,hp:100,yaw:o.team?Math.PI:0,phase:(o.i*.173)%1,action:'idle',cooldown:.15+(o.i%7)*.11,attackTime:0,deadTime:0,target:-1,blocked:0,stagger:0,knock:0,knockdowns:0,attackKind:0,strikes:0,renderYaw:o.team?Math.PI:0,renderX:x,renderZ:z})}
 const nearEnemy=s=>{let best=null,d=Infinity;for(const e of soldiers){if(e.team===s.team||e.hp<=0)continue;const q=(e.x-s.x)**2+(e.z-s.z)**2;if(q<d){best=e;d=q}}return best};
 const can=(s,x,z)=>valid(x,z)&&!soldiers.some(e=>e!==s&&e.hp>0&&(e.x-x)**2+(e.z-z)**2<.88**2);
 function step(dt=.1){dt=clamp(dt,0,.15);if(winner!==null){for(const s of soldiers)if(s.hp<=0&&s.action!=='down'){s.deadTime+=dt;if(s.deadTime>=FALL_DURATION)s.action='down'}return;}elapsed+=dt;const hits=[];
 for(const s of soldiers){if(s.hp<=0){s.deadTime+=dt;s.action=s.deadTime<FALL_DURATION?'fall':'down';continue}s.cooldown=Math.max(0,s.cooldown-dt);if(s.knock>0){s.knock+=dt;if(s.knock<FALL_DURATION){s.action='fall';continue}if(s.knock<FALL_DURATION+.30){s.action='down';continue}if(s.knock<FALL_DURATION+.30+RECOVER_DURATION){s.action='recover';continue}s.knock=0;recoveryEvents++;s.action='idle'}if(s.stagger>0){s.stagger=Math.max(0,s.stagger-dt);s.action='hit';continue}const e=nearEnemy(s);if(!e){s.action='idle';continue}s.target=e.id;const dx=e.x-s.x,dz=e.z-s.z,d=Math.hypot(dx,dz);if(s.id!==controlled)s.yaw=Math.atan2(dx,dz);
 if(s.attackTime>0){s.attackTime=Math.max(0,s.attackTime-dt);s.action=attacks[s.attackKind];if(s.attackTime<=ATTACK_CONTACT&&!s.hit){s.hit=true;if(d<1.9&&(s.id!==controlled||Math.cos(s.yaw-Math.atan2(dx,dz))>.15)){const block=e.action==='guard'||(Math.floor(elapsed*10)+s.id*17+e.id*7)%11===0;hits.push([e,block?4:10+(s.id*13+e.id*3)%9,block,s]);damageEvents++}}continue}
 if(s.id===controlled){if(command.attack>=0&&!s.cooldown&&!command.guard){s.attackKind=clamp(command.attack|0,0,2);command.attack=-1;s.yaw=Math.atan2(dx,dz);s.attackTime=ATTACK_DURATION;s.cooldown=.72;s.hit=false;s.action=attacks[s.attackKind];s.strikes++;usedAttacks.add(s.action);emit('swing',s);continue}if(command.guard){s.yaw=Math.atan2(dx,dz);s.action='guard';continue}const mag=Math.hypot(command.x,command.z);if(mag>.01){const pace=3.4*dt/Math.max(1,mag),mx=command.x*pace,mz=command.z*pace;let moved=false;for(const [x,z] of [[s.x+mx,s.z+mz],[s.x+mx,s.z],[s.x,s.z+mz]])if(Math.hypot(x-s.x,z-s.z)>1e-5&&can(s,x,z)){s.x=x;s.z=z;moved=true;break}if(moved){s.yaw=Math.atan2(command.x,command.z);const oldPhase=s.phase;s.phase=(s.phase+dt*2)%1;if(Math.floor(oldPhase*2)!==Math.floor(s.phase*2))emit('step',s);s.action='run'}else s.action='idle'}else s.action='idle';continue}
 if(d<1.48){s.action=s.cooldown>.18&&s.id%4===0?'guard':'idle';if(!s.cooldown){s.attackKind=(s.id+s.strikes++)%attacks.length;s.attackTime=ATTACK_DURATION;s.cooldown=.72+(s.id%5)*.09;s.hit=false;s.action=attacks[s.attackKind];usedAttacks.add(s.action);emit('swing',s)}continue}
 const pace=(2.45+(s.id%7)*.12)*dt,angle=Math.atan2(dx,dz);let moved=false;
 for(const off of [0,.55,-.55,1.15,-1.15,1.75,-1.75]){const a=angle+off*(s.id%2?1:-1),x=s.x+Math.sin(a)*Math.min(pace,d-1.1),z=s.z+Math.cos(a)*Math.min(pace,d-1.1);if(can(s,x,z)){s.x=x;s.z=z;const oldPhase=s.phase;s.phase=(s.phase+dt*1.85)%1;if(Math.floor(oldPhase*2)!==Math.floor(s.phase*2))emit('step',s);s.action=Math.abs(off)>.5?'strafe':'run';if(s.action==='run')s.yaw=a;moved=true;break}}
 if(!moved)s.action='idle';
 }
 for(const [s,n,blocked,source] of hits){if(s.hp<=0)continue;s.hp=Math.max(0,s.hp-n);emit(blocked?'guard':'hit',s);if(!s.hp){emit('fall',s,true);s.action='fall';s.deadTime=0;s.attackTime=0;s.knock=0;s.stagger=0;continue}if(blocked){guardEvents++;continue}if(s.knock>0)continue;const heavy=source.attackKind===1&&(source.strikes+source.id+s.id)%5===0&&s.knockdowns<2&&s.hp>16;if(heavy){emit('fall',s);s.knock=.001;s.knockdowns++;knockdownEvents++;s.action='fall';s.attackTime=0;s.stagger=0}else if(!s.attackTime){s.stagger=HIT_DURATION;s.action='hit'}}
 const alive=[0,0];for(const s of soldiers)if(s.hp>0)alive[s.team]++;if(!alive[0]||!alive[1])winner=alive[0]?0:alive[1]?1:2;
 }
 function audit(){const alive=[0,0],hp=[0,0];for(const s of soldiers){alive[s.team]+=Number(s.hp>0);hp[s.team]+=s.hp}return {controlled,controlledHP:soldiers[controlled]?.hp??null,total:soldiers.length,teams:[50,50],alive,hp,elapsed,damageEvents,knockdownEvents,recoveryEvents,guardEvents,attackVariants:[...usedAttacks],winner,positions:soldiers.map(s=>[s.x,s.z]),actions:soldiers.map(s=>s.action)}}
 return {soldiers,center,step,audit,select,input,get controlled(){return controlled},soundState:()=>({winner,elapsed,alive:soldiers.reduce((a,s)=>(a[s.team]+=Number(s.hp>0),a),[0,0])}),drainSound:()=>soundEvents.splice(0)};
}
// Precompute material-preserving vertex animation textures (VAT). Geometry is
// reduced in each original mesh's bind space, NEVER welded across parts/poses.
// Every displayed instance keeps its source UVs, normals and PBR materials.
const batches=[
 ['idle','ready_sword',[.25,.7]],['run','run',[0,.17,.33,.5,.67,.83]],['strafe','walk',[0,.25,.5,.75]],
 ['attack','slash_diag',[.06,.23,.43,.60,.80,.98]],['attackLow','low_cut_true',[.08,.28,.49,.72,.95]],
 ['attackHigh','high_quick',[.08,.28,.49,.72,.95]],['guard','sword_guard',[.55]],['hit','hit_torso',[.12,.38,.75]],
 ['fall','fall_back',[.12,.32,.52,.72,.94]],['down','down',[1]],['recover','recover',[.08,.24,.42,.60,.78,.96]]
];
const phaseFor=s=>s.action==='run'||s.action==='strafe'?s.phase:isAttack(s)?1-s.attackTime/ATTACK_DURATION:s.action==='fall'?(s.hp<=0?s.deadTime:s.knock)/FALL_DURATION:s.action==='recover'?(s.knock-FALL_DURATION-.30)/RECOVER_DURATION:s.action==='hit'?1-s.stagger/HIT_DURATION:s.action==='down'?1:.5;
const textureSlots=['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap','alphaMap','bumpMap','envMap','lightMap','clearcoatMap','clearcoatNormalMap','clearcoatRoughnessMap'];
function signature(m){return JSON.stringify([m.type,m.color?.getHex(),m.emissive?.getHex(),m.emissiveIntensity,m.roughness,m.metalness,m.envMapIntensity,m.opacity,m.transparent,m.alphaTest,m.side,m.vertexColors,m.depthTest,m.depthWrite,m.blending,m.normalScale?.toArray(),m.aoMapIntensity,m.bumpScale,m.clearcoat,m.clearcoatRoughness,m.transmission,...textureSlots.map(k=>m[k]?.uuid||null)])}
function labelOf(o){const a=[];for(let p=o;p;p=p.parent)a.push(p.name,p.userData?.part);return a.concat([].concat(o.material||[]).map(m=>m.name)).join(' ')}
function groupList(g,m){return Array.isArray(m)&&g.groups.length?g.groups:[{start:0,count:g.index?.count||g.attributes.position.count,materialIndex:0}]}
function makeTopology(api,ui){
 const tiers=[[],[],[]],all=[],triangles=[0,0,0],vertices=[0,0,0],materialKeys=new Set(),head=api.bones().find(b=>b?.name==='Head')?.getWorldPosition(V());
 api.actor.updateMatrixWorld(true);
 api.actor.traverseVisible(o=>{
  if(!o.isMesh||!o.geometry?.attributes.position)return;
  const src=o.geometry,labels=labelOf(o),face=/face|skin.?head|r8_skin|eye|iris|cornea|lash|brow|lip|tooth|teeth|tongue|jaw|head/i.test(labels)&&!o.isSkinnedMesh,
   hair=/hair|wig|sublocks|髪/i.test(labels)&&!/(brow|lash)/i.test(labels),
   weapon=/weapon|sword|blade|scabbard/i.test(labels),p=V(),headMask=new Set();
  // Protect the head on a unified skinned body as well as separate face meshes.
  if(o.isSkinnedMesh&&head){const si=src.attributes.skinIndex,sw=src.attributes.skinWeight;const ids=new Set(o.skeleton.bones.map((b,i)=>/head|jaw|eye|brow|lip|tongue/i.test(b.name)?i:-1).filter(i=>i>=0));if(si&&sw&&ids.size)for(let i=0;i<si.count;i++)for(let j=0;j<4;j++){if(ids.has(si.array[i*si.itemSize+j])&&sw.array[i*sw.itemSize+j]>.12){headMask.add(i);break}}}
  src.computeBoundingBox();const box=src.boundingBox.clone().applyMatrix4(o.matrixWorld),size=box.getSize(V()),small=Math.max(size.x,size.y,size.z);
  const mat=[].concat(o.material||[]),count=g=>(g.index?.count||g.attributes.position.count)/3,protect=i=>headMask.has(i),reduce=(div,normalBins,uvBins,minTriangleRatio,keepHead)=>reduceHumanGeometry(src,div,{minVertices:24,normalBins,uvBins,minTriangleRatio,provenance:true,protect:keepHead?protect:undefined}),near=face||hair||weapon?src:reduce(54,4,18,.48,true),midCandidate=face||weapon?src:reduce(hair?48:19,2.5,9,.18,true),farCandidate=reduce(face||hair?19:weapon?12:6,1.25,4,.075,false),mids=count(midCandidate)<=count(near)?midCandidate:near,far=count(farCandidate)<=count(mids)?farCandidate:mids;
  const sources=[near,mids,far];for(const g of new Set([near,midCandidate,farCandidate]))if(g!==src&&!sources.includes(g))g.dispose();all.push({o,src,reduced:[...new Set(sources.filter(g=>g!==src))]});
  for(let level=0;level<3;level++){
   // Only subpixel accessories may be removed from the distant tier. Never
   // remove entire visible face, hair, sword or major armor components.
   if(level===2&&small<.032&&!face&&!hair&&!weapon)continue;
   const g=sources[level],remap=g.userData.arenaSourceIndices,idx=g.index;
   for(const gr of groupList(g,o.material)){
    const m=mat[gr.materialIndex]||mat[0];if(!m||m.visible===false||m.opacity<.02)continue;
    const key=signature(m);materialKeys.add(key);let batch=tiers[level].findLast(b=>b.key===key&&b.refs.length<26000);
    const newBatch=()=>{const b={key,material:m,refs:[],indices:[],uv:[],uv1:[],uv2:[],colors:[],level};tiers[level].push(b);return b};
    if(!batch)batch=newBatch();let local=new Map();
    const add=id=>{if(local.has(id))return local.get(id);const n=batch.refs.length;batch.refs.push({o,i:id});const uv=src.attributes.uv,uv1=src.attributes.uv1,uv2=src.attributes.uv2,col=src.attributes.color;batch.uv.push(uv?.getX(id)??0,uv?.getY(id)??0);batch.uv1.push(uv1?.getX(id)??uv?.getX(id)??0,uv1?.getY(id)??uv?.getY(id)??0);batch.uv2.push(uv2?.getX(id)??uv?.getX(id)??0,uv2?.getY(id)??uv?.getY(id)??0);batch.colors.push(col?.getX(id)??1,col?.getY(id)??1,col?.getZ(id)??1);local.set(id,n);return n};
    const end=Math.min(gr.start+gr.count,idx?.count||g.attributes.position.count),seen=new Set(),clipCache=new Map();
    const behind=id=>{if(!m.clippingPlanes?.length)return false;if(clipCache.has(id))return clipCache.get(id);o.getVertexPosition(id,p).applyMatrix4(o.matrixWorld);const b=m.clippingPlanes.some(pl=>pl.distanceToPoint(p)<-.0001);clipCache.set(id,b);return b};
    for(let k=gr.start;k+2<end;k+=3){const a0=idx?idx.getX(k):k,b0=idx?idx.getX(k+1):k+1,c0=idx?idx.getX(k+2):k+2,a=remap?remap[a0]:a0,b=remap?remap[b0]:b0,d=remap?remap[c0]:c0;if(a===b||b===d||a===d||behind(a)&&behind(b)&&behind(d))continue;
     const tk=[a,b,d].sort((x,y)=>x-y).join(',');if(seen.has(tk))continue;seen.add(tk);
     if(batch.refs.length+3>28000){batch=newBatch();local=new Map()}batch.indices.push(add(a),add(b),add(d));triangles[level]++;
    }
   }
  }
 });
 for(const a of all)for(const g of a.reduced)g.dispose();
 for(let i=0;i<3;i++){tiers[i]=tiers[i].filter(b=>b.indices.length>0);vertices[i]=tiers[i].reduce((n,b)=>n+b.refs.length,0)}
 if(!(triangles[0]>0&&triangles[0]>triangles[1]&&triangles[1]>triangles[2])||materialKeys.size<2)throw Error('3段階LODの品質検証に失敗: '+triangles.join('/'));
 ui.status.textContent='形状・材質検証済み / 3段階LOD';
 return {tiers,triangles,vertices,materialCount:materialKeys.size};
}
function normalMatrices(o){const world=new T.Matrix3().getNormalMatrix(o.matrixWorld);if(!o.isSkinnedMesh)return {world};const m=new T.Matrix4();return {world,bones:o.skeleton.bones.map((b,i)=>new T.Matrix3().getNormalMatrix(m.copy(o.matrixWorld).multiply(o.bindMatrixInverse).multiply(b.matrixWorld).multiply(o.skeleton.boneInverses[i]).multiply(o.bindMatrix)))}}
function cacheSample(o,ids){
 const g=o.geometry,positions=g.attributes.position,normal=g.attributes.normal,skin=g.attributes.skinIndex,weight=g.attributes.skinWeight,mat=normalMatrices(o),out=new Map(),p=V(),n=V(),v=V(),sum=V();
 for(const i of ids){o.getVertexPosition(i,p).applyMatrix4(o.matrixWorld);if(normal){n.fromBufferAttribute(normal,i);const morph=g.morphAttributes.normal,weights=o.morphTargetInfluences;if(morph&&weights){const base=n.clone();for(let j=0;j<morph.length;j++){const w=weights[j]||0;if(w){v.fromBufferAttribute(morph[j],i);if(!g.morphTargetsRelative)v.sub(base);n.addScaledVector(v,w)}}}}else n.set(0,1,0);
  if(mat.bones&&skin&&weight){sum.set(0,0,0);for(let j=0;j<4;j++){const w=weight.array[i*weight.itemSize+j],b=mat.bones[skin.array[i*skin.itemSize+j]];if(w&&b)sum.addScaledVector(v.copy(n).applyMatrix3(b),w)}n.copy(sum).normalize()}else n.applyMatrix3(mat.world).normalize();
  if(!Number.isFinite(p.x+p.y+p.z+n.x+n.y+n.z))throw Error('人物頂点に非有限値');
  const denom=Math.abs(n.x)+Math.abs(n.y)+Math.abs(n.z)||1;let x=n.x/denom,y=n.y/denom;if(n.z<0){const old=x;x=(1-Math.abs(y))*Math.sign(old||1);y=(1-Math.abs(old))*Math.sign(y||1)}
  out.set(i,[p.x,p.y,p.z,x,y]);
 }
 return out;
}
function allocBatch(b,frameCount){const count=b.refs.length,w=Math.min(1024,2**Math.ceil(Math.log2(Math.max(16,count)))),rows=Math.ceil(count/w),h=rows*frameCount;b.w=w;b.rows=rows;b.h=h;b.pos=new Uint16Array(w*h*4);b.norm=new Uint16Array(w*h*2)}
function buildMaterial(b,positionTexture,normalTexture){
 const m=b.material.clone();m.clippingPlanes=null;m.clipShadows=false;
 m.onBeforeCompile=shader=>{
  shader.uniforms.crowdPosition={value:positionTexture};shader.uniforms.crowdNormal={value:normalTexture};shader.uniforms.crowdSize={value:new T.Vector3(b.w,b.rows,b.h)};
  shader.vertexShader=shader.vertexShader.replace('#include <common>',`#include <common>
attribute float crowdVertex;
attribute vec3 crowdPose;
attribute float crowdTeam;
varying float vCrowdTeam;
uniform sampler2D crowdPosition;
uniform sampler2D crowdNormal;
uniform vec3 crowdSize;
vec2 crowdUV(float frame){return vec2((mod(crowdVertex,crowdSize.x)+0.5)/crowdSize.x,(floor(crowdVertex/crowdSize.x)+frame*crowdSize.y+0.5)/crowdSize.z);}
vec3 crowdOct(vec2 v){vec3 n=vec3(v,1.0-abs(v.x)-abs(v.y));if(n.z<0.0)n.xy=(1.0-abs(n.yx))*sign(n.xy+vec2(0.000001));return normalize(n);}
vec3 crowdP(){return mix(texture2D(crowdPosition,crowdUV(crowdPose.x)).xyz,texture2D(crowdPosition,crowdUV(crowdPose.y)).xyz,crowdPose.z);}
vec3 crowdN(){return normalize(mix(crowdOct(texture2D(crowdNormal,crowdUV(crowdPose.x)).rg),crowdOct(texture2D(crowdNormal,crowdUV(crowdPose.y)).rg),crowdPose.z));}
`).replace('#include <beginnormal_vertex>','#include <beginnormal_vertex>\n objectNormal = crowdN();').replace('#include <begin_vertex>','#include <begin_vertex>\n transformed = crowdP();\n vCrowdTeam = crowdTeam;');
  if(b.material.metalness<.25){shader.fragmentShader=shader.fragmentShader.replace('#include <common>','#include <common>\n varying float vCrowdTeam;').replace('#include <color_fragment>','#include <color_fragment>\n float blueCloth=smoothstep(0.035,0.14,diffuseColor.b-diffuseColor.r)*smoothstep(0.015,0.07,diffuseColor.b-diffuseColor.g);\n vec3 redCloth=vec3(diffuseColor.b*0.90,diffuseColor.g*0.53,diffuseColor.r*0.70);\n diffuseColor.rgb=mix(diffuseColor.rgb,redCloth,blueCloth*step(0.5,vCrowdTeam));');}
 };
 m.customProgramCacheKey=()=> 'arena-vat-pbr-v765-'+Number(b.material.metalness<.25);
 return m;
}
async function prepareCrowd(api,ui){
 api.actor.visible=true;api.setFootContext(null);api.setLockMove(0,0,false);api.sample('ready_sword',.25);api.actor.updateMatrixWorld(true);
 const topology=makeTopology(api,ui),all=topology.tiers.flat(),frames={},farFrames={},farMap=new Map(),total=batches.reduce((n,b)=>n+b[2].length,0),ids=new Map(),half=T.DataUtils.toHalfFloat;
 let globalFrame=0,farTotal=0;for(const [action,clip,phases] of batches){farFrames[action]=[];for(let i=0;i<phases.length;i++,globalFrame++){const keep=i===0||i===phases.length-1||i===Math.floor(phases.length/2);if(keep){farMap.set(globalFrame,farTotal);farFrames[action].push({phase:phases[i],frame:farTotal++})}}}
 for(const b of all){allocBatch(b,b.level===2?farTotal:total);for(const {o,i} of b.refs){if(!ids.has(o))ids.set(o,new Set());ids.get(o).add(i)}}
 let frame=0;const expressionAudit={};
 for(const [action,clip,phases] of batches){frames[action]=[];for(const phase of phases){await new Promise(r=>setTimeout(r,0));api.setFootContext(null);api.setLockMove(action==='strafe'?1:0,0,action==='strafe',clip==='run'?2.55:action==='strafe'?2.8:null);api.sample(clip,phase);const face=api.crowdExpression?.(action,phase);if(face){const old=expressionAudit[action];if(!old||face.changed>old.changed)expressionAudit[action]=face}api.actor.updateMatrixWorld(true);const sampled=new Map();for(const [o,indices] of ids)sampled.set(o,cacheSample(o,indices));
  for(const b of all){const row=b.level===2?farMap.get(frame):frame;if(row===undefined)continue;let p=row*b.w*b.rows*4,n=row*b.w*b.rows*2;for(const {o,i} of b.refs){const v=sampled.get(o).get(i);b.pos[p++]=half(v[0]);b.pos[p++]=half(v[1]);b.pos[p++]=half(v[2]);b.pos[p++]=half(1);b.norm[n++]=half(v[3]);b.norm[n++]=half(v[4])}}
  frames[action].push({phase,frame:frame++});ui.status.textContent='戦闘前 最適化 '+frame+'/'+total+' ポーズ';
 }}
 api.restore();
 const meshTiers=[[],[],[]],resources=[],group=new T.Group();let bytes=0;
 function tex(data,w,h,format){const t=new T.DataTexture(data,w,h,format,T.HalfFloatType);t.minFilter=t.magFilter=T.NearestFilter;t.generateMipmaps=false;t.needsUpdate=true;return t}
 try{for(const b of all){bytes+=b.pos.byteLength+b.norm.byteLength;const pt=tex(b.pos,b.w,b.h,T.RGBAFormat),nt=tex(b.norm,b.w,b.h,T.RGFormat),geo=new T.BufferGeometry(),n=b.refs.length,base=new Float32Array(n*3),verts=new Float32Array(n);for(let i=0;i<n;i++){verts[i]=i;for(let j=0;j<3;j++)base[i*3+j]=T.DataUtils.fromHalfFloat(b.pos[i*4+j])}
  geo.setAttribute('position',new T.BufferAttribute(base,3));geo.setAttribute('normal',new T.Float32BufferAttribute(new Float32Array(n*3),3));geo.setAttribute('uv',new T.Float32BufferAttribute(b.uv,2));geo.setAttribute('uv1',new T.Float32BufferAttribute(b.uv1,2));geo.setAttribute('uv2',new T.Float32BufferAttribute(b.uv2,2));geo.setAttribute('color',new T.Float32BufferAttribute(b.colors,3));geo.setAttribute('crowdVertex',new T.BufferAttribute(verts,1));const pose=new T.InstancedBufferAttribute(new Float32Array(100*3),3);pose.setUsage(T.DynamicDrawUsage);geo.setAttribute('crowdPose',pose);const team=new T.InstancedBufferAttribute(new Float32Array(100),1);team.setUsage(T.DynamicDrawUsage);geo.setAttribute('crowdTeam',team);geo.setIndex(b.indices);const m=buildMaterial(b,pt,nt),mesh=new T.InstancedMesh(geo,m,100);mesh.count=0;mesh.visible=false;mesh.frustumCulled=false;mesh.instanceMatrix.setUsage(T.DynamicDrawUsage);group.add(mesh);meshTiers[b.level].push({mesh,pose,team});resources.push({mesh,geo,m,pt,nt});b.refs=null;b.pos=null;b.norm=null;b.uv=null;b.uv1=null;b.uv2=null;b.colors=null;b.indices=null;
 }}catch(e){for(const {mesh,geo,m,pt,nt} of resources){mesh.dispose();geo.dispose();m.dispose();pt.dispose();nt.dispose()}throw e}
 function dispose(){group.removeFromParent();for(const {mesh,geo,m,pt,nt} of resources){mesh.dispose();geo.dispose();m.dispose();pt.dispose();nt.dispose()}}
 return {group,meshTiers,frames,farFrames,farTotal,total,bytes,expressionAudit,triangles:topology.triangles,vertices:topology.vertices,materialCount:topology.materialCount,textures:resources.flatMap(r=>[r.pt,r.nt]),dispose};
}
function bracket(frames,action,phase){const a=frames[action]||frames.idle,u=clamp(phase,0,1);if(a.length===1)return [a[0].frame,a[0].frame,0];if(action==='run'||action==='strafe'){if(u>=a.at(-1).phase)return [a.at(-1).frame,a[0].frame,(u-a.at(-1).phase)/(1-a.at(-1).phase)]}if(u<=a[0].phase)return [a[0].frame,a[0].frame,0];for(let i=1;i<a.length;i++)if(u<=a[i].phase)return [a[i-1].frame,a[i].frame,(u-a[i-1].phase)/(a[i].phase-a[i-1].phase)];return [a.at(-1).frame,a.at(-1).frame,0]}
export async function createBattleSimulation(api,stage,root,ui,audio){
 let model=makeSimulation(stage),acc=0,paused=false,speed=1,view='wide',visualTime=0,focusId=-1,disposed=false,lodCounts=[0,0,0],focusNear=false,frameMs=0,lastUI=-1,dirty=true,renderCount=0,drawCount=0,intro=true,introReady=false,introRenderedAt=0;const lastCamera=new T.Matrix4(),lastProjection=new T.Matrix4();let lastAspect=-1;
 let crowd;try{crowd=await prepareCrowd(api,ui)}catch(e){api.restore();api.actor.visible=true;throw e}
 root.add(crowd.group);api.actor.visible=false;try{ui.status.textContent='GPU事前転送・描画検証中';await api.prepareCrowdGPU(crowd,root);ui.status.textContent='3段階LOD準備完了'}catch(e){crowd.dispose();api.actor.visible=true;throw e}
 const ringGeometry=new T.RingGeometry(.37,.43,20);ringGeometry.rotateX(-Math.PI/2);const ringMaterial=new T.MeshBasicMaterial({side:T.DoubleSide,transparent:true,opacity:.72,depthWrite:false});const rings=new T.InstancedMesh(ringGeometry,ringMaterial,100);rings.count=0;rings.frustumCulled=false;crowd.group.add(rings);
 const matrix=new T.Matrix4(),q=new T.Quaternion(),scale=V(1,1,1),axis=V(0,1,0),p=V(),marker=[new T.Color(0x329fff),new T.Color(0xff4d45)],frustum=new T.Frustum(),vp=new T.Matrix4(),sphere=new T.Sphere(V(),1.6);
 function camera(mode){view=mode;const center=model.center.clone();center.y=stage.ground(center.x,center.z)+1;focusId=-1;if(mode==='near'){const living=model.soldiers.filter(s=>s.hp>0),s=model.soldiers[model.controlled]||living.find(isAttack)||living[0]||model.soldiers[0];if(s){focusId=s.id;center.set(s.x,stage.ground(s.x,s.z)+1,s.z)}}const damping=api.controls.enableDamping;api.controls.enableDamping=false;api.controls.update();api.controls.target.copy(center);api.camera.position.copy(center).add(mode==='near'?V(2.0,1.0,3.5):V(23,38,34));api.controls.update();api.controls.enableDamping=damping;api.camera.updateMatrixWorld(true);draw(0,true)}
 function draw(dt=0,force=false){dirty=true;drawCount++;const started=performance.now();api.camera.updateMatrixWorld(true);frustum.setFromProjectionMatrix(vp.multiplyMatrices(api.camera.projectionMatrix,api.camera.matrixWorldInverse));const visible=[],cam=api.camera.position;for(const s of model.soldiers){const a=force?1:1-Math.exp(-dt*24);s.renderX+=(s.x-s.renderX)*a;s.renderZ+=(s.z-s.renderZ)*a;const delta=Math.atan2(Math.sin(s.yaw-s.renderYaw),Math.cos(s.yaw-s.renderYaw));s.renderYaw+=delta*a;const y=stage.ground(s.renderX,s.renderZ),d=Math.hypot(s.renderX-cam.x,y+.85-cam.y,s.renderZ-cam.z);sphere.center.set(s.renderX,y+.8,s.renderZ);if(frustum.intersectsSphere(sphere)||(s.id===focusId&&view==='near'))visible.push({s,y,d})}
  visible.sort((a,b)=>a.s.id===focusId?-1:b.s.id===focusId?1:(a.d-(a.s.lod===0?.6:0))-(b.d-(b.s.lod===0?.6:0)));const rows=[[],[],[]];for(const item of visible){const {s,d}=item,near=(s.id===focusId&&view==='near'||d<(s.lod===0?10.5:9))&&rows[0].length<8,mid=d<(s.lod===1?28:24)&&rows[1].length<24,level=near?0:mid?1:2;rows[level].push(item);s.lod=level}
  focusNear=rows[0].some(x=>x.s.id===focusId);lodCounts=rows.map(r=>r.length);let count=0;
  for(let level=0;level<3;level++){const list=rows[level],transforms=[];for(const {s,y} of list){p.set(s.renderX,y,s.renderZ);q.setFromAxisAngle(axis,s.renderYaw);matrix.compose(p,q,scale);const cur=bracket(level===2?crowd.farFrames:crowd.frames,s.action,phaseFor(s));if(s.visualAction!==s.action||s.visualLOD!==level){s.prevPose=s.visualLOD===level?(s.lastPose||cur):cur;s.visualAction=s.action;s.visualLOD=level;s.blendAge=0}s.blendAge=(s.blendAge||0)+dt;const b=!force&&s.blendAge<.075&&s.prevPose?[s.prevPose[1],cur[1],clamp(s.blendAge/.075,0,1)]:cur;s.lastPose=cur;transforms.push({m:matrix.clone(),pose:b,team:s.team});if(s.hp>0){matrix.makeTranslation(s.renderX,y+.025,s.renderZ);rings.setMatrixAt(count,matrix);rings.setColorAt(count,marker[s.team]);count++}}
   for(const {mesh,pose,team} of crowd.meshTiers[level]){mesh.count=list.length;mesh.visible=list.length>0;if(!list.length)continue;for(let i=0;i<transforms.length;i++){const f=transforms[i];mesh.setMatrixAt(i,f.m);pose.setXYZ(i,...f.pose);team.setX(i,f.team)}mesh.instanceMatrix.needsUpdate=true;pose.needsUpdate=true;team.needsUpdate=true}
  }
  rings.count=count;rings.instanceMatrix.needsUpdate=true;if(rings.instanceColor)rings.instanceColor.needsUpdate=true;
  frameMs=frameMs*.85+(performance.now()-started)*.15;if(force||visualTime-lastUI>.2){lastUI=visualTime;const a=model.audit();ui.blue.textContent=a.alive[0]+'/50';ui.red.textContent=a.alive[1]+'/50';ui.status.textContent=a.winner!==null?(a.winner===2?'引き分け':a.winner===0?'青軍 勝利':'赤軍 勝利'):Math.floor(a.elapsed)+'秒 ｜ '+a.damageEvents+' 命中 ｜ LOD '+lodCounts.join('/');ui.pause.textContent=paused?'再開':'一時停止';if(ui.selected){const s=model.soldiers[model.controlled];ui.selected.textContent=s?(s.team?'赤軍':'青軍')+' '+(s.id%50+1)+'番 HP '+s.hp+(s.hp<=0?'（戦闘不能）':''):'自動観戦';ui.manual.hidden=!s}}
 }
 function tick(dt){visualTime+=dt;if(intro){if(!introReady&&introRenderedAt>0&&api.gpuComplete()&&performance.now()-introRenderedAt>=200){introReady=true;ui.start.disabled=false;ui.start.textContent='戦闘開始';audio?.begin(stage);ui.status.textContent='開戦準備完了'}return}if(paused){api.controls.update();api.camera.updateMatrixWorld(true);if(lastCamera.elements.some((v,i)=>Math.abs(v-api.camera.matrixWorld.elements[i])>1e-5)||lastProjection.elements.some((v,i)=>Math.abs(v-api.camera.projectionMatrix.elements[i])>1e-6)||lastAspect!==api.camera.aspect){draw(0,true)}return}if(!paused){acc=Math.min(.8,acc+dt*speed);let n=0;while(acc>=.05&&n++<16){model.step(.05);acc-=.05}stage.world?.update(dt);const a=model.soundState();audio?.update(model.drainSound(),api.camera.position,a.winner,a.elapsed,a.alive)}if(view==='near'&&focusId>=0){const s=model.soldiers[focusId];if(s){const target=V(s.x,stage.ground(s.x,s.z)+1,s.z),delta=target.sub(api.controls.target).multiplyScalar(Math.min(1,dt*2));api.controls.target.add(delta);api.camera.position.add(delta)}}api.controls.update();stage.stream(view==='near'?api.controls.target:model.center,visualTime);draw(dt)}
 function select(id){if(!model.select(id))return false;ui.choice.value=String(id);ui.manual.hidden=id<0;camera(id<0?'wide':'near');return true}function input(cmd){if(intro||paused||model.controlled<0)return;const p={...cmd};if('x'in p&&'z'in p){const d=V();api.camera.getWorldDirection(d);d.y=0;d.normalize();const r=V(-d.z,0,d.x),v=r.multiplyScalar(p.x).addScaledVector(d,-p.z);p.x=v.x;p.z=v.z}model.input(p)}function opening(){intro=true;introReady=false;introRenderedAt=0;paused=false;ui.start.hidden=false;ui.start.disabled=true;ui.start.textContent='背景描画中…';ui.pause.disabled=true;ui.choice.disabled=true;ui.status.textContent='背景描画中…';audio?.setPause(true);stage.stream(model.center,visualTime);camera('wide')}function begin(){if(!introReady||!intro)return;intro=false;ui.start.hidden=true;ui.pause.disabled=false;ui.choice.disabled=false;audio?.launch();dirty=true}function reset(){model=makeSimulation(stage);acc=0;ui.choice.value='-1';ui.manual.hidden=true;ui.selected.textContent='自動観戦';opening()}
 function dispose(){if(disposed)return;disposed=true;audio?.dispose();api.actor.visible=true;crowd.dispose();rings.dispose();ringGeometry.dispose();ringMaterial.dispose()}
 function needsRender(){return intro?dirty:!paused||dirty}function didRender(){dirty=false;renderCount++;if(intro&&!introRenderedAt)introRenderedAt=performance.now();lastCamera.copy(api.camera.matrixWorld);lastProjection.copy(api.camera.projectionMatrix);lastAspect=api.camera.aspect}
 ui.choice.value='-1';ui.manual.hidden=true;opening();
 return {tick,reset,dispose,camera,select,input,begin,needsRender,didRender,toggleAudio:()=>audio?.toggle(),audit:()=>({...model.audit(),bakedPoses:crowd.total,farBakedPoses:crowd.farTotal,nearTriangles:crowd.triangles[0],midTriangles:crowd.triangles[1],farTriangles:crowd.triangles[2],lodVertices:crowd.vertices,lodCounts,materialCount:crowd.materialCount,vatBytes:crowd.bytes,frameMs,motionTypes:Object.keys(crowd.frames),focusNear,focusId,view,paused,speed,prepared:true,gpuPrepared:true,intro,introReady,expressionAudit:crowd.expressionAudit,renderCount,drawCount,dirty,audio:audio?.audit()}),pause(){if(intro)return;paused=!paused;if(paused)model.input({x:0,z:0,guard:false,attack:-1});audio?.setPause(paused);ui.pause.textContent=paused?'再開':'一時停止';if(!paused)dirty=true},speed(n){speed=n},testAdvance(seconds){for(let i=0;i<seconds*10;i++)model.step(.1);model.drainSound();draw(0,true);return model.audit()}};
}
