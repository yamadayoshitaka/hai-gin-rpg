// Optional candidate terrain materials. Missing files never affect the approved procedural fallback.
export const CANDIDATE_MATERIALS={grass:'grass',soil:'dry_soil',rock:'rock',sand:'sand',snow:'snow'};
// Bound optional texture loading so a missing remote asset cannot block the viewer.
export async function loadCandidateTerrainTextures(THREE,root='../map-tiles/generated/',timeoutMs=30000){
 const deadline=Date.now()+Math.max(1,timeoutMs);
 const bounded=(promise)=>new Promise(resolve=>{
  const timer=setTimeout(()=>resolve(null),Math.max(1,deadline-Date.now()));
  Promise.resolve(promise).then(value=>{clearTimeout(timer);resolve(value);},()=>{clearTimeout(timer);resolve(null);});
 });
 const base=new URL(root,import.meta.url);
 const response=await bounded(fetch(new URL('manifest.json',base),{cache:'no-store'}).catch(()=>null));
 if(!response?.ok)return new Map();
 const manifest=await bounded(response.json().catch(()=>null));
 if(!manifest||!Array.isArray(manifest.tiles))return new Map();
 const available=new Map(manifest.tiles.filter(x=>x&&x.approved===true&&typeof x.material==='string'&&typeof x.texture==='string').map(x=>[x.material,x.texture]));
 const loader=new THREE.TextureLoader(),result=new Map();
 await Promise.all(Object.entries(CANDIDATE_MATERIALS).map(async ([id,name])=>{
  const file=available.get(name);if(!file||!/^[-a-zA-Z0-9_]+[.]webp$/.test(file))return;
  const texture=await bounded(loader.loadAsync(new URL(file,base).href).catch(()=>null));
  if(!texture)return;
  texture.wrapS=texture.wrapT=THREE.RepeatWrapping;texture.colorSpace=THREE.SRGBColorSpace;texture.anisotropy=2;
  texture.minFilter=THREE.LinearMipmapLinearFilter;texture.generateMipmaps=true;result.set(id,texture);
 }));
 return result;
}
