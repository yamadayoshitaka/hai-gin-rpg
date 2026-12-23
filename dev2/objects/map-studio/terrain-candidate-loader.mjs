// Optional candidate terrain materials. Missing files never affect the approved procedural fallback.
export const CANDIDATE_MATERIALS={grass:'grass',soil:'soil',rock:'rock',sand:'sand',snow:'snow',water:'river',road:'cobblestone',cliff:'cliff',river:'river',waterfall:'waterfall',shallows:'shallows',ice:'ice',lava:'lava',mud:'mud',forest_floor:'forest_floor',flower_meadow:'flower_meadow',wasteland:'wasteland'};
export const ATLAS_VARIANTS=['grass','meadow','flower_grass','forest_floor','dry_soil','dark_soil','rock','moss_rock','sand','gravel','moss','clover','snow','dirty_snow','pebbles','boulders'];
// Bound optional texture loading so a missing remote asset cannot block the viewer.
export async function loadCandidateTerrainTextures(THREE,root='../map-tiles/generated/',timeoutMs=30000){
 const deadline=Date.now()+Math.max(1,timeoutMs);
 const bounded=(promise,onLate)=>new Promise(resolve=>{
  let finished=false;
  const timer=setTimeout(()=>{finished=true;resolve(null);},Math.max(1,deadline-Date.now()));
  Promise.resolve(promise).then(value=>{
   if(finished){onLate?.(value);return;}
   finished=true;clearTimeout(timer);resolve(value);
  },()=>{if(!finished){finished=true;clearTimeout(timer);resolve(null);}});
 });
 const base=new URL(root,import.meta.url);
 const response=await bounded(Promise.resolve().then(()=>fetch(new URL('manifest.json',base),{cache:'no-store'})));
 if(!response?.ok)return new Map();
 const manifest=await bounded(Promise.resolve().then(()=>response.json()));
 if(!manifest||!Array.isArray(manifest.tiles))return new Map();
 const available=new Map(manifest.tiles.filter(x=>x&&x.approved===true&&typeof x.material==='string'&&typeof x.texture==='string'&&/^[-a-zA-Z0-9_]+[.]webp$/.test(x.texture)).map(x=>[x.material,x.texture]));
 const loader=new THREE.TextureLoader(),result=new Map(),cache=new Map();
 const requested=new Map(ATLAS_VARIANTS.map(name=>['atlas:'+name,name]));
 for(const [id,name] of Object.entries(CANDIDATE_MATERIALS))requested.set(id,name);
 await Promise.all([...requested].map(async ([id,name])=>{
  const file=available.get(name);if(!file||!/^[-a-zA-Z0-9_]+[.]webp$/.test(file))return;
  if(!cache.has(file))cache.set(file,bounded(Promise.resolve().then(()=>loader.loadAsync(new URL(file,base).href)),late=>late?.dispose?.()));
  const texture=await cache.get(file);
  if(!texture)return;
  texture.wrapS=texture.wrapT=THREE.RepeatWrapping;texture.colorSpace=THREE.SRGBColorSpace;texture.anisotropy=2;
  texture.minFilter=THREE.LinearMipmapLinearFilter;texture.generateMipmaps=true;result.set(id,texture);
 }));
 return result;
}
