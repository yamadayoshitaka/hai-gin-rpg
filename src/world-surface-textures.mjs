import * as T from 'three';
// Repeatable procedural detail maps, shared across all terrain chunks.
export function createGroundTextures(size=512){
 const color=new Uint8Array(size*size*4),normal=new Uint8Array(size*size*4),rough=new Uint8Array(size*size*4),height=new Float32Array(size*size);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){const u=x/size,v=y/size;let h=0;for(const [a,b,k] of [[7,11,.23],[19,5,.18],[43,31,.12],[97,61,.07],[151,103,.035]])h+=Math.sin(2*Math.PI*(a*u+b*v)+Math.cos(2*Math.PI*(b*u-a*v))*.8)*k;height[y*size+x]=h;}
 const byte=v=>Math.round(Math.min(1,Math.max(0,v))*255);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){const i=y*size+x,k=i*4,h=height[i],dx=(height[y*size+(x+1)%size]-height[y*size+(x+size-1)%size])*.9,dy=(height[((y+1)%size)*size+x]-height[((y+size-1)%size)*size+x])*.9,n=Math.hypot(dx,dy,1);color.set([byte(.82+h*.26),byte(.84+h*.25),byte(.79+h*.22),255],k);normal.set([byte(.5-dx/n*.5),byte(.5-dy/n*.5),byte(.5+.5/n),255],k);const r=byte(.8+h*.25);rough.set([r,r,r,255],k);}
 function tex(data,srgb=false){const t=new T.DataTexture(data,size,size,T.RGBAFormat);t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;if(srgb)t.colorSpace=T.SRGBColorSpace;t.needsUpdate=true;return t;}
 return {map:tex(color,true),normalMap:tex(normal),roughnessMap:tex(rough)};
}

 // Tileable deterministic PBR fallback. Only used where registered assets have no map.
 export function masonrySample(u,v){
  u=((u%1)+1)%1;v=((v%1)+1)%1;
  const row=Math.floor(v*8),x=u*4+(row%2)*.5,col=Math.floor(x);
  const fx=x-col,fy=v*8-row;
  const noise=(a,b)=>.5+.5*Math.sin((a*127.1+b*311.7)*.071);
  const edge=Math.min(fx,1-fx,fy,1-fy),mortar=1-Math.min(1,edge/.065);
  const variation=noise(((col%4)+4)%4,row),grain=.5+.5*Math.sin(2*Math.PI*(u*83+v*61))*Math.cos(2*Math.PI*(u*47-v*71));
  const h=(1-mortar)*(.68+.15*variation+.045*grain);
  const c=(.48+.17*variation+.045*grain)*(1-mortar)+.28*mortar;
  return {h,c,rough:.83+.12*mortar};
 }
 export function createMasonryTextures(size=512){
  const maps=[new Uint8Array(size*size*4),new Uint8Array(size*size*4),new Uint8Array(size*size*4)];
  const byte=x=>Math.round(Math.max(0,Math.min(1,x))*255);
  for(let y=0;y<size;y++)for(let x=0;x<size;x++){
   const u=x/size,v=y/size,k=(y*size+x)*4,a=masonrySample(u,v);
   const dx=(masonrySample(u+1/size,v).h-masonrySample(u-1/size,v).h)*2,dy=(masonrySample(u,v+1/size).h-masonrySample(u,v-1/size).h)*2,n=Math.hypot(dx,dy,1);
   maps[0].set([byte(a.c*1.04),byte(a.c),byte(a.c*.93),255],k);
   maps[1].set([byte(.5-dx/n*.5),byte(.5-dy/n*.5),byte(.5+.5/n),255],k);
   maps[2].set([byte(a.rough),byte(a.rough),byte(a.rough),255],k);
  }
  return Object.fromEntries(['map','normalMap','roughnessMap'].map((key,i)=>{const t=new T.DataTexture(maps[i],size,size,T.RGBAFormat);t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;t.anisotropy=4;if(i===0)t.colorSpace=T.SRGBColorSpace;t.needsUpdate=true;return [key,t];}));
 }
 export function improveUntexturedMasonry(root){
  let fallback=null;const materials=new Map();let meshes=0;
  root.traverse(o=>{if(!o.isMesh||!o.geometry?.attributes.uv||Array.isArray(o.material)||!o.material?.isMeshStandardMaterial||o.material.map||o.material.transparent||!/(?:stone_(?:outer_wall|wall|tower|gate|buttress)|castle_wall|stone_(?:pillar|column|arch|stair|floor)|masonry_(?:base|capital|arch))/i.test(o.name))return;
   if(!materials.has(o.material)){fallback??=createMasonryTextures();const m=o.material.clone();Object.assign(m,fallback);m.color.setHex(0xffffff);m.roughness=.96;m.normalScale.set(.65,.65);materials.set(o.material,m);}
   o.material=materials.get(o.material);meshes++;
  });return {meshes,materials:materials.size,textureSize:fallback?512:0};
 }

 // Shared fallback maps for architecture with missing authored material channels.
 // The coordinates are periodic and stay continuous across all tile edges.
 export function architecturalSample(kind,u,v){
  u=((u%1)+1)%1;v=((v%1)+1)%1;
  const tau=2*Math.PI,grain=.5+.5*Math.sin(tau*(67*u+31*v))*Math.cos(tau*(23*u-83*v));
  if(kind==="wood"){
   const x=u*6,edge=Math.min(x%1,1-x%1),seam=Math.min(1,edge/.045);
   const fiber=.5+.5*Math.sin(tau*(47*u+Math.sin(tau*v*3)*.15+Math.sin(tau*v)*.2));
   const plank=Math.sin(13*Math.floor(x)),ring=Math.sin(tau*(9*u+.12*Math.sin(tau*v)+.06*grain));
   const h=seam*(.58+.10*fiber+.025*grain+.018*ring);
   return {h,c:.26+.18*seam+.04*fiber+.025*grain+.029*plank+.018*ring,rough:.9-.10*fiber+.024*plank};
  }
  const row=Math.floor(v*12),fx=(u*8+(row%2)*.5)%1,fy=v*12-row;
  const seam=Math.min(1,Math.min(fx,1-fx,fy,1-fy)/.065);
  return {h:seam*(.42+.18*fy+.035*grain),c:.32+.17*seam+.035*grain,rough:.86+.10*(1-seam)};
 }
 export function createArchitectureTextures(kind,size=512){
  const maps=[new Uint8Array(size*size*4),new Uint8Array(size*size*4),new Uint8Array(size*size*4)];
  const height=new Float32Array(size*size),byte=x=>Math.round(Math.max(0,Math.min(1,x))*255);
  const rgb=kind==="wood"?[1.22,.96,.68]:[1.07,.98,.89];
  for(let y=0;y<size;y++)for(let x=0;x<size;x++){
   const i=y*size+x,k=i*4,a=architecturalSample(kind,x/size,y/size);height[i]=a.h;
   maps[0].set([...rgb.map(q=>byte(a.c*q)),255],k);
   const r=byte(a.rough);maps[2].set([r,r,r,255],k);
  }
  for(let y=0;y<size;y++)for(let x=0;x<size;x++){
   const dx=(height[y*size+(x+1)%size]-height[y*size+(x+size-1)%size])*2,dy=(height[((y+1)%size)*size+x]-height[((y+size-1)%size)*size+x])*2,n=Math.hypot(dx,dy,1);
   maps[1].set([byte(.5-dx/n*.5),byte(.5-dy/n*.5),byte(.5+.5/n),255],(y*size+x)*4);
  }
  return Object.fromEntries(['map','normalMap','roughnessMap'].map((key,i)=>{const t=new T.DataTexture(maps[i],size,size,T.RGBAFormat);t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;t.anisotropy=4;if(i===0)t.colorSpace=T.SRGBColorSpace;t.needsUpdate=true;return [key,t];}));
 }
 export function improveArchitectureMaterials(root,maxAnisotropy=4){
  const shared=new Map(),clones=new Map(),seenTextures=new Set(),audit={wood:0,roof:0,materials:0,sampledTextures:0};
  root.traverse(o=>{
   if(!o.isMesh||!o.geometry?.attributes.uv||Array.isArray(o.material)||!o.material?.isMeshStandardMaterial||o.material.transparent)return;
   const source=o.material;
   // Retain existing authored map/UV/roughness and normal channels unchanged.
   for(const key of ['map','normalMap','roughnessMap','aoMap','metalnessMap']){
    const t=source[key];if(!t||seenTextures.has(t)||t.isCompressedTexture||t.isVideoTexture)continue;
    seenTextures.add(t);
    if(t.magFilter===T.NearestFilter||t.minFilter===T.NearestFilter||t.minFilter===T.NearestMipmapNearestFilter||t.minFilter===T.NearestMipmapLinearFilter)continue;
    if(t.generateMipmaps&&t.minFilter===T.LinearMipmapLinearFilter){const a=Math.max(1,Math.min(4,maxAnisotropy));if(t.anisotropy<a){t.anisotropy=a;t.needsUpdate=true;audit.sampledTextures++;}}
   }
   if(source.map||source.metalness>.35||/metal|hinge|glass|brass|handle|iron|cloth/i.test(o.name))return;
   const name=o.name,kind=/^(?:roof_(?:gabled|tile|ridge|slate)|town_tower_roof)/i.test(name)?"roof":/^wood_(?:entry|door|wall|floor|beam|window|roof|plank|fence|town_gate)|(?:^|[_. -])(?:table|chair|bookcase|barrel|bench|crate|wardrobe|cabinet|bookshelf|timber|stool|desk|chest|shelf|counter|cart|drawer)(?:[_. -]|$)/i.test(name)?"wood":null;
   if(!kind)return;
   let perKind=clones.get(source);if(!perKind){perKind=new Map();clones.set(source,perKind);}
   if(!perKind.has(kind)){
    if(!shared.has(kind))shared.set(kind,createArchitectureTextures(kind));
    const m=source.clone(),maps=shared.get(kind);
    m.map=maps.map;if(!m.normalMap){m.normalMap=maps.normalMap;m.normalScale.set(.65,.65);}if(!m.roughnessMap)m.roughnessMap=maps.roughnessMap;
    m.color.lerp(new T.Color(0xffffff),.55);m.needsUpdate=true;
    perKind.set(kind,m);audit.materials++;
   }
   o.material=perKind.get(kind);audit[kind]++;
  });
  return audit;
 }
