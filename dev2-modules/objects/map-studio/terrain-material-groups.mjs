import {readMigratedCell} from './terrain-sector-migration.mjs';
// Indexed terrain: one group per distinct material (not 10,800 draw calls).
export function buildSectorMaterialGroups(source,mesh){
 const batches=new Map(),uv=[];
 for(let i=0;i<source.width*source.height;i++){
  const x=i%source.width,z=Math.floor(i/source.width),p=readMigratedCell(source,x,z).topSurface??null,key=p?.assetId??'__missing';
  if(!batches.has(key))batches.set(key,{material:p,indices:[]});
  batches.get(key).indices.push(...mesh.indices.slice(i*6,i*6+6));
 }
 if(mesh.indices.length!==source.width*source.height*6)throw Error('expected top-only geometry');
 for(let i=0;i<mesh.positions.length;i+=3)uv.push((mesh.positions[i]+mesh.origin[0])/4,-(mesh.positions[i+2]+mesh.origin[2])/4);
 const indices=[],materials=[],groups=[];
 for(const {material,indices:part} of batches.values()){groups.push({start:indices.length,count:part.length,materialIndex:materials.length});for(const v of part)indices.push(v);materials.push(material);}
 return {uv,indices,materials,groups};
}
