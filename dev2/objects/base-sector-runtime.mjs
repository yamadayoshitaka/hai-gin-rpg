// Selected-sector view of canonical 2D placement records. No writes, no extra candidates.
import {classifyCoastalTerrain} from '../ui/terrain-coast-profile.mjs';
import {createRoadVegetationClearance} from '../ui/road-vegetation-clearance.mjs';
import {roadJunctions,guardrailClearsJunction,guardrailClearsOtherRoadCorridors} from '../ui/road-junction-guardrail.mjs';
import {guardrailSupportHeight} from '../ui/guardrail-terrain-support.mjs';
export const placementEligible=item=>!!item?.placementReady&&!!(item.temporaryApproval||item.approved);
export function compileSectorLayer3({base,items,assemblyDefinitions,network,terrain,world}){
 if(!Array.isArray(items)||items.some(i=>!i||typeof i.id!=='string'||!i.id))throw Error('第3層登録マスタ不正');
 const registeredIds=new Set();
 for(const item of items){if(registeredIds.has(item.id))throw Error('第3層登録ID重複: '+item.id);registeredIds.add(item.id);}
 const eligible=new Map(items.filter(placementEligible).map(i=>[i.id,i]));
 if(!base?.geometry||!Array.isArray(base.geometry.gridIndex)||base.geometry.gridIndex.length!==2||base.geometry.gridIndex.some(v=>!Number.isSafeInteger(v)))throw Error('第3層区画座標不正');
 if(!assemblyDefinitions||typeof assemblyDefinitions.get!=='function')throw Error('第3層ASSYマスタ不正');
 const placementIds=new Set();
 for(const entry of base.surfaceObjectPlacements||[]){if(!entry?.placementId||placementIds.has(entry.placementId))throw Error('第3層配置ID重複・欠落');placementIds.add(entry.placementId);}

 const {sectorSize:size,columns:cols,rows}=world,seaLevel=terrain.seaLevel;
 const safeHeight=(x,z)=>terrain.height(Math.max(0,Math.min(cols*size,x)),Math.max(0,Math.min(rows*size,z)));
 const roadClearance=createRoadVegetationClearance(network),groups=new Map();
 const placementStats={candidates:0,accepted:0,rejectedRoad:0,rejectedWater:0,rejectedSlope:0};
 for(const site of (base.surfaceObjectPlacements||[]).flatMap(entry=>{
  const parent=eligible.get(entry.assetId);
  if(!parent)throw Error('第3層配置不可: '+entry.assetId);
  const definition=assemblyDefinitions.get(entry.assetId);
  if(parent.assetType==='composite_assy'&&!definition)throw Error('ASSY定義不足: '+entry.assetId);
  if(!definition)return [entry];
  const total=Number(entry.countCandidates??1);
  if(!Number.isInteger(total)||total<1||total>10000)throw Error('ASSY配置数不正');
  const components=definition.composition;
  if(!Array.isArray(components)||!components.length||components.some(x=>!eligible.has(x.assetId)||!Number.isFinite(x.weight)||x.weight<=0))throw Error('ASSY構成不正');
  const sum=components.reduce((s,x)=>s+x.weight,0);
  if(!Number.isFinite(sum)||sum<=0)throw Error('ASSY構成重み合計不正');
  let allocated=0,cumulative=0;
  return components.map((component,i)=>{
   cumulative+=component.weight;
   const next=i===components.length-1?total:Math.round(total*cumulative/sum);
   const countCandidates=next-allocated;allocated=next;
   return {...entry,assetId:component.assetId,countCandidates,forestAssyChild:true,assemblyComponentIndex:i};
  }).filter(x=>x.countCandidates>0);
 })){
  if(typeof site.placementId!=='string'||!site.placementId||typeof base.basePlacementId!=='string'||!base.basePlacementId)throw Error('第3層永続配置ID不足');
  const id=site.assetId,item=eligible.get(id),[sx,sz]=base.geometry.gridIndex;
  if(!item)throw Error('第3層の配置物が未登録・配置不可: '+id+' / '+base.basePlacementId);
  const key=id+':'+sx+':'+sz;
  if(!groups.has(key))groups.set(key,{id,sx,sz,sites:[]});
  const region=site.placementRegionUV,registeredCount=site.countCandidates??1;
  const isForestTree=id==='ERD_FOREST_TEXTURE_CLUSTER_V1'||/TREE|樹木|OAK|PINE|CEDAR|BIRCH|WILLOW/i.test(id);
  if(region&&(!Array.isArray(region)||region.length!==4||region.some(v=>!Number.isFinite(v)||v<0||v>1)||region[0]>=region[2]||region[1]>=region[3]))throw Error('第3層配置領域が不正');
  const count=registeredCount;
  if(!Number.isInteger(count)||count<1||count>10000)throw Error('第3層配置数が不正');
  const baseScale=Number(site.scale??1),rotationY=Number(site.rotationY??site.rotation?.y??0),slopeLimit=Number(site.slopeLimitDeg??40);
  if(!Number.isFinite(baseScale)||baseScale<=0||!Number.isFinite(rotationY)||!Number.isFinite(slopeLimit)||slopeLimit<0||slopeLimit>90)throw Error('第3層配置変換・傾斜制限不正: '+site.placementId);
  const rawSeed=Number(site.seed??0);
  if(!Number.isSafeInteger(rawSeed)||rawSeed<0)throw Error('第3層配置シード不正: '+site.placementId);
  let seed=rawSeed>>>0;
  const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  // Natural forest: preserve registered layer-3 anchors and candidate counts.
  // Previously explicit x/z with countCandidates>1 stacked all trees at one point.
  // Spread those candidates around the anchor, and arrange region candidates into groves.
  const forest=isForestTree;
  const explicitX=site.x??site.position?.x,explicitZ=site.z??site.position?.z;
  const hasX=explicitX!=null,hasZ=explicitZ!=null;
  if(hasX!==hasZ||(hasX&&(!Number.isFinite(Number(explicitX))||!Number.isFinite(Number(explicitZ)))))throw Error('第3層配置アンカー座標不正: '+site.placementId);
  const hasAnchor=hasX&&hasZ;
  const groveCenters=forest&&!hasAnchor&&count>1?Array.from({length:Math.max(3,Math.min(8,Math.ceil(count/22)))},()=>({
   u:(region?region[0]:.08)+(region?region[2]-region[0]:.84)*(.12+.76*random()),
   v:(region?region[1]:.08)+(region?region[3]-region[1]:.84)*(.12+.76*random())
  })):null;
  for(let k=0;k<count;k++){
   let px,pz;
   if(hasAnchor&&count>1){
    // Spread registered multi-candidate clusters instead of drawing every
    // grass, flower or rock at precisely the same world coordinate.
    // Forest keeps its established grove radius. Small registered foliage
    // and rocks use a compact radius scaled to the authored placement.
    const angle=k*2.399963229728653;
    const radius=forest?size*.085:Math.min(size*.045,Math.max(1.5,baseScale*2.5)*Math.sqrt(count));
    const rad=radius*Math.sqrt((k+.5)/count);
    px=Number(explicitX)+Math.cos(angle)*rad;
    pz=Number(explicitZ)+Math.sin(angle)*rad;
   }else if(groveCenters){
    const center=groveCenters[k%groveCenters.length],angle=random()*Math.PI*2;
    const rad=Math.sqrt(random())*.115;
    const u=Math.max(region?.[0]??.02,Math.min(region?.[2]??.98,center.u+Math.cos(angle)*rad));
    const v=Math.max(region?.[1]??.02,Math.min(region?.[3]??.98,center.v+Math.sin(angle)*rad));
    px=(sx+u)*size;pz=(sz+v)*size;
   }else{
    const u=region?region[0]+(region[2]-region[0])*random():.5,v=region?region[1]+(region[3]-region[1])*random():.5;
    px=hasAnchor?Number(explicitX):(sx+u)*size;
    pz=hasAnchor?Number(explicitZ):(sz+v)*size;
   }
   // Keep forest candidates within their registered base; no cross-sector injection.
   px=Math.max(sx*size+.1,Math.min((sx+1)*size-.1,px));
   pz=Math.max(sz*size+.1,Math.min((sz+1)*size-.1,pz));
   // Reject road and guardrail overlaps BEFORE adding visual instances OR trunk collision.
   // Shared 2D road geometry remains authoritative; no per-frame terrain scans.
   placementStats.candidates++;
   if(roadClearance.isExcluded(px,pz)){placementStats.rejectedRoad++;continue;}
   const profile=classifyCoastalTerrain(safeHeight,seaLevel,px,pz,{probeM:1,walkableMaxSlopeDeg:slopeLimit});
   if(profile.underwater){placementStats.rejectedWater++;continue;}
   if(!profile.walkable){placementStats.rejectedSlope++;continue;}
   placementStats.accepted++;
   const variation=forest ? .78+.44*random() : 1;
   const placementRef=Object.freeze({baseId:base.basePlacementId,placementId:site.placementId,childIndex:k,assemblyComponentIndex:site.assemblyComponentIndex??null});
   groups.get(key).sites.push({x:px,z:pz,scale:baseScale*variation,rotationY:site.rotationY!=null||site.rotation?.y!=null?rotationY:random()*Math.PI*2,placementRef});
  }
 }
 return {groups:[...groups.values()].filter(g=>g.sites.length),placementStats};
}
function clipPolygon(polygon,edge,limit,sign){
 const out=[];
 for(let i=0;i<polygon.length;i++){
  const a=polygon[i],b=polygon[(i+1)%polygon.length],av=(a[edge]-limit)*sign,bv=(b[edge]-limit)*sign;
  if(av>=0)out.push(a);
  if((av>=0)!==(bv>=0)){
   const t=av/(av-bv);
   out.push(Object.fromEntries(Object.keys(a).map(k=>[k,a[k]+(b[k]-a[k])*t])));
  }
 }
 return out;
}
// The version-1 canonical network has no surface field; its documented DEV2
// renderer uses this registered gravel master. This is a material binding only.
export function resolveRoadSurfaceAssetId(network){
 if(network?.schemaVersion!==1||network.coordinateSystem!=='WORLD_XZ_METERS'||network.canonical!==true)throw Error('街道材質の正本形式不一致');
 const id=network.surfaceAssetId??'DEV2_SURFACE_ROAD_GRAVEL_V1';
 if(typeof id!=='string'||!id)throw Error('登録街道材質ID不正');
 return {id,binding:network.surfaceAssetId?'network':'legacy-registered-v1'};
}
export function compileSectorRoads({base,items,network,terrain,world}){
 if(network.coordinateSystem!=='WORLD_XZ_METERS'||!Array.isArray(network.roads))throw Error('街道正本形式不一致');
 const {sectorSize:size}=world,[sx,sz]=base.geometry.gridIndex;
 const x0=sx*size,x1=x0+size,z0=sz*size,z1=z0+size;
 const height=(x,z)=>terrain.height(Math.max(0,Math.min(world.columns*size,x)),Math.max(0,Math.min(world.rows*size,z)));
 const junctions=roadJunctions(network.roads),byId=new Map(items.map(i=>[i.id,i]));
 const positions=[],uvs=[],indices=[],rails=[],roadIds=new Set();
 for(const road of network.roads){
  const item=byId.get(road.guardrailAssetId),pitch=road.guardrailPitchM;
  if(!placementEligible(item)||!Number.isFinite(pitch)||pitch<=0||!Number.isFinite(road.widthM)||road.widthM<=0||!Array.isArray(road.centerline)||road.centerline.length<2||!road.centerline.every(p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.z)))throw Error('登録街道・ガードレール不正: '+road.id);
  for(let k=1;k<road.centerline.length;k++){
   const a=road.centerline[k-1],b=road.centerline[k],dx=b.x-a.x,dz=b.z-a.z,len=Math.hypot(dx,dz);
   if(!Number.isFinite(len)||len/pitch>100000||len/8>100000)throw Error('街道生成負荷上限超過: '+road.id);
   if(len<.01)continue;
   const nx=-dz/len*road.widthM/2,nz=dx/len*road.widthM/2;
   if(Math.max(a.x,b.x)+Math.abs(nx)*1.22<x0||Math.min(a.x,b.x)-Math.abs(nx)*1.22>x1||Math.max(a.z,b.z)+Math.abs(nz)*1.22<z0||Math.min(a.z,b.z)-Math.abs(nz)*1.22>z1)continue;
   for(let dist=pitch/2;dist<len;dist+=pitch){
    const t=dist/len;
    for(const side of [-1,1]){
     const x=a.x+dx*t+nx*side*1.22,z=a.z+dz*t+nz*side*1.22;
     if(x<x0||x>=x1||z<z0||z>=z1)continue;
     if(!guardrailClearsJunction({x,z},junctions,Math.max(5,road.widthM*.95))||!guardrailClearsOtherRoadCorridors({x,z},road.id,network.roads))continue;
     rails.push({id:item.id,x,z,y:guardrailSupportHeight(height,x,z,dx,dz,pitch/2),rotationY:Math.atan2(-dz,dx),pitch,roadId:road.id,baseId:base.basePlacementId,side,k,dist});
    }
   }
   const steps=Math.max(1,Math.ceil(len/8));
   const pt=(t,s)=>({x:a.x+dx*t+nx*s,z:a.z+dz*t+nz*s,u:len*t/4,v:(s+1)/2});
   for(let j=0;j<steps;j++){
    let polygon=[pt(j/steps,-1),pt((j+1)/steps,-1),pt((j+1)/steps,1),pt(j/steps,1)];
    for(const [edge,limit,sign] of [['x',x0,1],['x',x1,-1],['z',z0,1],['z',z1,-1]])polygon=clipPolygon(polygon,edge,limit,sign);
    if(polygon.length<3)continue;
    const at=positions.length/3;
    for(const p of polygon){positions.push(p.x,height(p.x,p.z)+.16,p.z);uvs.push(p.u,p.v);}
    for(let i=1;i+1<polygon.length;i++)indices.push(at,at+i+1,at+i);
    roadIds.add(road.id);
   }
  }
 }
 return {positions,uvs,indices,rails,roadIds:[...roadIds]};
}
export function compileSectorGround(base,terrain,world,segments=8){
 const size=world.sectorSize,[sx,sz]=base.geometry.gridIndex,positions=[],normals=[],uvs=[],indices=[];
 for(let z=0;z<=segments;z++)for(let x=0;x<=segments;x++){
  const px=(sx+x/segments)*size,pz=(sz+z/segments)*size;
  positions.push(px,terrain.vertexHeight(px,pz),pz);normals.push(...terrain.normalAt(px,pz));uvs.push(px/size*48,pz/size*48);
 }
 for(let z=0;z<segments;z++)for(let x=0;x<segments;x++){const a=z*(segments+1)+x,c=a+segments+1;indices.push(a,c,a+1,c,c+1,a+1);}
 return {positions,normals,uvs,indices};
}
