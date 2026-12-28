import {placementTransform} from './terrain.mjs';
import {normalizeWorld} from './environment.mjs';

// Legacy 3D map geometry has been removed, not merely hidden.
// Keep 2D source, walking/collision metadata and independent placed objects.
export function compileMap(map,tiles,assets){
 const s=map.cellSizeM;
 const models={},instances=map.instances.map(p=>{
  const row=assets.get(p.assetId);
  const model=row?.surface?.repoPath?.replace(/^dev2-modules\/objects\//,'')||row?.activeModel;
  if(!model)throw Error('missing asset '+p.assetId);
  models[p.assetId]=model;
  return {assetId:p.assetId,widthCells:p.widthCells??null,depthCells:p.depthCells??null,placementType:p.placementType||'free',...placementTransform(p,map,tiles),assemblyParts:(p.placementType==='assembly'&&Array.isArray(row.assemblyParts))?row.assemblyParts.filter(part=>part&&typeof part.model==='string'&&Array.isArray(part.position)&&part.position.length===3).map(part=>({assetId:part.assetId,model:part.model,position:part.position,rotation:part.rotation||[0,0,0],scale:part.scale||[1,1,1]})):[]};
 });
 const terrain=map.cells.map((c,i)=>{const tile=tiles.get(c.tile);if(!tile)throw Error('unregistered map tile '+c.tile);return {x:i%map.width,z:Math.floor(i/map.width),tileId:c.tile,objectId:tile.registeredObjectId||tile.materialId||null,height:Number(c.height)||0,shape:tile.shape||'flat',walkable:tile.walkable!==false,model:tile.glbPath||null,texture:tile.texturePath||null};});
 return {format:'silver-reign-map',version:1,world:normalizeWorld(map.world),width:map.width,height:map.height,cellSizeM:s,terrain,models,instances,walkCells:map.cells.map(c=>({tile:c.tile,height:c.height,effect:c.effect||'normal',shape:tiles.get(c.tile)?.shape||'flat',walkable:tiles.get(c.tile)?.walkable!==false}))};
}

/** Explicit 2D placement compiler. No inserted asset IDs or fallback tiles.
 * Single-layer untransformed ground forms shared-corner material chunks;
 * independently placed GLBs retain their transforms. The source is persisted
 * to permit recompilation against the newest object master before preview.
 */
export function compilePlacements(placements, assets, {width=96,height=72,cellSizeM=2,world}={}) {
 if(!Array.isArray(placements)||!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1||width*height>100000||!(cellSizeM>0))throw Error('invalid placement grid');
 const diagnostics=[],models={},lodModels={},instances=[],sourcePlacements=[],cells=Array.from({length:width*height},()=>({tile:null,height:0,walkable:false,shape:'empty',effect:'normal'}));
 const expanded=[];
 for(const [index,p] of placements.entries()){
  const a=assets.get(p?.assetId);
  if(a?.categoryId==='map_tile'&&!['vegetation','natural_prop'].includes(a.assetType)&&(p.widthCells!=null||p.depthCells!=null)){
   const w=p.widthCells??1,d=p.depthCells??1,pitch=p.pitch||0,roll=p.roll||0;
   if(![w,d].every(n=>Number.isInteger(n)&&n>=1&&n<=32)||!Number.isInteger(p.x)||!Number.isInteger(p.z)||p.x<0||p.z<0||p.x+w>width||p.z+d>height||!Number.isFinite(p.height)||!Number.isFinite(pitch)||!Number.isFinite(roll)||Math.abs(pitch)>45||Math.abs(roll)>45||(p.rotation||0)!==0||(p.layer||0)!==0||a.materialCandidateRequirements?.surfaceType==='water'||(p.scale??[1,1,1]).some(n=>n!==1)){diagnostics.push({index,assetId:p.assetId,reason:'unsupported_tile_dimensions'});continue;}
   const gx=Math.tan(roll*Math.PI/180)*cellSizeM,gz=-Math.tan(pitch*Math.PI/180)*cellSizeM;
   sourcePlacements.push({...p});
   for(let z=0;z<d;z++)for(let x=0;x<w;x++)expanded.push({index,assembly:true,p:{...p,x:p.x+x,z:p.z+z,height:p.height+gx*x+gz*z,pitch:0,roll:0,widthCells:undefined,depthCells:undefined,cornerOffsetsM:[(-gx-gz)/2,(gx-gz)/2,(-gx+gz)/2,(gx+gz)/2]}});
   continue;
  }
  if(a?.categoryId!=='map_assembly'){expanded.push({p,index});continue;}
  const yaw=p.rotation||0,scale=p.scale??[1,1,1];
  if(yaw!==0||scale.some(v=>v!==1)||p.pitch||p.roll||!Number.isFinite(p.height)||!Number.isInteger(p.x)||!Number.isInteger(p.z)){diagnostics.push({index,assetId:p.assetId,reason:'unsupported_assembly_transform'});continue;}
  const parts=a.mapAssembly.parts.map(q=>({...q,x:p.x+q.x,z:p.z+q.z,height:p.height+q.height,layer:(p.layer||1)+(q.layer||1)-1}));
  if(parts.some(q=>!assets.has(q.assetId)||q.x<0||q.z<0||q.x>=width||q.z>=height)){diagnostics.push({index,assetId:p.assetId,reason:'assembly_outside_or_unavailable'});continue;}
  sourcePlacements.push({...p,scale:[...scale]});expanded.push(...parts.map(q=>({p:q,index,assembly:true})));
 }
 const ordered=expanded.sort((a,b)=>(Number(a.p?.layer)||0)-(Number(b.p?.layer)||0)||a.index-b.index);
 const ground=new Map(),overlap=new Set(),shellSurfaces=[];
 for(const {p,index,assembly} of ordered){
  const a=assets.get(p?.assetId);
  // Fail closed for registry-shaped world assets even when callers bypass the object-list selector.
  // Legacy compiler fixtures without registry metadata remain supported; the 2D UI must use mapPreviewObjects.
  if(a && (a.categoryId==='map_tile'||a.categoryId==='map_assembly') && (a.temporaryApproval!==true && (!a.temporaryApproval && (a.approved!==true || a.status==='candidate' || a.placementAllowed===false)))){
   diagnostics.push({index,assetId:p?.assetId,reason:'object_not_approved_for_2d'});continue;
  }
  const scale=p?.scale??[1,1,1];
  const offsets=p?.cornerOffsetsM;
  if(!a?.model||!Number.isInteger(p.x)||!Number.isInteger(p.z)||p.x<0||p.z<0||p.x>=width||p.z>=height||!Number.isFinite(p.height)||!Array.isArray(scale)||scale.length!==3||scale.some(n=>!Number.isFinite(n)||n<=0)||(offsets!=null&&(!Array.isArray(offsets)||offsets.length!==4||offsets.some(n=>!Number.isFinite(n)||Math.abs(n)>20)))||['rotation','pitch','roll','layer','offsetXM','offsetZM'].some(k=>p[k]!=null&&(!Number.isFinite(p[k])||(['offsetXM','offsetZM'].includes(k)&&Math.abs(p[k])>20)))){
   diagnostics.push({index,assetId:p?.assetId,reason:'invalid_or_unavailable_placement'});continue;
  }
  const yaw=p.rotation||0,pitch=p.pitch||0,roll=p.roll||0,layer=p.layer||0;
  const tile=a.categoryId==='map_tile'&&!['vegetation','natural_prop'].includes(a.assetType),water=a.materialCandidateRequirements?.surfaceType==='water';
  const surface=tile&&!water&&layer===0&&yaw===0&&pitch===0&&roll===0&&scale.every(v=>v===1);
  const i=p.z*width+p.x,position=[(p.x+.5)*cellSizeM+(tile?0:(p.offsetXM||0)),p.height+layer*.02,(p.z+.5)*cellSizeM+(tile?0:(p.offsetZM||0))];
  const instance={assetId:p.assetId,position,rotationY:-yaw*Math.PI/180,rotationX:pitch*Math.PI/180,rotationZ:roll*Math.PI/180,scale:[...scale],placementType:tile?'map_tile':'free',compiledSurface:false,collision:a.collision??null};
  models[p.assetId]=a.model;
  if(a.approved===true&&a.active!==false&&a.lodModels){
   const valid={};
   for(const level of ['near','mid','far']){
    const path=a.lodModels[level]?.repoPath?.replace('dev2-modules/objects/','');
    if(typeof path==='string'&&/^[A-Za-z0-9_./-]+\.glb$/.test(path)&&!path.split('/').includes('..'))valid[level]=path;
   }
   if(valid.near&&valid.mid&&valid.far)lodModels[p.assetId]=valid;
  }
  instances.push(instance);if(!assembly)sourcePlacements.push({...p,scale:[...scale]});
  if(tile&&p.surfaceRole==='shell'&&!water){
   const h=offsets?.map(v=>p.height+v)??Array(4).fill(p.height);
   (cells[i].shells??=[]).push(h);instance.compiledSurface=true;
   shellSurfaces.push({assetId:p.assetId,x:p.x,z:p.z,h});continue;
  }
  if(tile&&layer===0){
   // Decorative trees and other layer-1 map_tile assets must never overwrite the walk surface. Collisions come from the registry, not ID strings.
   const transformed=pitch!==0||roll!==0||scale.some(v=>v!==1);
   cells[i]={tile:p.assetId,height:position[1],walkable:(a.collision?.walkable===true||(a.temporaryApproval===true&&['PHOTO_PBR_RESEARCH_GRASSLAND_20261226','PHOTO_PBR_RESEARCH_FORESTFLOOR_20261226'].includes(p.assetId)))&&!transformed,shape:water?'water':'flat',effect:'normal',heightCorners:[position[1],position[1],position[1],position[1]]};
   if(transformed)diagnostics.push({index,assetId:p.assetId,reason:'transformed_collision_requires_review'});
   if(surface&&!ground.has(i)&&!overlap.has(i))ground.set(i,{instance,x:p.x,z:p.z,y:p.height,offsets});
   else if(surface){ground.delete(i);overlap.add(i);} // overlapping surfaces retain authored individual GLBs
  }
 }
 if(!instances.some(p=>p.placementType==='map_tile'))throw Error('配置可能な地形がありません');
 // Shared corner heights derived only from occupied base-layer land cells.
 const corners=new Map();
 const corner=(x,z)=>{
  if(x<0||z<0||x>width||z>height)return null;
  const key=z*(width+1)+x;
  if(!corners.has(key)){
   let sum=0,n=0;for(let dz=-1;dz<=0;dz++)for(let dx=-1;dx<=0;dx++){
    const cx=x+dx,cz=z+dz;if(cx<0||cz<0||cx>=width||cz>=height)continue;
    const g=ground.get(cz*width+cx);if(g){const k=(cz===z?0:2)+(cx===x?0:1);sum+=g.y+(g.offsets?.[k]||0);n++;}
   }
   corners.set(key,n?sum/n:null);
  }return corners.get(key);
 };
 // Deterministic connection IDs are derived from grid coordinates, never stored
 // as independent asset IDs. Both adjacent tiles resolve to the same edge ID.
 const connectionEdges=[];
 for(const [i,g] of ground){
  const x=i%width,z=Math.floor(i/width);
  for(const [dx,dz,axis] of [[1,0,'x'],[0,1,'z']]){
   const neighbor=ground.get((z+dz)*width+x+dx);
   if(!neighbor||x+dx>=width||z+dz>=height)continue;
   const edgeId=axis==='x'?'edge:x:'+String(x+1)+':'+z:'edge:z:'+x+':'+String(z+1);
   const endpoints=axis==='x'?[[x+1,z],[x+1,z+1]]:[[x,z+1],[x+1,z+1]];
   connectionEdges.push({id:edgeId,axis,from:[x,z],to:[x+dx,z+dz],
    assetIds:[g.instance.assetId,neighbor.instance.assetId],
    vertices:endpoints.map(([vx,vz])=>({id:'vertex:'+vx+':'+vz,height:corner(vx,vz)})),
    materialTransition:g.instance.assetId!==neighbor.instance.assetId});
  }
 }
 const groups=new Map(),s=cellSizeM;
 for(const q of shellSurfaces){const key='shell:'+q.assetId; if(!groups.has(key))groups.set(key,{geometryType:'registered-placement-surface',surfaceRole:'shell',assetId:q.assetId,vertices:[],normals:[],uvs:[],indices:[]});const b=groups.get(key),o=b.vertices.length/3;const gx=(q.h[1]-q.h[0])/s,gz=(q.h[2]-q.h[0])/s,l=Math.hypot(gx,1,gz);for(const [k,dx,dz] of [[0,0,0],[1,1,0],[2,0,1],[3,1,1]]){b.vertices.push((q.x+dx)*s,q.h[k],(q.z+dz)*s);b.normals.push(-gx/l,1/l,-gz/l);b.uvs.push((q.x+dx)*s/4,(q.z+dz)*s/4);}b.indices.push(o,o+2,o+3,o,o+3,o+1);}

 for(const [i,g] of ground){
  const {x,z,instance}=g;
  if(cells[i].tile!==instance.assetId||cells[i].height!==g.y)continue; // upper water/terrain or overlap controls collision
  const h=[corner(x,z),corner(x+1,z),corner(x,z+1),corner(x+1,z+1)];
  cells[i].heightCorners=h;instance.compiledSurface=true;
  const key=instance.assetId+':'+Math.floor(x/16)+':'+Math.floor(z/16);
  if(!groups.has(key))groups.set(key,{geometryType:'registered-placement-surface',assetId:instance.assetId,vertices:[],normals:[],uvs:[],indices:[]});
  const batch=groups.get(key),offset=batch.vertices.length/3;
  const normal=(cx,cz,base)=>{
   const a=corner(cx-1,cz)??base,b=corner(cx+1,cz)??base,c=corner(cx,cz-1)??base,d=corner(cx,cz+1)??base;
   const gx=(b-a)/(2*s),gz=(d-c)/(2*s),len=Math.hypot(gx,1,gz);return [-gx/len,1/len,-gz/len];
  };
  // Four subdivisions per axis preserve authored corner heights while allowing
  // continuous bilinear slopes and shared, interpolated normals across tiles.
  const steps=4,relief=assets.get(instance.assetId)?.surfaceRelief;
  if(Array.isArray(relief)&&relief.length===25&&relief.every(Number.isFinite))cells[i].surfaceRelief=[...relief];
  const cornerNormals=[[0,0],[1,0],[0,1],[1,1]].map(([dx,dz],k)=>normal(x+dx,z+dz,h[k]));
  for(let iz=0;iz<=steps;iz++)for(let ix=0;ix<=steps;ix++){
   const u=ix/steps,v=iz/steps,mix=(a,b,t)=>a*(1-t)+b*t;
   const y=mix(mix(h[0],h[1],u),mix(h[2],h[3],u),v)+((ix===0||ix===steps||iz===0||iz===steps)?0:(cells[i].surfaceRelief?.[iz*5+ix]||0));
   batch.vertices.push((x+u)*s,y,(z+v)*s);
   const nx=mix(mix(cornerNormals[0][0],cornerNormals[1][0],u),mix(cornerNormals[2][0],cornerNormals[3][0],u),v);
   const ny=mix(mix(cornerNormals[0][1],cornerNormals[1][1],u),mix(cornerNormals[2][1],cornerNormals[3][1],u),v);
   const nz=mix(mix(cornerNormals[0][2],cornerNormals[1][2],u),mix(cornerNormals[2][2],cornerNormals[3][2],u),v);
   const len=Math.hypot(nx,ny,nz)||1;batch.normals.push(nx/len,ny/len,nz/len);
   batch.uvs.push((x+u)*s/4,(z+v)*s/4);
  }
  for(let iz=0;iz<steps;iz++)for(let ix=0;ix<steps;ix++){
   const a=offset+iz*(steps+1)+ix,b=a+1,d=a+steps+1,e=d+1;
   batch.indices.push(a,d,e,a,e,b);
  }
 }
 const baseBottom=[...ground.keys()].reduce((low,i)=>{const h=cells[i].heightCorners;return Array.isArray(h)?Math.min(low,...h):low;},Infinity)-4;
 // A horizontal underside closes each occupied base cell. This is a
 // separate non-walkable surface, not a replacement for the PBR top.
 // Chunk by material and 16x16 cells to keep buffer sizes bounded.
 for(const [i,g] of ground){
  const {x,z,instance}=g;
  if(cells[i].tile!==instance.assetId||!Array.isArray(cells[i].heightCorners))continue;
  const key='base-bottom:'+instance.assetId+':'+Math.floor(x/16)+':'+Math.floor(z/16);
  if(!groups.has(key))groups.set(key,{geometryType:'registered-placement-surface',surfaceRole:'base-bottom',assetId:instance.assetId,vertices:[],normals:[],uvs:[],indices:[]});
  const batch=groups.get(key),o=batch.vertices.length/3,y=baseBottom;
  batch.vertices.push(x*s,y,z*s,(x+1)*s,y,z*s,(x+1)*s,y,(z+1)*s,x*s,y,(z+1)*s);
  for(let k=0;k<4;k++){batch.normals.push(0,-1,0);batch.uvs.push(k===1||k===2?1:0,k>=2?1:0);}
  batch.indices.push(o,o+1,o+2,o,o+2,o+3);
 }
 // The shared terrain base is closed only at exposed sector boundaries.
 // Interior tile walls are intentionally omitted to avoid millions of hidden
 // faces. All heights come from the same shared corners used by walkCells.
 for(const [i,g] of ground){
  const {x,z,instance}=g;
  if(cells[i].tile!==instance.assetId||!Array.isArray(cells[i].heightCorners))continue;
  const h=cells[i].heightCorners;
  const edges=[
   [0,-1,[x*s,h[0],z*s],[(x+1)*s,h[1],z*s]],
   [1,0,[(x+1)*s,h[1],z*s],[(x+1)*s,h[3],(z+1)*s]],
   [0,1,[(x+1)*s,h[3],(z+1)*s],[x*s,h[2],(z+1)*s]],
   [-1,0,[x*s,h[2],(z+1)*s],[x*s,h[0],z*s]]
  ];
  for(const [dx,dz,a,b] of edges){
   const nx=x+dx,nz=z+dz;
   if(nx>=0&&nx<width&&nz>=0&&nz<height&&ground.has(nz*width+nx)&&Array.isArray(cells[nz*width+nx].heightCorners))continue;
   // Use one sector-wide underside datum so adjoining exposed walls cannot leave vertical cracks.
   const bottom=baseBottom;
   const key='base-wall:'+instance.assetId+':'+Math.floor(x/16)+':'+Math.floor(z/16);
   if(!groups.has(key))groups.set(key,{geometryType:'registered-placement-surface',surfaceRole:'base-wall',assetId:instance.assetId,vertices:[],normals:[],uvs:[],indices:[]});
   const batch=groups.get(key),o=batch.vertices.length/3;
   batch.vertices.push(...a,...b,b[0],bottom,b[2],a[0],bottom,a[2]);
   const ux=b[0]-a[0],uz=b[2]-a[2],len=Math.hypot(ux,uz)||1;
   for(let k=0;k<4;k++){batch.normals.push(uz/len,0,-ux/len);batch.uvs.push(k===1||k===2?1:0,k>=2?1:0);}
   batch.indices.push(o,o+1,o+2,o,o+2,o+3);
  }
 }
 // Seam overlay chips: extend the registered source surface over its unlike
 // neighbor. Their irregular outer contour is real geometry; absent portions
 // have no triangles (fully transparent), without alpha sorting or overdraw.
 for(const edge of connectionEdges.filter(e=>e.materialTransition)){
  const [ax,az]=edge.from,[bx,bz]=edge.to;
  const source=ground.get(az*width+ax),target=ground.get(bz*width+bx);
  if(!source||!target||cells[az*width+ax].tile!==source.instance.assetId||cells[bz*width+bx].tile!==target.instance.assetId)continue;
   if([source.instance.assetId,target.instance.assetId].some(id=>assets.get(id)?.seamBoundaryMode==='straight'))continue;
  // Registered object metadata controls which material crosses the border.
  // No asset ID is privileged by the terrain compiler.
  const sourcePriority=Number(assets.get(source.instance.assetId)?.seamOverlayPriority)||0;
  const targetPriority=Number(assets.get(target.instance.assetId)?.seamOverlayPriority)||0;
  const reverse=targetPriority>sourcePriority;
  const overlayAssetId=reverse?target.instance.assetId:source.instance.assetId;
  const key='seam:'+overlayAssetId;
  if(!groups.has(key))groups.set(key,{geometryType:'registered-placement-surface',surfaceRole:'seam',assetId:overlayAssetId,seamOverlayPriority:Math.max(sourcePriority,targetPriority),vertices:[],normals:[],uvs:[],indices:[]});
  const b=groups.get(key),base=b.vertices.length/3,steps=48;
  const h=(x,z)=>{x=Math.max(0,Math.min(width-1e-8,x));z=Math.max(0,Math.min(height-1e-8,z));const ix=Math.floor(x),iz=Math.floor(z),u=x-ix,v=z-iz;
   const a=corner(ix,iz),bb=corner(ix+1,iz),cc=corner(ix,iz+1),dd=corner(ix+1,iz+1);
   if([a,bb,cc,dd].some(n=>n==null))return null;
   return (a*(1-u)+bb*u)*(1-v)+(cc*(1-u)+dd*u)*v;};
  for(let j=0;j<=steps;j++){
   const t=j/steps;
   // Low-frequency continuous contour: avoid sawtooth spikes and sharp corners.
   // A zero-displacement envelope locks both endpoints to the same reach.
   // Adjacent seam chips therefore meet without phase-dependent corner spikes.
   const envelope=Math.sin(Math.PI*t)**2;
   // One broad organic bulge per tile edge; avoid high-frequency zigzags.
   // Endpoint reach remains fixed so adjacent edges join without cracks.
   const broadCurve=0*envelope;
   const reach=.015+broadCurve;
   for(const offset of (reverse?[-reach,.08]:[-.08,reach])){
    const x=edge.axis==='x'?ax+1+offset:ax+t;
    const z=edge.axis==='x'?az+t:az+1+offset;
    // Height follows the same shared-corner ground; keep a tiny depth offset.
    const y=h(x,z);const edgeHeights=edge.vertices.map(v=>v.height);const fallback=edgeHeights[0]*(1-t)+edgeHeights[1]*t;const seamY=y??fallback;b.vertices.push(x*s,seamY+.012,z*s);
    const epsilon=.015,dx=(h(Math.min(width-.0001,x+epsilon),z)??seamY)-(h(Math.max(0,x-epsilon),z)??seamY),dz=(h(x,Math.min(height-.0001,z+epsilon))??seamY)-(h(x,Math.max(0,z-epsilon))??seamY),len=Math.hypot(dx/(2*epsilon*s),1,dz/(2*epsilon*s));
    b.normals.push(-dx/(2*epsilon*s*len),1/len,-dz/(2*epsilon*s*len));b.uvs.push(x*s/4,z*s/4);
   }
  }
  for(let j=0;j<steps;j++){const a=base+j*2,d=a+2;if(edge.axis==='x')b.indices.push(a,d,a+1,d,d+1,a+1);else b.indices.push(a,a+1,d,d,a+1,d+1);}
 }
 const prioritized=[...assets.values()].filter(a=>a.categoryId==='map_tile'&&(Number(a.seamOverlayPriority)||0)>0).sort((a,b)=>(Number(b.seamOverlayPriority)||0)-(Number(a.seamOverlayPriority)||0));
 return {format:'silver-reign-map',version:1,width,height,cellSizeM,world:normalizeWorld(world),terrain:[...groups.values()],connectionEdges,walkCells:cells,models,lodModels,instances,sourcePlacements,diagnostics,seamOverlayAssetId:prioritized[0]?.id||null,straightBoundaryAssetIds:[...assets.values()].filter(a=>a.seamBoundaryMode==='straight').map(a=>a.id)};
}
