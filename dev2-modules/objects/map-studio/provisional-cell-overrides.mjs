// Sparse per-cell face overrides for the provisional 2D source.
import {validateFaceStack,FACES} from '../map-tiles/common-terrain-base/face-layer-runtime.mjs';
import {resolveProvisionalFaceInstances} from '../map-tiles/common-terrain-base/provisional-face-placement.mjs';
function index(source,x,z){
 if(!Number.isInteger(x)||!Number.isInteger(z)||x<0||z<0||x>=source.width||z>=source.height)throw Error('cell out of bounds');
 return z*source.width+x;
}
export function readCellOverride(source,x,z){
 const i=index(source,x,z);
 const entry=source.faceOverrides.find(e=>e.cellIndex===i);
 return entry?structuredClone(entry.config):null;
}
export function writeCellOverride(source,x,z,config,registry){
 const i=index(source,x,z);
 const validated=validateFaceStack(config);
 if(config.objectId!==source.baseAssetId)throw Error('base mismatch');
 const entries=FACES.flatMap(f=>validated.faces[f]);
 if(resolveProvisionalFaceInstances(entries,registry).some(e=>!e.placeable2D))throw Error('unregistered or withdrawn asset');
 const next=source.faceOverrides.filter(e=>e.cellIndex!==i);
 if(entries.length)next.push({cellIndex:i,config:structuredClone(config)});
 next.sort((a,b)=>a.cellIndex-b.cellIndex);
 return {...source,faceOverrides:next};
}
