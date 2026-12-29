// Read-only material preview for registered six-face GLB. No texture/PBR asset approval.
import {FACES} from './face-layer-runtime.mjs';
const COLORS={top:[0.28,0.42,0.19,1],front:[0.42,0.38,0.32,1],right:[0.42,0.38,0.32,1],back:[0.42,0.38,0.32,1],left:[0.42,0.38,0.32,1],bottom:[0.28,0.25,0.20,1]};
export function facePreviewColors(evaluated){
 const result={};
 for(const face of FACES){
  const layers=evaluated.faces[face]??[];
  const surface=layers.find(x=>x.active&&x.type==='pbr_surface');
  result[face]=surface?(face==='top'?[0.28,0.42,0.19,1]:[0.42,0.38,0.32,1]):COLORS[face];
 }
 return result;
}
export function applyFaceMaterialPreview(modelViewer,evaluated){
 if(!modelViewer?.model?.materials)throw Error('GLB materials not ready');
 const colors=facePreviewColors(evaluated),applied=[];
 for(const face of FACES){
  const material=modelViewer.model.materials.find(m=>m.name==='face_'+face+'_preview');
  if(!material)throw Error('missing face material: '+face);
  material.pbrMetallicRoughness.setBaseColorFactor(colors[face]);
  applied.push(face);
 }
 return applied;
}
