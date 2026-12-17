import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';

// Deterministic seamless material maps, generated once and shared by all tile instances.
function surface(id){
const N=512, color=new Uint8Array(N*N*4), normal=new Uint8Array(N*N*4), heights=new Float32Array(N*N);
function hash(x,y){let n=Math.imul(x,374761393)+Math.imul(y,668265263);n=Math.imul(n^(n>>>13),1274126177);return ((n^(n>>>16))>>>0)/4294967295}
function noise(x,y,f){let a=x/N*f,b=y/N*f,i=Math.floor(a),j=Math.floor(b),u=a-i,v=b-j;u=u*u*(3-2*u);v=v*v*(3-2*v);const h=(a,b)=>hash((a+f)%f,(b+f)%f);return (h(i,j)*(1-u)+h(i+1,j)*u)*(1-v)+(h(i,j+1)*(1-u)+h(i+1,j+1)*u)*v}
for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=y*N+x,k=i*4,n=noise(x,y,8),m=noise(x,y,32),grain=hash(x,y),fine=noise(x,y,128);let rgb,h;
if(id==='road'){const row=Math.floor(y/32),xx=(x+(row%2)*32)%64,yy=y%32;const edge=Math.min(xx,64-xx,yy,32-yy),stone=hash(Math.floor((x+(row%2)*32)/64)%8,row);const bevel=Math.min(1,edge/4);h=bevel*.65+fine*.10;const t=65+bevel*(55+stone*45)+m*14+grain*10;rgb=[t*1.04,t,t*.91]}
else if(id==='grass'){const blade=Math.pow(grain,5),patch=n*.55+m*.45;h=patch*.25+blade*.4+fine*.1;rgb=[43+patch*48+blade*24,65+patch*65+blade*42,27+patch*27+blade*13]}
else{const pebble=Math.max(0,(fine-.67)*3);h=n*.18+m*.25+pebble*.4+grain*.06;const t=76+n*35+m*23+grain*15+pebble*30;rgb=[t*1.17,t*.94,t*.72]}
heights[i]=h;color.set([...rgb.map(v=>Math.min(255,v)),255],k)}
for(let y=0;y<N;y++)for(let x=0;x<N;x++){const at=(a,b)=>heights[((b+N)%N)*N+(a+N)%N],dx=(at(x-1,y)-at(x+1,y))*1.6,dy=(at(x,y-1)-at(x,y+1))*1.6,l=Math.hypot(dx,dy,1);normal.set([128+127*dx/l,128+127*dy/l,128+127/l,255],(y*N+x)*4)}
function tex(data,srgb){const t=new THREE.DataTexture(data,N,N);t.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.magFilter=THREE.LinearFilter;t.minFilter=THREE.LinearMipmapLinearFilter;t.generateMipmaps=true;t.anisotropy=4;t.needsUpdate=true;return t}
return {map:tex(color,true),normalMap:tex(normal,false)};
}

