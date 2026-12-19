// World-only derivative: one indexed mesh per actor, baked from registered GLB poses.
export const ACTOR_BUDGET={player:24000,enemy:3500};
const pause=()=>new Promise(r=>setTimeout(r,0));
export function clusterActor(parts,cell){
 const lookup=new Map(),refs=[],colors=[],indices=[],seen=new Set();
 for(const part of parts){const {positions,indices:source,color,mesh}=part,ids=new Int32Array(positions.length/3);ids.fill(-1);
  function vertex(i){if(ids[i]>=0)return ids[i];const k=i*3,c=part.colors?Array.from(part.colors.subarray(k,k+3)):color;
   const key=[Math.round(positions[k]/cell),Math.round(positions[k+1]/cell),Math.round(positions[k+2]/cell),...c.map(x=>Math.round(x*12))].join(',');
   let id=lookup.get(key);if(id===undefined){id=refs.length;lookup.set(key,id);refs.push([mesh,i]);colors.push(...c)}return ids[i]=id;}
  for(let k=0;k+2<source.length;k+=3){const a=vertex(source[k]),b=vertex(source[k+1]),c=vertex(source[k+2]);if(a===b||a===c||b===c)continue;const key=[a,b,c].sort((a,b)=>a-b).join(',');if(seen.has(key))continue;seen.add(key);indices.push(a,b,c);}
 }
 const remap=new Map(),compact=[],rgb=[];for(let i=0;i<indices.length;i++){const id=indices[i];if(!remap.has(id)){remap.set(id,compact.length);compact.push(refs[id]);rgb.push(...colors.slice(id*3,id*3+3));}indices[i]=remap.get(id);}
 return {refs:compact,colors:new Float32Array(rgb),index:new Uint32Array(indices)};
}
function readTexture(m,cache){const t=m?.map;if(!t?.image)return null;if(cache.has(t))return cache.get(t);let result=null;try{const c=document.createElement('canvas');c.width=c.height=64;const ctx=c.getContext('2d',{willReadFrequently:true});ctx.drawImage(t.image,0,0,64,64);result=ctx.getImageData(0,0,64,64).data;}catch{}cache.set(t,result);return result;}
export async function bakeMobileActor(T,root,clips,progress=()=>{}){
 const mixer=new T.AnimationMixer(root),v=new T.Vector3(),uv=new T.Vector2(),sample=new T.Color(),textures=new Map(),parts=[],meshes=[];
 const idle=clips.find(c=>c.name==='idle');if(!idle)throw Error('idle clip required');
 const pose=(clip,t)=>{mixer.stopAllAction();mixer.clipAction(clip).reset().play();mixer.setTime(t);root.updateMatrixWorld(true);root.traverse(n=>{if(n.isSkinnedMesh)n.skeleton.update()});};
 pose(idle,0);root.traverseVisible(o=>{if(o.isMesh&&o.geometry?.attributes.position)meshes.push(o)});
 let total=0;
 for(const mesh of meshes){const g=mesh.geometry,n=g.attributes.position.count,positions=new Float32Array(n*3),colors=new Float32Array(n*3),mat=Array.isArray(mesh.material)?mesh.material[0]:mesh.material,c=mat?.color||new T.Color(0xffffff),tex=readTexture(mat,textures),uvs=g.attributes.uv,vertexColor=g.attributes.color;
  for(let i=0;i<n;i++){mesh.getVertexPosition(i,v);v.applyMatrix4(mesh.matrixWorld);positions.set([v.x,v.y,v.z],i*3);
   sample.copy(c);if(tex&&uvs){uv.fromBufferAttribute(uvs,i);mat.map.transformUv(uv);const j=(Math.min(63,Math.max(0,Math.floor(uv.y*64)))*64+Math.min(63,Math.max(0,Math.floor(uv.x*64))))*4;sample.r*=Math.pow(tex[j]/255,2.2);sample.g*=Math.pow(tex[j+1]/255,2.2);sample.b*=Math.pow(tex[j+2]/255,2.2);}
   if(vertexColor){sample.r*=vertexColor.getX(i);sample.g*=vertexColor.getY(i);sample.b*=vertexColor.getZ(i);}colors.set([sample.r,sample.g,sample.b],3*i);}
  const indices=g.index?g.index.array:Uint32Array.from({length:n},(_,i)=>i);parts.push({mesh,positions,colors,color:[c.r,c.g,c.b],indices});total+=indices.length/3;
  if(parts.length%12===0){progress('人物軽量化：原型 '+parts.length+'/'+meshes.length);await pause();}
 }
 async function tier(budget,start,allowed){let cell=start,out;for(let attempt=0;attempt<12;attempt++){out=clusterActor(parts,cell);if(out.index.length/3<=budget&&out.index.length)break;cell*=1.4;await pause();}
  if(!out.index.length||out.index.length/3>budget)throw Error('人物軽量化の上限を満たせません');
  const geometry=new T.BufferGeometry();geometry.setIndex(new T.BufferAttribute(out.index,1));const animations={};
  for(const clip of clips.filter(c=>allowed.includes(c.name))){const frames=[],count=clip.name.includes('idle')?3:6;for(let j=0;j<count;j++){pose(clip,clip.duration*j/count);const pos=new Float32Array(out.refs.length*3);for(let i=0;i<out.refs.length;i++){const [mesh,k]=out.refs[i];mesh.getVertexPosition(k,v);v.applyMatrix4(mesh.matrixWorld);pos.set([v.x,v.y,v.z],i*3);}geometry.setAttribute('position',new T.BufferAttribute(pos,3));geometry.computeVertexNormals();frames.push({pos,normal:geometry.attributes.normal.array.slice()});await pause();}
   animations[clip.name]={duration:clip.duration,frames};progress('人物軽量化：'+clip.name+' / '+out.index.length/3+' Tri');}
  geometry.dispose();return {index:out.index,colors:out.colors,animations,triangles:out.index.length/3};
 }
 const player=await tier(ACTOR_BUDGET.player,.025,['idle','walk','run','crouch_idle','crouch_walk']),enemy=await tier(ACTOR_BUDGET.enemy,.07,['idle','walk']);
 mixer.stopAllAction();return {version:1,sourceTriangles:total,player,enemy};
}
export function mobileActorGeometry(T,tier){const f=tier.animations.idle.frames[0],g=new T.BufferGeometry();g.setIndex(new T.BufferAttribute(tier.index,1));g.setAttribute('position',new T.BufferAttribute(f.pos.slice(),3).setUsage(T.DynamicDrawUsage));g.setAttribute('normal',new T.BufferAttribute(f.normal.slice(),3).setUsage(T.DynamicDrawUsage));g.setAttribute('color',new T.BufferAttribute(tier.colors,3));g.computeBoundingSphere();return g;}
export function animateMobileGeometry(g,tier,name,time){const a=tier.animations[name]||tier.animations.idle,t=((time%a.duration+a.duration)%a.duration)/Math.max(.001,a.duration)*a.frames.length,i=Math.floor(t)%a.frames.length,j=(i+1)%a.frames.length,w=t-Math.floor(t);for(const [attr,key] of [['position','pos'],['normal','normal']]){const b=g.attributes[attr],arr=b.array,f=a.frames[i][key],n=a.frames[j][key];for(let k=0;k<arr.length;k++)arr[k]=f[k]+(n[k]-f[k])*w;b.needsUpdate=true;}}
export function mobileActorMaterial(T,color=0xffffff){return new T.MeshStandardMaterial({vertexColors:true,color,roughness:.9,side:T.DoubleSide});}
async function cacheDB(){return new Promise((resolve,reject)=>{const r=indexedDB.open('sr-mobile-actor-v1',1);r.onupgradeneeded=()=>r.result.createObjectStore('actor');r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});}
export async function readMobileActor(key){if(!key)return null;try{const db=await cacheDB();return await new Promise((resolve,reject)=>{const tx=db.transaction('actor'),r=tx.objectStore('actor').get(key);r.onsuccess=()=>{db.close();resolve(r.result||null)};r.onerror=()=>{db.close();reject(r.error)}});}catch{return null;}}
export async function writeMobileActor(key,value){if(!key)return;try{const db=await cacheDB();await new Promise((resolve,reject)=>{const tx=db.transaction('actor','readwrite'),store=tx.objectStore('actor');store.clear();store.put(value,key);tx.oncomplete=()=>{db.close();resolve()};tx.onerror=()=>{db.close();reject(tx.error)}});}catch(e){console.warn('mobile actor cache',e);}}
