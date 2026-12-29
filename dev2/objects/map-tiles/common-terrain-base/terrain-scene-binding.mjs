// Read-only bridge from evaluated 2D face layers to a loaded Three.js terrain GLB.
// Material colors are diagnostic only; no texture or formal PBR quality approval.
import {FACES} from './face-layer-runtime.mjs';
import {facePreviewColors} from './face-material-preview.mjs';
export function terrainScenePlan(evaluated){
 const d=evaluated?.dimensionsM;
 if(!d||[d.width,d.depth,d.height].some(v=>!Number.isFinite(v)||v<=0))throw Error('invalid terrain dimensions');
 return {dimensionsM:{...d},colors:facePreviewColors(evaluated)};
}
export function applyTerrainScenePlan(terrainScene,plan){
 if(!terrainScene?.traverse)throw Error('invalid terrain scene');
 const found=new Set();
 terrainScene.traverse(node=>{
  if(!node.isMesh)return;
  const face=FACES.find(f=>node.name==='face_'+f);
  if(!face)return;
  if(found.has(face))throw Error('duplicate terrain face '+face);
  found.add(face);
  // Each face must own its material: do not mutate a material shared with other faces.
  if(!node.material?.clone)throw Error('terrain material unavailable '+face);
  node.material=node.material.clone();
  node.material.color.setRGB(...plan.colors[face].slice(0,3));
  node.material.metalness=0;
  node.material.roughness=1;
  node.material.needsUpdate=true;
 });
 for(const face of FACES)if(!found.has(face))throw Error('missing terrain face '+face);
 return [...found];
}
export function assertTerrainDimensions(bounds,dimensions,tolerance=.005){
 const actual=[bounds.max.x-bounds.min.x,bounds.max.z-bounds.min.z,bounds.max.y-bounds.min.y];
 const expected=[dimensions.width,dimensions.depth,dimensions.height];
 if(actual.some((v,i)=>Math.abs(v-expected[i])>tolerance))throw Error('GLB dimensions differ from 2D source');
 return true;
}
