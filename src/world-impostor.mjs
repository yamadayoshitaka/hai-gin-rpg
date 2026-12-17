// Shared visual-only impostor helpers; callers retain gameplay geometry.
export async function loadImpostor(T,url,fetcher=fetch){
 const r=await fetcher(url);if(!r.ok)throw Error('impostor manifest '+r.status);
 const meta=await r.json();
 if(!Number.isFinite(meta.ortho_size)||meta.ortho_size<=0||meta.frames?.length!==8||!meta.bounds?.min||!meta.bounds?.max)throw Error('invalid impostor metadata');
 const textures=[],loader=new T.TextureLoader();
 try{for(const f of meta.frames){const t=await loader.loadAsync(new URL(f.file,url).href);t.colorSpace=T.SRGBColorSpace;textures.push(t)}}catch(e){textures.forEach(t=>t.dispose());throw e}
 return {meta,textures};
}
export function makeImpostor(T,src,p){
 const s=new T.Sprite(new T.SpriteMaterial({map:src.textures[0],transparent:true,alphaTest:.12,depthWrite:true}));
 s.scale.set(src.meta.ortho_size,src.meta.ortho_size,1);
 s.position.set(p.x,p.y+(src.meta.bounds.max[2]-src.meta.bounds.min[2])/2,p.z);
 s.userData.views=src.textures;s.userData.yaw=p.rotation||0;s.raycast=()=>{};return s;
}
export function updateImpostor(s,camera){
 const a=Math.atan2(-(camera.position.z-s.position.z),camera.position.x-s.position.x)+s.userData.yaw;
 const i=((Math.round(a*4/Math.PI)%8)+8)%8;s.material.map=s.userData.views[i];
}
export function disposeImpostor(src){src.textures.forEach(t=>t.dispose())}
