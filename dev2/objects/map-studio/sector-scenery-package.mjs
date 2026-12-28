import {sceneryManifest} from './sector-scenery.mjs';
import {stitchedScenery} from './sector-scenery-stitch.mjs';
export function buildSceneryPackage(field,centerId,options,vertexHeight=null){
 const manifest=sceneryManifest(field.sectors,centerId,options),by=new Map(field.sectors.map(s=>[s.id,s]));
 const meshes=manifest.entries.filter(e=>e.lod==='adjacent'||e.lod==='middle'||e.lod==='far').map(e=>({assetKey:e.assetKey,...stitchedScenery(field,by.get(e.id),e.lod==='adjacent'?2:e.lod==='middle'?5:10,vertexHeight)}));
 const center=by.get(centerId);return {manifest,meshes,centerOrigin:[center.x*480,0,center.z*360]};
}
