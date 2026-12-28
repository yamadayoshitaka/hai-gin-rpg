// Convert normalized per-face UV into local 3D coordinates on a variable-size terrain block.
// Preview-only geometry planning. Does not modify the source 2D map or grant placement approval.
import {FACES} from './face-layer-runtime.mjs';
export function faceUVToLocal(face,uv,dimensions,offset=0){
 if(!FACES.includes(face))throw Error('invalid face');
 if(!Array.isArray(uv)||uv.length!==2||uv.some(n=>!Number.isFinite(n)||n<0||n>1))throw Error('invalid UV');
 const {width:w,depth:d,height:h}=dimensions??{};
 if([w,d,h].some(n=>!Number.isFinite(n)||n<=0))throw Error('invalid dimensions');
 if(!Number.isFinite(offset)||offset<0)throw Error('invalid offset');
 const [u,v]=uv;
 switch(face){
 case 'top':return [(u-.5)*w,offset,(v-.5)*d];
 case 'front':return [(u-.5)*w,-h+v*h,d/2+offset];
 case 'right':return [w/2+offset,-h+v*h,(.5-u)*d];
 case 'back':return [(.5-u)*w,-h+v*h,-d/2-offset];
 case 'left':return [-w/2-offset,-h+v*h,(u-.5)*d];
 case 'bottom':return [(u-.5)*w,-h-offset,(.5-v)*d];
 }
}
export function faceInstancePreview(evaluated){
 const result=[];
 for(const face of FACES)for(const layer of evaluated.faces?.[face]??[]){
  if(layer.type!=='instanced_object'||!layer.active)continue;
  const region=layer.regionUV??[0,0,1,1];
  if(!Array.isArray(region)||region.length!==4||region.some(v=>!Number.isFinite(v)||v<0||v>1)||region[0]>=region[2]||region[1]>=region[3])throw Error('invalid regionUV');
  const [u0,v0,u1,v1]=region;
  result.push({face,layerId:layer.id,assetId:layer.assetId??null,
   position:faceUVToLocal(face,[(u0+u1)/2,(v0+v1)/2],evaluated.dimensionsM,.02),
   regionUV:[...region],renderable:false,
   reason:'asset GLB must be registered and approved before rendering'});
 }
 return result;
}
