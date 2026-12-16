import {addHairMotion} from './p607-motion.mjs';
import {createGroomMeshes} from './p607-material.mjs';
export async function exportModularHair(THREE,GLTFExporter,groups,base,options={}){
 const {root,dispose}=createGroomMeshes(THREE,groups,base,options);
 try{
  for(const mesh of root.children){
   mesh.userData.hairPart=mesh.name.replace(/^Hair_/,'');
   mesh.userData.editable=true;
  }
  const animations=options.motion===false?[]:[addHairMotion(THREE,root,options.motionOptions)];
  root.updateMatrixWorld(true);
  const result=await new GLTFExporter().parseAsync(root,{binary:true,animations,onlyVisible:true,maxTextureSize:options.maxTextureSize??2048});
  if(!(result instanceof ArrayBuffer))throw Error('Expected binary GLB');
  return result;
 }finally{dispose()}
}
