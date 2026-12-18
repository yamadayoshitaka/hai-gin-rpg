import {assembleTreeSkeleton} from './tree-reference-skeleton.mjs';
import {treeBranchMesh} from './tree-reference-branch-mesh.mjs';
import {treeFoliageMesh} from './tree-reference-foliage-mesh.mjs';
export function buildTreeCandidate({id,sourceId,parts,cards,materials}){
 if(!id||!sourceId||!materials?.bark||!materials?.leaf)throw Error('Missing source or materials');
 const skeleton=assembleTreeSkeleton(parts);
 if(!Array.isArray(cards)||!cards.length)throw Error('Missing foliage observations');
 const lods=[24,12,6].map((segments,level)=>({level,segments,meshes:[...skeleton.parts.map(p=>({...treeBranchMesh(p,segments),material:'bark'})),{...treeFoliageMesh(cards),material:'leaf'}]}));
 return {id,sourceId,materials,lods,status:'candidate',impostor:'pending',validation:'pending',limitations:['foliage count unchanged across LOD','branch UV and end caps pending']};
}