const CHUNK=8, PIXELS=128;
export function heightAt(map,x,z){const h=map.heights;if(!h)return 0;const i=Math.max(0,Math.min(map.width-1,Math.floor(x))),j=Math.max(0,Math.min(map.height-1,Math.floor(z))),u=Math.max(0,Math.min(1,x-i)),v=Math.max(0,Math.min(1,z-j)),k=j*(map.width+1)+i,a=h[k],b=h[k+1],c=h[k+map.width+1],d=h[k+map.width+2];return u+v<=1?a+(b-a)*u+(c-a)*v:d+(c-d)*(1-u)+(b-d)*(1-v)}
const frameYield=()=>new Promise(r=>setTimeout(r,0));
function canvasOf(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c}
function toBlob(c,type,quality){return new Promise((resolve,reject)=>c.toBlob(b=>b?resolve(b):reject(Error('画像生成失敗')),type,quality))}
export async function compileMap(map,defs,person,tileSize,progress=()=>{}){
  if(map.tiles.length!==map.width*map.height||map.tiles.some(id=>!defs.has(id)))throw Error('マップデータが不正です');
  const start=performance.now(),sources=new Map(),chunks=[],collision=map.tiles.map(id=>defs.get(id).walkable?1:0);
  for(const id of new Set(map.tiles)){
    progress('素材画像を準備: '+id);await frameYield();
    const c=canvasOf(512,512),n=canvasOf(512,512),cg=c.getContext('2d'),ng=n.getContext('2d');
    if(['grass','dirt','road'].includes(id)){
      const t=surface(id);cg.putImageData(new ImageData(new Uint8ClampedArray(t.map.image.data),512,512),0,0);ng.putImageData(new ImageData(new Uint8ClampedArray(t.normalMap.image.data),512,512),0,0);t.map.dispose();t.normalMap.dispose();
    }else{cg.fillStyle=defs.get(id).color;cg.fillRect(0,0,512,512);ng.fillStyle='rgb(128,128,255)';ng.fillRect(0,0,512,512)}
    sources.set(id,{c,n});
  }
  const total=Math.ceil(map.width/CHUNK)*Math.ceil(map.height/CHUNK);
  for(let y=0;y<map.height;y+=CHUNK)for(let x=0;x<map.width;x+=CHUNK){
    progress('地面・道路を統合 '+(chunks.length+1)+' / '+total);await frameYield();
    const w=Math.min(CHUNK,map.width-x),h=Math.min(CHUNK,map.height-y),c=canvasOf(w*PIXELS,h*PIXELS),n=canvasOf(c.width,c.height),cg=c.getContext('2d'),ng=n.getContext('2d');
    for(let j=0;j<h;j++)for(let i=0;i<w;i++){const t=sources.get(map.tiles[(y+j)*map.width+x+i]);cg.drawImage(t.c,i*PIXELS,j*PIXELS,PIXELS,PIXELS);ng.drawImage(t.n,i*PIXELS,j*PIXELS,PIXELS,PIXELS)}
    const [color,normal]=await Promise.all([toBlob(c,'image/webp',.92),toBlob(n,'image/png')]);const heights=Array.from({length:(w+1)*(h+1)},(_,i)=>map.heights?.[(y+Math.floor(i/(w+1)))*(map.width+1)+x+i%(w+1)]??0);chunks.push({x,y,w,h,color,normal,heights});
  }
  return {format:'sr-map-baked-v1',width:map.width,height:map.height,tileSize,heights:map.heights,spawn:structuredClone(map.spawn),person:structuredClone(person),collision,chunks,sourceKey:JSON.stringify([map,person,tileSize,[...defs.values()]]),metrics:{beforeTriangles:map.tiles.length*2,afterTriangles:chunks.reduce((n,c)=>n+(c.heights.every(h=>h===c.heights[0])?2:c.w*c.h*2),0),imageBytes:chunks.reduce((n,c)=>n+c.color.size+c.normal.size,0),compileMs:performance.now()-start}};
}
function validatePackage(p){
  if(p?.format!=='sr-map-baked-v1'||!Number.isInteger(p.width)||!Number.isInteger(p.height)||p.width<1||p.height<1||!Number.isFinite(p.tileSize)||p.tileSize<=0||p.collision?.length!==p.width*p.height||!p.person||!p.spawn||!Array.isArray(p.chunks)||!p.chunks.length)throw Error('最適化済みマップが不正です');
  if(p.chunks.some(c=>!(c.color instanceof Blob)||!(c.normal instanceof Blob)||![c.x,c.y,c.w,c.h].every(Number.isInteger)||c.w<1||c.h<1||c.x<0||c.y<0||c.x+c.w>p.width||c.y+c.h>p.height))throw Error('チャンクデータが不正です');
}
function database(){return new Promise((res,rej)=>{const r=indexedDB.open('silver-reign-map-packages',1);r.onupgradeneeded=()=>r.result.createObjectStore('maps');r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)})}
export async function saveMapPackage(p){validatePackage(p);const db=await database();try{await new Promise((res,rej)=>{const t=db.transaction('maps','readwrite');t.objectStore('maps').put(p,'dev');t.oncomplete=res;t.onerror=()=>rej(t.error);t.onabort=()=>rej(t.error)})}finally{db.close()}}
export async function loadMapPackage(){const db=await database();try{return await new Promise((res,rej)=>{const r=db.transaction('maps').objectStore('maps').get('dev');r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)})}finally{db.close()}}
const dataURL=b=>new Promise((res,rej)=>{const r=new FileReader();r.onload=()=>res(r.result);r.onerror=()=>rej(r.error);r.readAsDataURL(b)});
export async function exportMapPackage(p){validatePackage(p);const chunks=await Promise.all(p.chunks.map(async c=>({...c,color:await dataURL(c.color),normal:await dataURL(c.normal)})));return new Blob([JSON.stringify({...p,chunks,sourceKey:undefined})],{type:'application/json'})}
export async function importMapPackage(raw){if(raw?.format!=='sr-map-baked-v1')throw Error('マップ形式が不正です');const decode=async url=>{if(typeof url!=='string'||!/^data:image\/(png|webp);base64,/.test(url))throw Error('画像形式が不正です');return (await fetch(url)).blob()};const p={...raw,chunks:await Promise.all(raw.chunks.map(async c=>({...c,color:await decode(c.color),normal:await decode(c.normal)})))};validatePackage(p);return p}

