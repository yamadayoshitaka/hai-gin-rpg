/** Convert a geographic plan into the sole 2D layout using the approved object graph.
 * Planning roles are not asset IDs and never enter the editor/viewer placements.
 * All required semantics must resolve uniquely before a placement is produced.
 */
import {mapPreviewObjects} from '../object-graph.mjs';
import {compilePlacements} from './compile.mjs';
const round=n=>Math.round(n*1000)/1000;
function noise(x,z,seed){let n=(Math.imul(x+1,73856093)^Math.imul(z+1,19349663)^seed)>>>0;n=Math.imul(n^(n>>>16),0x45d9f3b)>>>0;return ((n^(n>>>16))>>>0)/4294967296;}
const ellipse=(x,z,c)=>((x-c.x)/c.rx)**2+((z-c.z)/c.rz)**2;
export function geographicCells(layout){
 const {width:W,height:H,cellSizeM,constructionPlan:p}=layout;
 if(!p||p.version!==1||!Number.isInteger(W)||!Number.isInteger(H)||W*H>100000||W<24||H<24||!(cellSizeM>0))throw Error('invalid geographic plan');
 const riverX=p.river.xCell;
 const altitude=(x,z)=>{
  const hills=p.hills.reduce((v,h)=>v+h.heightM*Math.exp(-ellipse(x,z,h)),0);
  const channel=Math.exp(-(((x-riverX)/p.river.valleyRadiusCells)**2));
  return p.baseElevationM+hills*(1-.96*channel)-p.river.valleyDepthM*channel+p.river.sourceGradientM*(1-z/(H-1));
 };
 const ground=[],props=[];
 for(let z=0;z<H;z++)for(let x=0;x<W;x++){
  const h=altitude(x,z),rx=Math.abs(x-riverX);
  const roadZ=p.road.zCell+p.road.amplitudeCells*Math.sin(x/p.road.periodCells);
  const road=x<=p.road.endXCell&&Math.abs(z-roadZ)<p.road.halfWidthCells;
  const forest=p.forests.find(f=>ellipse(x,z,f)<1);
  const flower=p.meadows.some(f=>ellipse(x,z,f)<1);
  let role='grassland';
  if(rx===0)role='river';
  else if(rx<=p.river.bankWidthCells)role='sand';
  else if(road)role='road';
  else if(forest)role='forestfloor';
  else if(flower)role='flowermeadow';
  const y=round(h);
  // Shared analytic corners make adjacent land cell heights identical.
  const corners=[[x-.5,z-.5],[x+.5,z-.5],[x-.5,z+.5],[x+.5,z+.5]].map(([a,b])=>round(altitude(a,b)-y));
  ground.push({role,x,z,height:y,cornerOffsetsM:corners});
  if(rx<=p.river.bankWidthCells+1||road||Math.abs(z-roadZ)<p.road.halfWidthCells+1)continue;
  const n=noise(x,z,p.seed),spacing=p.props.spacingCells;
  if(x%spacing===0&&z%spacing===0){
   let prop=null;
   if(forest&&n<p.props.forestTreeProbability)prop=forest.treeRole;
   else if(!forest&&n<p.props.rockProbability)prop='rock';
   else if(n>.94)prop='shrub';
   else if(flower&&n>.78)prop='grass';
   if(prop){
    const scale=prop.endsWith('_tree')?.85+n*.65:prop==='rock'?.7+n*.65:.75+n*.5;
    props.push({role:prop,x,z,height:y,rotation:Math.floor(noise(z,x,p.seed+36)*360),scale:[round(scale),round(scale),round(scale)]});
   }
  }
 }
 return {ground,props};
}
function semantic(row){
 if(row.generationRecipeKey)return row.generationRecipeKey;
 if(row.sourceGenerator?.endsWith('build_branching_trees_blender.py'))return row.sourceArtifact?.modelName;
 return null;
}
export function planStatus(layout,registry){
 const {ground,props}=geographicCells(layout);
 const planned=[...ground,...props],counts={};
 for(const {role} of planned)counts[role]=(counts[role]||0)+1;
 const approved=mapPreviewObjects(registry);
 const resolution=new Map(),missing=[],ambiguous=[];
 for(const role of Object.keys(counts)){
  const choices=[...approved.values()].filter(row=>semantic(row)===role);
  if(choices.length===1)resolution.set(role,choices[0].id);
  else if(choices.length===0)missing.push(role);
  else ambiguous.push(role);
 }
 return {ready:!missing.length&&!ambiguous.length,counts,groundCount:ground.length,propCount:props.length,missing,ambiguous,resolution,planned};
}
export function materializeField(layout,registry){
 const status=planStatus(layout,registry);
 if(!status.ready)throw Error('配置生成禁止: 承認済み資産なし='+status.missing.join(',')+'; 重複='+status.ambiguous.join(','));
 const placements=status.planned.map(({role,...p})=>({assetId:status.resolution.get(role),...p}));
 const compiled=compilePlacements(placements,mapPreviewObjects(registry),layout);
 if(compiled.diagnostics.length||compiled.sourcePlacements.length!==placements.length)throw Error('2D→3Dコンパイル不整合: '+JSON.stringify(compiled.diagnostics.slice(0,3)));
 if(compiled.walkCells.length!==layout.width*layout.height||!compiled.walkCells.some(x=>x.walkable===true))throw Error('歩行地形なし');
 return {...layout,constructionStatus:'materialized-approved-only',placements};
}
