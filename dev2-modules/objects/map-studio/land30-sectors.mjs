// DEV2 Erindor: 30 LAND sectors only. Sea is managed separately.
// Temporary-approved registered objects; no invented GLB paths.
const IDs=Array.from({length:30},(_,i)=>'EL-'+String(2+i%6).padStart(2,'0')+'-'+String(5+Math.floor(i/6)).padStart(2,'0'));
export const sectorIds=Object.freeze(IDs);
const G='P1_GRASS_SOIL_V1',R='P1_ROAD_GRAVEL_V1',M='P1_MOUNTAIN_PASS_V1',F='P1_FOREST_GRASS_V1',W='P1_WETLAND_V1',S='P1_SNOW_ROCK_V1',V='P1_VALLEY_V1',B='P1_BRIDGE_V1';
const allowed=new Set([G,R,M,F,W,S,V,B,'P1_SMALL_STONE_V1','P1_FERN_V1','P1_REED_V1','P1_ROCK_CLUSTER_V1','P1_MOUNTAIN_TRAIL_V1']);
export function sectorDraftKey(layout,id){validate(layout,id);return 'dev2-erindor-land30-v2-draft:'+layout+':'+id}
export function sectorTransferKey(layout,id){validate(layout,id);return 'dev2-erindor-land30-v2-viewer:'+layout+':'+id}
function validate(layout,id){if(!/^[\w-]+\.json$/.test(layout)||!IDs.includes(id))throw Error('invalid land sector key')}
function tile(id,x,z){const sx=Number(id.slice(3,5)),sz=Number(id.slice(6,8)),gx=(sx-2)*120+x,gz=(sz-5)*90+z;
 // One continuous road corridor and river across sector boundaries.
 const riverX=245+Math.round(17*Math.sin(gz/105));const roadZ=221+Math.round(12*Math.sin(gx/100));
 if(Math.abs(gz-roadZ)<=1)return R;
 if(Math.abs(gx-riverX)<=2)return W;
 const ridge=180+gx*.25+28*Math.sin(gz/65);
 if(gx>ridge+140)return sz>=8?S:M;
 if(gx>ridge+60)return V;
 if(gz>300&&gx<210)return W;
 if((gx*17+gz*11)%29<8)return F;
 return G;
}
export function createLandSector(id,assets){
 if(!IDs.includes(id))throw Error('unknown land sector '+id);
 const placements=[];
 for(let z=0;z<90;z++)for(let x=0;x<120;x++){
  const assetId=tile(id,x,z);
  if(!allowed.has(assetId)||!assets.has(assetId))throw Error('unregistered land asset '+assetId);
  placements.push({assetId,x,z,height:0,rotation:0,layer:0,scale:[1,1,1]});
 }
 const sx=Number(id.slice(3,5)),sz=Number(id.slice(6,8));
 for(let z=7;z<90;z+=19)for(let x=8;x<120;x+=23){
  const ground=tile(id,x,z);
  const assetId=ground===M||ground===S?'P1_SMALL_STONE_V1':ground===W?'P1_REED_V1':'P1_FERN_V1';
  if(assets.has(assetId))placements.push({assetId,x,z,height:0,rotation:0,layer:1,scale:[1,1,1]});
 }
 return placements;
}
export function assertLand30(placements,assets){
 if(!Array.isArray(placements)||placements.length<10800)throw Error('missing land terrain');
 const blocked=placements.filter(p=>!assets.has(p.assetId)||/OCEAN|SURF|CAVE_ENTRANCE/.test(p.assetId));
 if(blocked.length)throw Error('invalid land assets: '+blocked.length);
 return true;
}