export function createMapRenderer(canvas){
const renderer=new THREE.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));const scene=new THREE.Scene();scene.background=new THREE.Color(0xa5c3d2);scene.fog=new THREE.Fog(0xa5c3d2,45,120);const camera=new THREE.PerspectiveCamera(65,1,.1,180);scene.add(new THREE.HemisphereLight(0xffffff,0x65704e,2));const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(20,35,15);scene.add(light);const terrain=new THREE.Group();scene.add(terrain);const actor=new THREE.Group();scene.add(actor);let baked=null,signature='',actorKey='',lastW=0,lastH=0;const matrix=new THREE.Matrix4();const surfaces=new Map();
function clear(group){for(const m of [...group.children]){group.remove(m);m.geometry?.dispose();m.material?.dispose()}}
function build(map,defs,size){if(baked){for(const m of terrain.children){m.material.map?.dispose();m.material.normalMap?.dispose()}baked=null}clear(terrain);const buckets=new Map();map.tiles.forEach((id,i)=>{if(!buckets.has(id))buckets.set(id,[]);buckets.get(id).push(i)});for(const [id,indices] of buckets){const geo=new THREE.PlaneGeometry(size,size);geo.rotateX(-Math.PI/2);const textured=['grass','dirt','road'].includes(id);if(textured&&!surfaces.has(id))surfaces.set(id,surface(id));const mat=new THREE.MeshStandardMaterial({color:textured?0xffffff:defs.get(id).color,roughness:1,...(surfaces.get(id)||{}),normalScale:new THREE.Vector2(.65,.65)});const mesh=new THREE.InstancedMesh(geo,mat,indices.length);indices.forEach((i,k)=>{matrix.makeTranslation((i%map.width+.5)*size,0,(Math.floor(i/map.width)+.5)*size);mesh.setMatrixAt(k,matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();terrain.add(mesh)}}
function buildActor(p){clear(actor);const h=p.height,r=p.radius;const body=new THREE.Mesh(new THREE.CapsuleGeometry(r*.65,h*.36,4,8),new THREE.MeshStandardMaterial({color:p.appearance.color}));body.position.y=h*.48;actor.add(body);const head=new THREE.Mesh(new THREE.SphereGeometry(h*.105,12,8),new THREE.MeshStandardMaterial({color:0xc7aa89}));head.position.y=h*.87;actor.add(head);for(const side of [-1,1]){const leg=new THREE.Mesh(new THREE.CapsuleGeometry(r*.24,h*.24,3,6),new THREE.MeshStandardMaterial({color:0x303c4b}));leg.position.set(side*r*.34,h*.19,0);actor.add(leg)}}
async function prepare(p,progress=()=>{}){
 validatePackage(p);if(baked===p)return;
 const next=[];const loader=new THREE.TextureLoader();
 async function texture(blob,color){const url=URL.createObjectURL(blob);try{const t=await loader.loadAsync(url);t.colorSpace=color?THREE.SRGBColorSpace:THREE.NoColorSpace;t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());return t}finally{URL.revokeObjectURL(url)}}
 try{for(const c of p.chunks){progress('統合済み画像を読み込み '+(next.length+1)+' / '+p.chunks.length);const albedo=await texture(c.color,true);let normal;try{normal=await texture(c.normal,false)}catch(e){albedo.dispose();throw e}const flat=!c.heights||c.heights.every(h=>h===c.heights[0]);const geo=new THREE.PlaneGeometry(c.w*p.tileSize,c.h*p.tileSize,flat?1:c.w,flat?1:c.h);geo.rotateX(-Math.PI/2);const pos=geo.attributes.position;for(let i=0;i<pos.count;i++)pos.setY(i,flat?(c.heights?.[0]??0):c.heights[i]);geo.computeVertexNormals();const mesh=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({map:albedo,normalMap:normal,normalScale:new THREE.Vector2(.65,.65),roughness:1}));mesh.position.set((c.x+c.w/2)*p.tileSize,0,(c.y+c.h/2)*p.tileSize);next.push(mesh)}}
 catch(e){for(const m of next){m.geometry.dispose();m.material.map.dispose();m.material.normalMap.dispose();m.material.dispose()}throw e}
 if(baked)for(const m of terrain.children){m.material.map?.dispose();m.material.normalMap?.dispose()}
 clear(terrain);for(const m of next)terrain.add(m);baked=p;signature='';
}
const weatherGeo=new THREE.BufferGeometry(),weatherPos=new Float32Array(450*3);for(let i=0;i<450;i++){weatherPos[i*3]=(Math.random()-.5)*24;weatherPos[i*3+1]=Math.random()*16;weatherPos[i*3+2]=(Math.random()-.5)*24}weatherGeo.setAttribute('position',new THREE.BufferAttribute(weatherPos,3));const weatherMat=new THREE.PointsMaterial({color:0xdce8ff,size:.055,transparent:true,opacity:.65,depthWrite:false});const precipitation=new THREE.Points(weatherGeo,weatherMat);precipitation.frustumCulled=false;precipitation.visible=false;scene.add(precipitation);let weatherType='clear',weatherLast=performance.now();
return {prepare,setEnvironment(e){weatherType=e.weather;precipitation.visible=['rain','snow','storm'].includes(weatherType);weatherMat.size=weatherType==='snow'?.13:.055;weatherGeo.setDrawRange(0,weatherType==='storm'?450:250);const night=e.hour<6||e.hour>=19;const colors={clear:0xa5c3d2,cloudy:0x909ba5,rain:0x647887,snow:0xc6d3df,fog:0xb4bec2,storm:0x414c60};const color=night?0x18243d:(colors[e.weather]??colors.clear);scene.background.set(color);scene.fog.color.set(color);scene.fog.near=e.weather==='fog'?8:45;scene.fog.far=e.weather==='fog'?35:e.weather==='storm'?65:120;light.intensity=night?.25:e.weather==='clear'?2:.7;for(const l of scene.children)if(l.isHemisphereLight)l.intensity=night?.55:1.6;},draw({w,h,map,defs,person,x,z,yaw,pitch=0,tileSize,actorY=null,packageData=null}){if(w<=0||h<=0)return;if(w!==lastW||h!==lastH){renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();lastW=w;lastH=h}if(packageData){if(baked!==packageData)throw Error('マップ未準備')}else{const sig=map.tiles.join(',')+':'+map.width+':'+tileSize;if(baked||sig!==signature){build(map,defs,tileSize);signature=sig}}if(actorKey!==person.id){buildActor(person);actorKey=person.id}actor.position.set(x*tileSize,actorY??heightAt(packageData||map,x,z),z*tileSize);actor.rotation.y=yaw;camera.position.set(actor.position.x+Math.sin(yaw)*5,actor.position.y+3.2,actor.position.z+Math.cos(yaw)*5);camera.lookAt(actor.position.x,actor.position.y+1.1+Math.tan(pitch)*5,actor.position.z);const now=performance.now(),dt=Math.min(.05,(now-weatherLast)/1000);weatherLast=now;if(precipitation.visible){precipitation.position.copy(actor.position);const speed=weatherType==='snow'?1.5:weatherType==='storm'?18:12;for(let i=0;i<450;i++){const k=i*3;weatherPos[k+1]-=speed*dt;if(weatherPos[k+1]<0)weatherPos[k+1]+=16;weatherPos[k]+=(weatherType==='storm'?5:.4)*dt;if(weatherPos[k]>12)weatherPos[k]-=24}weatherGeo.attributes.position.needsUpdate=true}const start=performance.now();renderer.render(scene,camera);return {renderMs:performance.now()-start,triangles:renderer.info.render.triangles,drawCalls:renderer.info.render.calls,textures:renderer.info.memory.textures,geometries:renderer.info.memory.geometries}}};
}
