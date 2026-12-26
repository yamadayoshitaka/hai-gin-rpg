/** Stage a 24x24 playable terrain pilot in the ONE canonical 2D map only
 * AFTER four individually approved photo-PBR GLB objects are registered.
 * Neither generation nor this planning step can approve an object.
 */
import {readFileSync,writeFileSync,renameSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {mapPreviewObjects,isPhotorealisticApproved} from '../object-graph.mjs';
import {compilePlacements} from './compile.mjs';

export const REQUIRED=Object.freeze({
 grassland:'NATURE_REBUILD_GRASSLAND_REVISION',
 road:'NATURE_REBUILD_ROAD_REVISION',
 rock:'NATURE_REBUILD_ROCK_REVISION',
 forestfloor:'NATURE_REBUILD_FORESTFLOOR_REVISION'
});
const approved=(registry,id)=>{
 const row=(registry?.items||[]).find(item=>item.id===id);
 return row&&row.status==='approved'&&row.approved===true&&row.active===true
  &&isPhotorealisticApproved(row)
  &&row.qualityReview?.mobilePerformance===true
  &&typeof row.activeModelSha256==='string'&&/^[a-f0-9]{64}$/.test(row.activeModelSha256)
  &&typeof row.activeModel==='string'
  &&/^generated\/[A-Za-z0-9_/-]+\.glb$/.test(row.activeModel)
  &&['near','mid','far'].every(level=>typeof row.lodModels?.[level]?.repoPath==='string');
};
export function planApprovedPilot(layout,registry){
 if(!layout||layout.width<60||layout.height<60||!Array.isArray(layout.placements))
  throw Error('CANONICAL_2D_LAYOUT_INVALID');
 if(layout.placements.length)return {ok:false,blocked:['CANONICAL_2D_HAS_USER_PLACEMENTS'],placements:[]};
 const available=mapPreviewObjects(registry);
 const blocked=Object.values(REQUIRED).filter(id=>!approved(registry,id)||!available.has(id));
 if(blocked.length)return {ok:false,blocked,placements:[]};
 const placements=[];
 // 24 x 24 authoring region at the center of the 120 x 90 layout.
 // Road is a center ribbon, surrounded by forest floor and grass.
 for(let z=28;z<52;z++)for(let x=44;x<68;x++){
  const curved=56+Math.round(Math.sin((z-28)/5)*2);
  let role=Math.abs(x-curved)<=2?'road':(x<53&&z>38?'forestfloor':'grassland');
  if(x===49&&z===45)role='rock';
  placements.push({assetId:REQUIRED[role],x,z,height:0,rotation:0,
                  pitch:0,roll:0,layer:0,scale:[1,1,1]});
 }
 const compiled=compilePlacements(placements,available,layout);
 if(compiled.diagnostics.length||compiled.sourcePlacements.length!==placements.length)
  throw Error('2D_3D_COMPILER_REJECTED_'+JSON.stringify(compiled.diagnostics.slice(0,3)));
 if(!compiled.walkCells.some(x=>x.walkable))
  throw Error('NO_WALKABLE_AREA');
 return {ok:true,blocked:[],placements,compiledCount:compiled.instances.length};
}
// Separate physical asset check required before writing to the one authoritative 2D JSON.
// A registry boolean alone is not evidence that the approved GLB actually exists.
export function assertApprovedGlbFiles(registry){
 for(const id of Object.values(REQUIRED)){
  const row=registry.items.find(x=>x.id===id);
  if(!approved(registry,id))throw Error('NOT_APPROVED_FOR_2D:'+id);
  const all=[{repoPath:'dev2-modules/objects/'+row.activeModel,sha256:row.activeModelSha256},
    ...['near','mid','far'].map(level=>row.lodModels[level])];
  for(const entry of all){
   const p=entry.repoPath;
   if(typeof p!=='string'||!/^dev2-modules\\/objects\\/[A-Za-z0-9_./-]+\\.glb$/.test(p)||p.split('/').includes('..'))
    throw Error('UNSAFE_APPROVED_ASSET_PATH:'+id);
   const file=new URL('../'+p.slice('dev2-modules/objects/'.length),import.meta.url);
   if(!existsSync(file))throw Error('APPROVED_GLB_MISSING:'+id+':'+p);
   if(typeof entry.sha256==='string'){
    const digest=createHash('sha256').update(readFileSync(file)).digest('hex');
    if(entry.sha256!==digest)throw Error('APPROVED_GLB_HASH_MISMATCH:'+id+':'+p);
   }
  }
 }
}

function main(){
 const hierarchy=JSON.parse(readFileSync(new URL('./world-hierarchy.json',import.meta.url),'utf8'));
 const refs=hierarchy.nodes.filter(x=>typeof x.layoutPath==='string');
 if(refs.length!==1||!/^[-\w]+\.json$/.test(refs[0].layoutPath))
  throw Error('MULTIPLE_OR_INVALID_2D_MASTERS');
 const path=new URL('./'+refs[0].layoutPath,import.meta.url);
 const layout=JSON.parse(readFileSync(path,'utf8'));
 const registry=JSON.parse(readFileSync(new URL('../registry.json',import.meta.url),'utf8'));
 const report=planApprovedPilot(layout,registry);
 console.log(JSON.stringify({ok:report.ok,blocked:report.blocked,count:report.placements.length},null,2));
 if(!process.argv.includes('--apply-if-ready'))return;
 if(!report.ok){
  console.log('FAIL_CLOSED_NO_2D_MUTATION');
  return;
 }
 assertApprovedGlbFiles(registry);
 const next={...layout,placements:report.placements,constructionStatus:'materialized-approved-photoreal-pilot'};
 const dest=fileURLToPath(path),tmp=dest+'.safe.tmp';
 writeFileSync(tmp,JSON.stringify(next,null,2)+'\n');
 renameSync(tmp,dest);
 console.log('APPROVED_2D_PILOT_SAVED '+report.placements.length);
}
if(process.argv[1]&&fileURLToPath(import.meta.url)===process.argv[1])main();
