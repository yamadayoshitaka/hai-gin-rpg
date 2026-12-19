// DEV world: preserve source topology and materials around head, skin and morphs.
// Only rigid opaque surfaces are eligible for conservative index simplification.
export function protectedActorMesh(mesh,headY,bounds){
 const m=mesh.material,g=mesh.geometry;
 return mesh.isSkinnedMesh||Array.isArray(m)||!g?.index||!g.attributes.position||g.attributes.position.isInterleavedBuffer||g.morphAttributes?.position?.length||m?.transparent||m?.alphaTest>0||/face|head|eye|hair|wig|brow|lash|lip|mouth|nose|ear|skin/i.test(mesh.name||'')||bounds.max.y>=headY;
}
export async function prepareQualityActor(T,root,progress=()=>{},simplifier=null){
 root.updateMatrixWorld(true);const bounds=new T.Box3().setFromObject(root),headY=bounds.min.y+(bounds.max.y-bounds.min.y)*.76;let sourceTriangles=0,triangles=0,protectedMeshes=0,optimizedMeshes=0;
 if(!simplifier){try{const {MeshoptSimplifier}=await import('https://cdn.jsdelivr.net/npm/meshoptimizer@0.22.0/meshopt_simplifier.module.js');await MeshoptSimplifier.ready;simplifier=MeshoptSimplifier;}catch(e){console.warn('Conservative simplifier unavailable; keep source',e);}}
 const meshes=[];root.traverseVisible(o=>{if(o.isMesh)meshes.push(o)});
 const records=new Map();
 for(const mesh of meshes){const g=mesh.geometry,n=(g.index?.count??g.attributes.position?.count??0)/3;sourceTriangles+=n;let count=n;
 const box=new T.Box3().setFromObject(mesh);if(protectedActorMesh(mesh,headY,box)){protectedMeshes++;}
 else if(simplifier?.supported&&n>=300&&g.attributes.position.array instanceof Float32Array&&g.groups.length<=1&&!g.morphAttributes?.normal?.length){
  try{let out=records.get(g);if(!out){const [idx,error]=simplifier.simplify(g.index.array,g.attributes.position.array,3,Math.max(3,Math.floor(n*.55)*3),.005,['LockBorder']);if(idx.length>=3&&idx.length<g.index.count&&error<=.005&&idx.every(i=>i<g.attributes.position.count)){out=g.clone();out.setIndex(new T.BufferAttribute(idx,1));out.clearGroups();if(g.groups.length)out.addGroup(0,idx.length,g.groups[0].materialIndex);out.setDrawRange(0,idx.length);records.set(g,out);}}if(out){mesh.geometry=out;count=out.index.count/3;optimizedMeshes++;}}catch(e){console.warn('Source geometry retained',mesh.name,e);}
 }
 triangles+=count;if((protectedMeshes+optimizedMeshes)%24===0){progress('人物形状・骨格保護処理中');await new Promise(r=>setTimeout(r,0));}
 }
 return {sourceTriangles,triangles,protectedMeshes,optimizedMeshes,meshCount:meshes.length};
}
