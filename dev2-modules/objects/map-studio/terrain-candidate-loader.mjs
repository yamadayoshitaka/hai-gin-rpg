// Optional candidate terrain materials. Missing files never affect the approved procedural fallback.
export const CANDIDATE_MATERIALS={grass:'grass',soil:'dry_soil',rock:'rock',sand:'sand',snow:'snow'};
export async function loadCandidateTerrainTextures(THREE,root='./map-tiles/generated/'){
 const base=new URL(root,import.meta.url);
 let manifest;
 try{const response=await fetch(new URL('manifest.json',base),{cache:'no-store'});if(!response.ok)return new Map();manifest=await response.json();}catch{return new Map();}
 if(!manifest||manifest.approved!==true||!Array.isArray(manifest.tiles))return new Map();
 const available=new Map(manifest.tiles.filter(x=>x&&typeof x.name==='string'&&typeof x.file==='string').map(x=>[x.name,x.file]));
 const loader=new THREE.TextureLoader(),result=new Map();
 await Promise.all(Object.entries(CANDIDATE_MATERIALS).map(async ([id,name])=>{
  const file=available.get(name);if(!file||!/^[-\\w]+\\.webp$/.test(file))return;
  try{const texture=await loader.loadAsync(new URL(file,base).href);texture.wrapS=texture.wrapT=THREE.RepeatWrapping;texture.colorSpace=THREE.SRGBColorSpace;texture.anisotropy=2;texture.minFilter=THREE.LinearMipmapLinearFilter;texture.generateMipmaps=true;result.set(id,texture);}catch{/* keep procedural material */}
 }));
 return result;
}
