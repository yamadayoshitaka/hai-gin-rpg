import * as T from 'three';
// Small repeatable neutral maps modulate the original material tint.
function texture(data,w,h){
 const t=new T.DataTexture(data,w,h,T.RGBAFormat);
 t.wrapS=t.wrapT=T.RepeatWrapping;t.generateMipmaps=true;
 t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.needsUpdate=true;
 return t;
}
const patterns=new Map(),variants=new WeakMap();
function weave(kind){
 if(patterns.has(kind))return patterns.get(kind);
 const size=128,data=new Uint8Array(size*size*4),surface=new Uint8Array(data.length);
 let seed=1897;
 for(let j=0;j<size;j++)for(let i=0;i<size;i++){
  seed=(Math.imul(1664525,seed)+1013904223)>>>0;
  const u=i*Math.PI/64,v=j*Math.PI/64,r=seed/4294967296;
  const grain=kind==='steel'?237+9*Math.sin(39*v+Math.sin(u))+8*r:
   kind==='leather'?209+28*r+9*Math.cos(16*u+Math.sin(13*v)):
   223+13*Math.sin(32*u)*Math.cos(32*v)+12*r;
  const c=Math.round(grain);
  const rough=kind==='steel'?185+38*r+16*Math.sin(41*v):kind==='leather'?221+18*r+12*Math.cos(8*u+Math.sin(5*v)):239+13*Math.cos(32*v)*Math.sin(32*u);
  data.set([c,c,c,255],4*(i+j*size));surface.set([255,Math.round(rough),255,255],4*(i+j*size));
 }
 const t={color:texture(data,size,size),roughness:texture(surface,size,size)};patterns.set(kind,t);return t;
}
export function finishGear(actor){
 actor.traverse(o=>{
  const src=o.material;if(!o.isMesh||!o.geometry?.attributes.uv||!src?.isMeshStandardMaterial||src.transparent||src.alphaTest>0)return;
  const label=o.name+' '+src.name;
  if(/face|skin|brow|hair|eye|body|mouth|teeth/i.test(label))return;
  const kind=/leather|strap|boot|belt|scabbard|glove|bracer|pouch|satchel/i.test(label)?'leather':
   /steel|helmet|armor|armour|shield|blade|sword|mail|gauntlet|plate|buckle|greave|pauldron|cuirass/i.test(label)?'steel':
   /cloak|cloth|cape|tunic|sash|robe|scarf|mantle|tabard/i.test(label)?'fabric':null;
  if(!kind||src.map&&src.roughnessMap)return;
  let cache=variants.get(src);if(!cache)variants.set(src,cache=new Map());
  if(!cache.has(kind)){
   const m=src.clone();
   if(!m.map)m.map=weave(kind).color;
   if(!m.roughnessMap)m.roughnessMap=weave(kind).roughness;
   if(kind==='steel'&&!src.metalnessMap){m.metalness=Math.max(.38,m.metalness);if(!src.roughnessMap)m.roughness=Math.min(.48,m.roughness);}
   cache.set(kind,m);
  }
  o.material=cache.get(kind);
 });
}
let flare,arc;
export function strikeMap(hit){
 if(hit&&flare)return flare;if(!hit&&arc)return arc;
 const w=128,h=32,bytes=new Uint8Array(w*h*4);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  const u=x/(w-1),v=y/(h-1),r=Math.hypot(u-.5,v-.5);
  const a=hit?Math.exp(-260*(r-.39)**2):Math.sin(Math.PI*u)**.55*Math.exp(-13*(v-.56)**2);
  bytes.set([255,255,255,Math.round(a*255)],4*(y*w+x));
 }
 const t=texture(bytes,w,h);
 if(hit)flare=t;else arc=t;
 return t;
}
export function taperArc(g){
 const pos=g.attributes.position,uv=g.attributes.uv;
 for(let i=0;i<pos.count;i++){
  const x=pos.getX(i),y=pos.getY(i),u=(i%25)/24,v=i<25?0:1;
  const scale=v?1:1+(1/0.72-1)*.69*(1-Math.sin(Math.PI*u));
  pos.setXY(i,x*scale,y*scale);uv.setXY(i,u,v);
 }
 return g;
}

// Only reduce decoded images for visual LODs. Keep near assets and source files intact.
export async function limitPreviewTextures(node,limit){
 if(typeof createImageBitmap!=='function')return;
 const sources=new Map();
 node.traverse(o=>{
  for(const m of [].concat(o.material||[]))for(const t of Object.values(m)){
   if(!t?.isTexture||t.isCompressedTexture||t.isDataTexture||t.flipY||!t.source)continue;
   const img=t.image;
   if(!img||Math.max(img.width,img.height)<=limit)continue;
   if(!sources.has(t.source))sources.set(t.source,new Set());
   sources.get(t.source).add(t);
  }
 });
 for(const [source,textures] of sources){
  const img=source.data,scale=limit/Math.max(img.width,img.height);
  try{
   const small=await createImageBitmap(img,{resizeWidth:Math.max(1,Math.round(img.width*scale)),resizeHeight:Math.max(1,Math.round(img.height*scale)),resizeQuality:'high',colorSpaceConversion:'none',premultiplyAlpha:'none'});
   source.data=small;
   for(const t of textures)t.needsUpdate=true;
  }catch{/* Preserve the original sampler on older devices. */}
 }
}
