// New 2D sector source contract. Retired tile IDs survive as semantic labels ONLY.
import {resolveProvisionalFaceInstances} from '../map-tiles/common-terrain-base/provisional-face-placement.mjs';
import {terrainPatchBase} from './erindor-terrain-base.mjs';
export const COMMON_BASE='COMMON_TERRAIN_LAYERED_V1';
const W=120,H=90,S=4;
function assertBase(registry){
 const g=resolveProvisionalFaceInstances([{assetId:COMMON_BASE}],registry)[0];
 if(!g.placeable2D||!g.modelPath)throw Error('registered provisional common terrain required');
 return g;
}
export function createProvisionalSectorSource(field,sectorId,registry){
 assertBase(registry);
 const sector=field.sectors.find(s=>s.id===sectorId);if(!sector)throw Error('unknown sector '+sectorId);
 const heights=Array.from({length:H+1},(_,z)=>Array.from({length:W+1},(_,x)=>field.vertex(sector.x*W+x,sector.z*H+z)));
 const semantics=[],baseSemanticTerrain=[],roadCells=[],riverCells=[];
 for(let z=0;z<H;z++)for(let x=0;x<W;x++){
  const c=field.cell(sector,x,z,[heights[z][x],heights[z][x+1],heights[z+1][x+1],heights[z+1][x]]),i=z*W+x;
  // Do not resolve retired P1 terrain IDs as assets. Materials are not yet mapped.
  semantics.push(c.tileId);baseSemanticTerrain.push(c.baseTileId??c.tileId);if(c.road)roadCells.push(i);if(c.river)riverCells.push(i);
 }
 return {version:1,sectorId,grid:{x:sector.x,z:sector.z},width:W,height:H,cellSizeM:S,baseAssetId:COMMON_BASE,heightsM:heights,semanticTerrain:semantics,baseSemanticTerrain,roadCells,riverCells,materialStatus:'unmapped',faceOverrides:[]};
}
export function deriveProvisionalSectorMesh(source,registry){
 const base=assertBase(registry);
 if(source?.version!==1||source.baseAssetId!==COMMON_BASE||source.width!==W||source.height!==H||source.cellSizeM!==S||!source.grid||!Number.isInteger(source.grid.x)||!Number.isInteger(source.grid.z)||typeof source.sectorId!=='string'||source.heightsM?.length!==H+1||source.heightsM.some(row=>row.length!==W+1)||source.semanticTerrain?.length!==W*H||!source.semanticTerrain.every(x=>typeof x==='string'))throw Error('invalid saved 2D sector');
 // All terrain vertices come from the saved 2D source; no retired GLB substitution.
 const mesh=terrainPatchBase(source.heightsM,{cellSizeM:S,includeBottom:false});
 return {sectorId:source.sectorId,baseAssetId:COMMON_BASE,baseModelPath:base.modelPath,origin:[source.grid.x*W*S,mesh.originHeightM,source.grid.z*H*S],positions:mesh.positions,indices:mesh.indices,materialStatus:'unmapped',semanticTerrain:source.semanticTerrain,provisional:true};
}

