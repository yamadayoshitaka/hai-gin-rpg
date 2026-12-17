// A visual-only, source-identity keyed LOD cache. Gameplay meshes are never swapped.
export function mergeRegisteredLods(rows,manifest,base){
 const byUrl=new Map();
 for(const a of Object.values(manifest?.assets??{})){
  const source=a.variants?.find(v=>v.level===0);if(!source||a.protected)continue;
  try{const key=new URL(source.url,base).href;const variants={};for(const v of a.variants)if((v.level===1||v.level===2)&&v.kind!=='impostor')variants['lod-'+v.level]=new URL(v.url,base).href;byUrl.set(key,variants)}catch{}
 }
 return rows.map(row=>{const extra=byUrl.get(row.url);return extra?{...row,lod_variants:{...extra,...row.lod_variants}}:row});
}
export async function readRegisteredLods(rows,root,fetcher=fetch){
 const url=new URL('./auto-optimized/manifest.json',root);
 try{const r=await fetcher(url,{cache:'no-cache'});return r.ok?mergeRegisteredLods(rows,await r.json(),url):rows}catch{return rows}
}
const fitCache=new WeakMap();
export function geometryFits(a,b){if(!a||!b)return false;let m=fitCache.get(a);if(!m){m=new WeakMap();fitCache.set(a,m)}if(m.has(b))return m.get(b);const ok=compareGeometry(a,b);m.set(b,ok);return ok}
function compareGeometry(a,b){
 if(!a?.attributes?.position||!b?.attributes?.position||!b.attributes.normal||!!a.attributes.uv!==!!b.attributes.uv||a.morphAttributes?.position?.length||b.morphAttributes?.position?.length)return false;
 const n=g=>(g.index?.count??g.attributes.position.count)/3;
 if(n(b)>=n(a)||n(b)<=0)return false;
 a.computeBoundingBox();b.computeBoundingBox();const x=a.boundingBox,y=b.boundingBox;
 const dx=x.max.x-x.min.x,dy=x.max.y-x.min.y,dz=x.max.z-x.min.z,limit=Math.max(.025,Math.hypot(dx,dy,dz)*.055);
 return Math.hypot(x.min.x-y.min.x,x.min.y-y.min.y,x.min.z-y.min.z)<=limit&&Math.hypot(x.max.x-y.max.x,x.max.y-y.max.y,x.max.z-y.max.z)<=limit;
}
export function createRegisteredLodPool({load,dispose,onReady=()=>{},maxConcurrent=2,maxBytes=24*1024*1024}){
 const entries=new Map();let pending=0,bytes=0,closed=false;
 const size=g=>Object.values(g.attributes).reduce((n,a)=>n+(a.array?.byteLength??0),g.index?.array?.byteLength??0);
 function request(url){
  if(closed||!url||entries.has(url)||pending>=maxConcurrent||bytes>=maxBytes)return;
  pending++;entries.set(url,null);
  Promise.resolve().then(()=>load(url)).then(node=>{
   try{if(closed)return;const names=new Map(),duplicates=new Set();node.traverse(o=>{if(!o.isMesh)return;if(names.has(o.name))duplicates.add(o.name);else names.set(o.name,o)});
    const result=new Map();for(const [name,o] of names){if(duplicates.has(name)||o.isSkinnedMesh||Array.isArray(o.material)||o.geometry?.morphAttributes?.position?.length)continue;const n=size(o.geometry);if(bytes+n>maxBytes)continue;const g=o.geometry.clone();bytes+=n;result.set(name,g)}
    entries.set(url,result);onReady();
   }finally{dispose(node)}
  }).catch(()=>{if(!closed)entries.set(url,new Map())}).finally(()=>pending--);
 }
 return {get(url,name,source){request(url);const g=entries.get(url)?.get(name);return g&&geometryFits(source,g)?g:null},stats:()=>({pending,bytes,loaded:entries.size}),close(){closed=true;for(const m of entries.values())if(m)for(const g of m.values())g.dispose();entries.clear();bytes=0}};
}
// Bounds-only conservative occlusion: a convex, verified solid box must block all
// eight corners. Unknown geometry or dynamic / transparent blockers stay visible.
export function fullyOccluded(view,target,blocker){
 const min=blocker.min,max=blocker.max;if(![view.x,view.y,view.z].every(Number.isFinite))return false;
 if(['x','y','z'].every(k=>view[k]>=min[k]&&view[k]<=max[k]))return false;
 const intersects=point=>{let lo=0,hi=1;for(const k of ['x','y','z']){const d=point[k]-view[k];if(Math.abs(d)<1e-9){if(view[k]<=min[k]||view[k]>=max[k])return false;continue}let a=(min[k]-view[k])/d,b=(max[k]-view[k])/d;if(a>b)[a,b]=[b,a];lo=Math.max(lo,a);hi=Math.min(hi,b);if(lo>=hi)return false}return lo>0&&hi<.98};
 for(const x of [target.min.x,target.max.x])for(const y of [target.min.y,target.max.y])for(const z of [target.min.z,target.max.z])if(!intersects({x,y,z}))return false;
 return true;
}

// Only a triangulated axis-aligned rectangular solid, all six faces covered,
// with explicitly non-damageable, opaque material qualifies as a blocker.
export function isVerifiedSolidBox(o){
 if(!o?.isMesh||o.isSkinnedMesh||o.isInstancedMesh||o.userData?.damageable!==false||o.userData?.broken||Array.isArray(o.material)||!o.material||o.material.transparent||o.material.opacity!==1||o.material.alphaTest>0)return false;
 for(let p=o;p;p=p.parent)if(p.userData?.interactive_door||p.userData?.dynamicCollision||p.userData?.damageable===true)return false;
 const g=o.geometry,a=g?.attributes?.position;if(!a||g.morphAttributes?.position?.length||(g.index?.count??a.count)!==36)return false;
 g.computeBoundingBox();const b=g.boundingBox;const axes=['x','y','z'];if(axes.some(k=>b.max[k]-b.min[k]<.01))return false;
 const M=o.matrixWorld?.elements;if(!M)return false;
 // no shear or non-axis-aligned rotation; world AABB then is the real solid.
 for(let i=0;i<3;i++)if([0,1,2].filter(j=>Math.abs(M[i*4+j])>1e-7).length!==1)return false;
 for(let j=0;j<3;j++)if([0,1,2].filter(i=>Math.abs(M[i*4+j])>1e-7).length!==1)return false;
 const faces=new Map();
 for(let i=0;i<36;i+=3){const v=[];for(let k=0;k<3;k++){const j=g.index?g.index.getX(i+k):i+k,p=[a.getX(j),a.getY(j),a.getZ(j)];let bits=0;for(let t=0;t<3;t++){const axis=axes[t];if(Math.abs(p[t]-b.max[axis])<1e-6)bits|=1<<t;else if(Math.abs(p[t]-b.min[axis])>=1e-6)return false}v.push(bits)}
 if(new Set(v).size!==3)return false;const same=axes.map((_,j)=>v.every(x=>(x&(1<<j))===(v[0]&(1<<j)))?j:-1).filter(j=>j>=0);if(same.length!==1)return false;const j=same[0],key=j+':'+(v[0]&(1<<j));if(!faces.has(key))faces.set(key,[]);faces.get(key).push(v)}
 return faces.size===6&&[...faces.values()].every(v=>{if(v.length!==2||new Set(v.flat()).size!==4)return false;const shared=v[0].filter(x=>v[1].includes(x));return shared.length===2&&[3,5,6].includes(shared[0]^shared[1])});
}
