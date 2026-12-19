import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {createSpiralStairPlan} from './spiral-staircase.js';
import {roofAccessPlan} from './building-floor-navigation.js?v=7.7.3';
import {resolveBuildingEntryDoor} from './building-entry-locks.js';
import {createCastleUpperRoomPlan} from './castle-upper-rooms.js?v=arena758';
import {createRoomItemPlan} from './room-item-registry.js';
import {tileCanvas} from './shared-stage-assets.js?v=arena744';
import {buildingDetailStage} from './nonhuman-model-quality.js';
// A town may contain hundreds of houses. Identical stairs share two baked meshes.
const SPIRAL_GEOMETRY_CACHE=new Map();

/** Physical floor/entrance/stair BOM shared by tactical catalogue and previews. */
export function createCatalogBuildingStructure(building,{cellSize=2.2}={}){
 const id=building.id;
 const isCastle=id==='castle_001';
 const isHut=id==='stone_hut_001';
 const isManor=id.startsWith('manor_');
 const floorCount=isCastle?3:2;
 const heightCells=isCastle?18:isHut?5:isManor?
  (id==='manor_merchant_001'?7:id==='manor_garden_001'?8:7.5):id==='church_001'?7:5.5;
 const floorHeight=heightCells/floorCount*cellSize;
 const width=building.widthCells*cellSize,depth=building.depthCells*cellSize;
 const outerRadius=Math.min((isCastle?5:isHut?2.2:isManor?2:1.6)*cellSize,(Math.min(width,depth)-2*cellSize)/3);
 const innerRadius=outerRadius*.24;
 const stair={type:'spiral',x:(isCastle?0.19:isHut?0.20:0.25)*width,z:-depth*.16,
  innerRadius,outerRadius,steps:Math.ceil(floorHeight/.24),turns:.75,rise:floorHeight,startAngle:Math.PI/2,clockwise:true};
 const stairs=createSpiralStairPlan(stair,{floors:floorCount,floorY:0});
 const floors=Array.from({length:floorCount},(_,i)=>({
  index:i+1,baseY:i*floorHeight,height:floorHeight,
  footprint:{width,depth},stairOpening:i>0?{...stairs.opening}:null
 }));
 return {id,kind:'building',cellSize,floors,stair:stairs,
  entrance:{side:'south',floor:1,door:resolveBuildingEntryDoor(building)},
  collision:{walls:true,stairs:true,door:true},
  material:isCastle||isHut||isManor?'stone':'wood'};
}

/** Turn reusable step data into 3D wedges, centre post and outer handrail. */
export function renderSpiralStairBOM(THREE,parent,structure,{mergeGeometries=null,material=null}={}){
 const plan=structure?.stair??structure;
 if(plan?.type!=='spiral')throw Error('A spiral stair BOM is required');
 const group=new THREE.Group();group.name='spiral_staircase';parent.add(group);
 const s=plan.stair;
 const treadMaterial=material??new THREE.MeshStandardMaterial({color:0x8b7966,roughness:.8});if(structure.cellSize<=1.05&&typeof document!=='undefined'&&!material){const canvas=tileCanvas('wood','summer',512,4),texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;texture.wrapS=texture.wrapT=THREE.RepeatWrapping;treadMaterial.map=texture;treadMaterial.bumpMap=texture;treadMaterial.bumpScale=.023;treadMaterial.color.set(0xd1b99b)}
 const metal=new THREE.MeshStandardMaterial({color:0x4b4340,metalness:.55,roughness:.46});
 const geometries=[];
 const rails=[];
 const cacheKey=mergeGeometries?JSON.stringify([s.x,s.z,s.innerRadius,s.outerRadius,s.steps,s.turns,s.rise,s.startAngle,s.clockwise,plan.floors]):null;
 const cached=cacheKey?SPIRAL_GEOMETRY_CACHE.get(cacheKey):null;
 const treadThickness=Math.min(.36,s.rise/s.steps*1.02);
 if(!cached)for(const flight of plan.flights)for(const step of flight.steps){
  const sweep=step.endAngle-step.startAngle;
  const shape=new THREE.Shape();
  const point=(r,t)=>[r*Math.cos(t),r*Math.sin(t)];
  shape.moveTo(...point(s.outerRadius,step.startAngle));
  for(let j=1;j<=5;j++)shape.lineTo(...point(s.outerRadius,step.startAngle+sweep*j/5));
  shape.lineTo(...point(s.innerRadius,step.endAngle));
  for(let j=4;j>=0;j--)shape.lineTo(...point(s.innerRadius,step.startAngle+sweep*j/5));
  shape.closePath();
  const geometry=new THREE.ExtrudeGeometry(shape,{depth:treadThickness,bevelEnabled:true,bevelSize:.012,bevelThickness:.008,bevelSegments:1,curveSegments:5});
  geometry.rotateX(Math.PI/2);
  geometry.translate(s.x,step.top+(flight.fromFloor-1)*s.rise-.008,s.z);
  geometries.push(geometry);
  if(step.index%2===0){
   const a=step.middleAngle;
   const x=s.x+s.outerRadius*Math.cos(a),z=s.z+s.outerRadius*Math.sin(a);
   const post=new THREE.CylinderGeometry(.05,.06,.85,6);
   post.translate(x,step.top+(flight.fromFloor-1)*s.rise+.38,z);rails.push(post);
  }
 }
 const attach=(geos,mat,name,shared)=>{
  if(shared){const mesh=new THREE.Mesh(shared,mat);mesh.name=name;mesh.castShadow=true;mesh.receiveShadow=true;mesh.userData.sharedGeometry=true;group.add(mesh);return shared;}
  if(!geos.length)return null;
  const merged=mergeGeometries?.(geos,false);
  if(merged){geos.forEach(g=>g.dispose());const mesh=new THREE.Mesh(merged,mat);mesh.name=name;mesh.castShadow=true;mesh.receiveShadow=true;mesh.userData.sharedGeometry=Boolean(cacheKey);group.add(mesh);return merged;}
  geos.forEach((geo,i)=>{const mesh=new THREE.Mesh(geo,mat);mesh.name=name+':'+i;mesh.castShadow=true;mesh.receiveShadow=true;group.add(mesh);});
  return null;
 };
 const treads=attach(geometries,treadMaterial,'spiral_treads',cached?.treads);
 const balusters=attach(rails,metal,'spiral_balusters',cached?.balusters);
 if(cacheKey&&!cached&&treads&&balusters)SPIRAL_GEOMETRY_CACHE.set(cacheKey,{treads,balusters});
 const pole=new THREE.Mesh(new THREE.CylinderGeometry(s.innerRadius*1.01,s.innerRadius*1.01,s.rise*(plan.floors-1)+.8,12),metal);
 pole.name='spiral_center_post';pole.position.set(s.x,s.rise*(plan.floors-1)/2,s.z);pole.castShadow=true;group.add(pole);
 if(structure.cellSize<=1.05){const railPieces=[];for(const flight of plan.flights){const points=flight.steps.map(step=>new THREE.Vector3(s.x+s.outerRadius*Math.cos(step.middleAngle),step.top+(flight.fromFloor-1)*s.rise+.84,s.z+s.outerRadius*Math.sin(step.middleAngle)));if(points.length>2)railPieces.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points),Math.max(24,points.length*2),.045,8,false))}if(railPieces.length){const joined=mergeGeometries?.(railPieces,false);if(joined){railPieces.forEach(g=>g.dispose());const rail=new THREE.Mesh(joined,metal);rail.name='spiral_continuous_handrail';rail.castShadow=true;group.add(rail)}else for(const g of railPieces)group.add(new THREE.Mesh(g,metal))}}group.userData.stairBOM=plan;
 return group;
}

/** Renderable architectural BOM for inhabited upper floors. Furniture is
 * deliberately located away from the spiral opening; the floor is walkable.
 * All box primitives are batched by surface rather than left as separate
 * hundreds of draw calls on a town of repeated houses.
 */
export function createUpperFloorDecorationPlan(structure){
 const id=structure.id,castle=id==='castle_001',church=id==='church_001';
 const inn=id==='inn_001',manor=id.startsWith('manor_');
 const hut=id==='stone_hut_001';
 const theme=castle?'royal':church?'sanctuary':inn?'guest':manor?'estate':hut?'loft':'home';
 const s=structure.stair.stair,plans=[];
 const detailStage=buildingDetailStage();
 const castleUpperRooms=castle?createCastleUpperRoomPlan(structure):[];
 const lootPlan=createRoomItemPlan(structure,castleUpperRooms);
 for(const floor of (castle?structure.floors:structure.floors.slice(1))){
  const {width:w,depth:d}=floor.footprint,y=floor.baseY;
  const parts=[];
  const add=(name,material,width,height,depth,x,cy,z)=>parts.push({name,material,width,height,depth,x,y:cy,z});
  const clear=(x,z,ww,dd)=>Math.abs(x)+ww/2<w/2-.5&&Math.abs(z)+dd/2<d/2-.5&&
   Math.hypot(x-s.x,z-s.z)>s.outerRadius+Math.hypot(ww,dd)*.5+1;
  const place=(name,material,ww,hh,dd,x,cy,z)=>{if(clear(x,z,ww,dd))add(name,material,ww,hh,dd,x,cy,z)};
  const scale=structure.cellSize<=1.05?.68:Math.max(.75,Math.min(1.45,Math.min(w,d)/23));
  const bench=(x,z)=>{
   const t=scale;if(!clear(x,z,2.25*t,.8*t))return;
   place('bench_seat','wood',2.25*t,.19*t,.67*t,x,y+.65*t,z);
   for(const sx of [-.75,.75])place('bench_leg','timber',.18*t,.64*t,.18*t,x+sx*t,y+.30*t,z);
   place('bench_back','wood',2.24*t,.79*t,.16*t,x,y+1.0*t,z-.32*t);
   if(detailStage>=6)for(const side of [-1,1])
    place('bench_carved_arm','wood',.18*t,.19*t,.62*t,x+side*1.04*t,y+.88*t,z);
  };
  const table=(x,z)=>{
   const t=scale;if(!clear(x,z,2.8*t,1.6*t))return;
   place('table_top','wood',2.8*t,.19*t,1.6*t,x,y+1.17*t,z);
   for(const sx of [-1,1])for(const sz of [-1,1])
    place('table_leg','timber',.2*t,1.14*t,.2*t,x+sx*1.06*t,y+.55*t,z+sz*.53*t);
   place('table_inlay','metal',1.85*t,.035*t,.9*t,x,y+1.29*t,z);
   if(detailStage>=1)
    place('table_carved_apron','timber',2.30*t,.15*t,1.27*t,x,y+.98*t,z);
  };
  const shelf=(x,z)=>{
   const t=scale;
   for(const level of [0,.9,1.8])place('shelf','wood',2.35*t,.18*t,.62*t,x,y+(.38+level)*t,z);
   for(const side of [-1,1])place('shelf_post','timber',.16*t,2.45*t,.63*t,x+side*1.1*t,y+1.3*t,z);
   for(let n=0;n<7;n++){
    const px=x+(n-3)*.28*t;
    place('book','textile',.12*t,.46*t,.42*t,px,y+1.15*t,z);
    if(detailStage>=3)place('book_gold_spine','gold',.135*t,.035*t,.45*t,px,y+1.31*t,z);
   }
  };
  const bed=(x,z)=>{
   const t=scale;
   place('bed_frame','timber',2.4*t,.35*t,3.1*t,x,y+.39*t,z);
   place('mattress','linen',2.1*t,.22*t,2.85*t,x,y+.64*t,z);
   place('pillow','linen',1.65*t,.23*t,.47*t,x,y+.81*t,z-1.06*t);
   place('blanket','textile',2.18*t,.08*t,1.55*t,x,y+.80*t,z+.52*t);
   place('headboard','wood',2.5*t,1.48*t,.24*t,x,y+.97*t,z-1.57*t);
   if(detailStage>=2)
    place('bed_carved_footboard','wood',2.48*t,.66*t,.16*t,x,y+.77*t,z+1.48*t);
  };
  const lantern=(x,z)=>{
   const t=scale;
   place('lamp_pedestal','metal',.19*t,1.25*t,.19*t,x,y+.68*t,z);
   place('lamp_glass','glow',.34*t,.58*t,.34*t,x,y+1.62*t,z);
   place('lamp_cap','metal',.53*t,.13*t,.53*t,x,y+1.98*t,z);
   if(detailStage>=4)for(const side of [-1,1])
    place('lamp_glass_brace','gold',.055*t,.66*t,.075*t,x+side*.16*t,y+1.64*t,z);
  };
  // Stairwell rim receives masonry balustrades on three sides. Leave the
  // south landing free; characters can approach the next spiral flight.
  const r=s.outerRadius+1.7,railY=y+.85;
  // Only the outside of the opening is guarded. The west side contains the
  // spiral's arrival and departure landing; enclosing it would trap soldiers.
  add('stair_guardrail','metal',.15,.15,r*1.66,s.x+r,railY+.35,s.z-.4);
  for(let n=-3;n<=3;n++)add('stair_baluster','metal',.13,1.03,.13,s.x+r,y+.5,s.z+n*r*.25);
  add('stair_guardrail','metal',r*2.1,.15,.15,s.x,railY+.35,s.z-r);
  if(detailStage>=5)
   for(let n=-3;n<=3;n++)add('stair_carved_post_cap','gold',.19,.10,.19,
     s.x+r,y+1.06,s.z+n*r*.25);
  // Exposed beams and trim add depth to upper-floor ceilings without sealing
  // the actual stair opening or inventing a fourth floor.
  for(const off of [-2.8,2.8]){
   const xx=s.x-r-2.8+off;
   if(Math.abs(xx)<w/2-1)add('ceiling_beam','timber',.29,.32,Math.min(d*.56,13),xx,y+floor.height*.83,s.z);
  }
  const leftX=-w*.27,farZ=-d*.25,nearZ=d*.22;
  // Every floor gets a lived-in perimeter with repeatable furnishing motifs.
  table(leftX,farZ);bench(leftX,nearZ);shelf(-w*.30,-d*.36);
  lantern(s.x-r-3.2,s.z+r+3.2);
  lantern(-w*.32,d*.34);
  if(theme==='royal'){
   for(const n of [-1,0,1]){
    const x=s.x-r-8-n*4,z=s.z+(n+1)*4.3;
    table(x,z);bench(x,z+2.5);
    place('royal_carpet','textile',2.5*scale,.055,3.6*scale,x,y+.16,z);
   }
   for(const n of [-1,1]){
    const x=s.x-r-8+n*5,z=s.z-r-6;
    add('castle_banner','textile',2.2*scale,3.1*scale,.10,x,y+floor.height*.6,z);
    add('banner_trim','gold',2.3*scale,.20,.17,x,y+floor.height*.85,z);
   }
   // Third storey is a command/throne chamber; second storey a guard gallery.
   if(floor.index===3){
    place('throne','gold',2.6*scale,2.8*scale,.75*scale,s.x-r-8,y+1.55*scale,s.z-r-10);
    place('throne_cushion','textile',2.1*scale,.36*scale,1.4*scale,s.x-r-8,y+.78*scale,s.z-r-9.7);
   }else for(const n of [-1,1])
    place('weapon_rack','metal',.36*scale,2.6*scale,2.5*scale,s.x-r-8+n*5,y+1.4*scale,s.z+r+5);
  }else if(theme==='sanctuary'){
   place('choir_rail','gold',5*scale,.9*scale,.18*scale,leftX,y+.65*scale,nearZ);
   for(const n of [-1,0,1])bench(leftX+n*2.3*scale,nearZ-2.1*scale);
   place('altar','stone',3.1*scale,1.5*scale,1.35*scale,-w*.27,y+.87*scale,farZ+3);
  }else if(theme==='guest'||theme==='estate'){
   bed(leftX,nearZ-2.6*scale);bed(-w*.19,farZ+2.5*scale);
   place('rug','textile',3*scale,.06,2*scale,leftX,y+.17,nearZ);
  }else{
   bed(leftX,nearZ-2.3*scale);
   place('woven_rug','textile',3.4*scale,.055,2*scale,leftX,y+.18,farZ+3);
   shelf(-w*.23,d*.32);
  }
  const architecture=castleUpperRooms.find(item=>item.floor===floor.index);
  if(architecture)parts.push(...architecture.parts);
  const loot=lootPlan.find(item=>item.floor===floor.index);
  if(loot){
   const {x,z}=loot;
   // The chest is an actual visible world item. Collected chests can be
   // hidden independently without rebuilding the batched furniture geometry.
   parts.push({name:'loot_marker',material:'gold',width:.08,height:.08,depth:.08,x,y:y-.2,z});
  }
  plans.push({floor:floor.index,theme,parts,rooms:architecture?.rooms??[]});
 }
 return plans;
}

/** Each authored room receives a pickup; one main room is used for ordinary
 * houses. Catalog IDs stay stable while the instance registry owns collected
 * state, so 50 houses using one shared mesh never share one inventory record.
 */
export function createUpperFloorLootPlan(structure){
 const plans=structure.id==='castle_001'?createCastleUpperRoomPlan(structure):[];
 return createRoomItemPlan(structure,plans);
}

// The action-stage collision index consumes the identical rendered furniture BOM.
export function createInteriorCollisionIndex(structure){
 const size=2,levels=new Map(),plans=createUpperFloorDecorationPlan(structure),loots=createUpperFloorLootPlan(structure);
 const add=(floor,p)=>{if(!levels.has(floor))levels.set(floor,new Map());const cells=levels.get(floor),x0=p.x-p.width/2,x1=p.x+p.width/2,z0=p.z-p.depth/2,z1=p.z+p.depth/2;for(let z=Math.floor(z0/size);z<=Math.floor(z1/size);z++)for(let x=Math.floor(x0/size);x<=Math.floor(x1/size);x++){const k=x+','+z;if(!cells.has(k))cells.set(k,[]);cells.get(k).push(p)}};
 for(const plan of plans)for(const p of plan.parts){const base=structure.floors[plan.floor-1].baseY,low=p.y-p.height/2,high=p.y+p.height/2;if(high<base+.22||low>base+2.6||/rug|carpet|runner|loot_marker|banner|tapestry|flame|crystal/.test(p.name))continue;add(plan.floor,p)}
 for(const loot of loots)add(loot.floor,{name:'chest',x:loot.x,y:loot.y+.39,z:loot.z,width:.96,height:.76,depth:.74});
 const w=structure.floors[0].footprint.width,d=structure.floors[0].footprint.depth,castle=structure.id==='castle_001',church=structure.id==='church_001',s=structure.cellSize;
 for(let n=0;n<(castle?5:3);n++)add(1,{name:'ground_table',x:(n-(castle?2:1))*w*.17,z:-d*.19,y:.48*s,width:1.8*s,height:.96*s,depth:1.2*s});
 if(church){for(let n=0;n<4;n++)add(1,{name:'pew',x:0,z:-d*.28+n*1.6*s,y:.60*s,width:w*.6,height:1.2*s,depth:.85*s});add(1,{name:'altar',x:0,z:-d*.43,y:1.1*s,width:2.4*s,height:2.2*s,depth:1.5*s})}
 if(structure.id==='weapon_shop_001'){for(const sign of [-1,1])add(1,{name:'weapon_display',x:sign*w*.31,z:-d*.30,y:1.15*s,width:2.6*s,height:2.3*s,depth:.85*s});add(1,{name:'anvil',x:-w*.28,z:d*.12,y:.65*s,width:1.7*s,height:1.3*s,depth:1.7*s})}
 if(castle)for(const sx of [-1,1])for(const sz of [-1,1])for(let floor=1;floor<=structure.floors.length;floor++)add(floor,{name:'corner_tower',shape:'cylinder',x:sx*(w/2-3*s),z:sz*(d/2-3*s),y:structure.floors[floor-1].baseY+2,width:7.4*s,height:4,depth:7.4*s});
 const stair=structure.stair.stair;for(const floor of structure.floors)add(floor.index,{name:'stair_pole',shape:'cylinder',x:stair.x,z:stair.z,y:floor.baseY+floor.height/2,width:stair.innerRadius*2,height:floor.height,depth:stair.innerRadius*2});
 return {levels,blocked(floor,x,z,bottom,top,r=.28){const cells=levels.get(floor);if(!cells)return false;for(let iz=Math.floor((z-r)/size);iz<=Math.floor((z+r)/size);iz++)for(let ix=Math.floor((x-r)/size);ix<=Math.floor((x+r)/size);ix++)for(const p of cells.get(ix+','+iz)||[]){if(p.y+p.height/2<=bottom||p.y-p.height/2>=top)continue;const dx=Math.abs(x-p.x),dz=Math.abs(z-p.z);if(p.shape==='cylinder'?Math.hypot(dx,dz)<Math.max(p.width,p.depth)/2+r:Math.hypot(Math.max(0,dx-p.width/2),Math.max(0,dz-p.depth/2))<r)return true}return false},parts(floor){return [...new Set([...(levels.get(floor)?.values()||[])].flat())]}};
}
function renderUpperFloorDecorations(THREE,root,structure,{mergeGeometries=null}={}){
 const group=new THREE.Group();group.name='interior_upper_floor_furnishings';group.visible=false;root.add(group);
 const groundGroup=new THREE.Group();groundGroup.name='interior_ground_floor_furnishings';groundGroup.visible=false;root.add(groundGroup);
 const palette={
  timber:[0x4b3429,.89],wood:[0x946f4d,.84],stone:[0x938e83,.95],
  metal:[0x565c64,.48],gold:[0xc29c53,.44],textile:[0x743f4b,.98],
  linen:[0xe0c9a7,.95],glow:[0xffd597,.24],
  plaster:[0xb6a998,.90],marble:[0xf3e4c9,.38],royalVelvet:[0x6e1335,.80]
 };
 const materials=Object.fromEntries(Object.entries(palette).map(([key,[color,roughness]])=>
  [key,new THREE.MeshStandardMaterial({color,roughness,metalness:key==='metal'?.46:key==='gold'?.36:0,
   emissive:key==='glow'?0xffa740:0x000000,emissiveIntensity:key==='glow'?.7:0})]));
 if(structure.cellSize<=1.05&&typeof document!=='undefined'){const textures=new Map();for(const [key,mat] of Object.entries(materials)){const type=['wood','timber'].includes(key)?'wood':['stone','marble','plaster'].includes(key)?'stone':['textile','linen','royalVelvet'].includes(key)?'fabric':null;if(!type)continue;if(!textures.has(type)){const N=512,base=tileCanvas(type==='fabric'?'wood':type,'summer',N),surface=document.createElement('canvas');surface.width=surface.height=N;const ctx=surface.getContext('2d'),src=base.getContext('2d').getImageData(0,0,N,N),img=ctx.createImageData(N,N);for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=(y*N+x)*4,grain=((Math.imul(x+3,73856093)^Math.imul(y+7,19349663))>>>0)%31-15,lum=src.data[i]*.21+src.data[i+1]*.72+src.data[i+2]*.07,relief=type==='fabric'?128+20*Math.sin(x*1.57)*Math.sin(y*1.57)+grain:128+(lum-128)*.6+grain*.45;img.data[i]=Math.max(0,Math.min(255,relief));img.data[i+1]=Math.max(0,Math.min(255,(type==='wood'?188:type==='fabric'?239:222)+grain*.55));img.data[i+2]=img.data[i];img.data[i+3]=255;if(type==='fabric'){const v=195+grain+11*Math.sin(x*1.57)*Math.sin(y*1.57);src.data[i]=src.data[i+1]=src.data[i+2]=v}}ctx.putImageData(img,0,0);if(type==='fabric')base.getContext('2d').putImageData(src,0,0);const tex=new THREE.CanvasTexture(base),packed=new THREE.CanvasTexture(surface);tex.colorSpace=THREE.SRGBColorSpace;for(const t of [tex,packed]){t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=4}textures.set(type,{tex,packed});}const {tex,packed}=textures.get(type);mat.map=tex;mat.bumpMap=packed;mat.roughnessMap=packed;mat.roughness=1;mat.bumpScale=type==='stone'?.022:type==='wood'?.012:.005;mat.color.multiplyScalar(type==='fabric'?1.22:1.35)}
 // Reuse the already-published local photo atlas assets; no texture downloads
 // from third-party servers are required by this incremental release.
 const stone=textures.get('stone'),available=(document.querySelector('meta[name="arena-photo-ground"]')?.content||'').split(',');if(stone&&available.includes('cobblestone_floor_001')){const loader=new THREE.ImageLoader();for(const [ch,t] of [['color',stone.tex],['surface',stone.packed]])loader.load(new URL('assets/arena-ground/cobblestone_floor_001-'+ch+'.webp',document.baseURI).href,img=>{t.image=img;t.needsUpdate=true},undefined,()=>{});}
 }
 const plans=createUpperFloorDecorationPlan(structure);
 for(const plan of plans){
  const floor=new THREE.Group();floor.name='floor_'+plan.floor+'_details';floor.userData.partCount=plan.parts.length;
  (plan.floor===1?groundGroup:group).add(floor);
  const batches=new Map();
  for(const part of plan.parts){
   let geo;
   if(part.shape==='cylinder')geo=new THREE.CylinderGeometry(part.width*.5,part.depth*.5,part.height,structure.cellSize<=1.05?24:12);
   else if(part.shape==='cone')geo=new THREE.ConeGeometry(part.width*.5,part.height,12);
   else if(part.shape==='torus'){const tube=part.height*.5;geo=new THREE.TorusGeometry(Math.max(tube,part.width*.5-tube),tube,8,48);geo.rotateX(Math.PI/2);geo.scale(1,1,part.depth/part.width)}
   else if(part.shape==='crystal'){geo=new THREE.OctahedronGeometry(1);geo.scale(part.width*.5,part.height*.5,part.depth*.5)}
   else if(part.shape==='sphere'){
    geo=new THREE.SphereGeometry(part.width*.5,12,8);
    geo.scale(1,part.height/part.width,part.depth/part.width);
   }else if(structure.cellSize<=1.05&&/pillar|column/.test(part.name)&&part.width>=.32&&part.height>part.width*2){const r=part.width*.5,hh=part.height*.5;geo=new THREE.LatheGeometry([[-hh,r],[-hh+.08,r],[-hh+.12,r*.83],[hh-.14,r*.79],[hh-.10,r],[hh,r]].map(([y,x])=>new THREE.Vector2(x,y)),16);geo.scale(1,1,part.depth/part.width)}else if(structure.cellSize<=1.05&&/wood|timber/.test(part.material)&&/table|chair|bench|cabinet|shelf|bed|desk|rack/.test(part.name)){const radius=Math.min(.035,Math.min(part.width,part.height,part.depth)*.13);geo=new RoundedBoxGeometry(part.width,part.height,part.depth,2,radius)}else geo=new THREE.BoxGeometry(part.width,part.height,part.depth);
   if(structure.cellSize<=1.05){const uv=geo.getAttribute('uv'),pos=geo.getAttribute('position'),norm=geo.getAttribute('normal');if(uv&&pos&&norm&&['stone','marble','plaster','wood','timber'].includes(part.material)){for(let i=0;i<uv.count;i++){const ax=Math.abs(norm.getX(i)),ay=Math.abs(norm.getY(i));const vertical=/wood|timber/.test(part.material)&&part.height>Math.max(part.width,part.depth);const u=(ax>.7?pos.getZ(i)+part.z:pos.getX(i)+part.x)/1.1,v=(ay>.7?pos.getZ(i)+part.z:pos.getY(i)+part.y)/1.1;uv.setXY(i,vertical?v:u,vertical?u:v)}uv.needsUpdate=true}}geo.translate(part.x,part.y,part.z);if(structure.cellSize<=1.05&&geo.index){const non=geo.toNonIndexed();geo.dispose();geo=non;}
   if(!batches.has(part.material))batches.set(part.material,[]);
   batches.get(part.material).push(geo);
  }
  for(const [material,geometries] of batches){
   const merged=mergeGeometries?.(geometries,false);
   if(merged){geometries.forEach(g=>g.dispose());const mesh=new THREE.Mesh(merged,materials[material]);mesh.name='floor_'+plan.floor+'_'+material+'_furnishings';mesh.castShadow=true;mesh.receiveShadow=true;floor.add(mesh);}
   else for(const geo of geometries){const mesh=new THREE.Mesh(geo,materials[material]);mesh.castShadow=true;mesh.receiveShadow=true;floor.add(mesh)}
  }
 }
 const lootGroup=new THREE.Group();lootGroup.name='upper_floor_loot';group.add(lootGroup);
 const groundLoot=new THREE.Group();groundLoot.name='ground_floor_loot';groundGroup.add(groundLoot);
 // Every placed item has a physical openable treasure chest. Reuse all
 // geometries and materials, keeping rendering inexpensive on mobile GPUs.
 const chestWood=new THREE.MeshStandardMaterial({color:0x6f472d,roughness:.86});
 const chestMetal=new THREE.MeshStandardMaterial({color:0xb69857,metalness:.7,roughness:.37});if(materials.wood.map){chestWood.map=materials.wood.map;chestWood.bumpMap=materials.wood.bumpMap;chestWood.bumpScale=.012;chestWood.roughnessMap=materials.wood.roughnessMap;chestWood.color.setHex(0xc09a75)}
 const bodyGeometry=new THREE.BoxGeometry(.92,.48,.70);
 const lidGeometry=new THREE.BoxGeometry(.96,.18,.74);
 const lockGeometry=new THREE.BoxGeometry(.17,.24,.065),bandBody=new THREE.BoxGeometry(.065,.50,.72),bandLid=new THREE.BoxGeometry(.065,.19,.76),studGeometry=new THREE.SphereGeometry(.022,8,5);
 const loots=createRoomItemPlan(structure,structure.id==='castle_001'?createCastleUpperRoomPlan(structure):[]);
 for(const loot of loots){
  const chest=new THREE.Group();chest.name='loot_item_'+loot.id;
  chest.userData.loot=loot;chest.userData.catalogId='treasure_chest_001';
  chest.userData.opened=false;chest.userData.empty=false;
  (loot.floor===1?groundLoot:lootGroup).add(chest);
  chest.position.set(loot.x,loot.y+.06,loot.z);
  const body=new THREE.Mesh(bodyGeometry,chestWood);
  body.position.y=.27;body.castShadow=true;body.receiveShadow=true;chest.add(body);
  const lid=new THREE.Group();lid.name='treasure_chest_lid';
  lid.position.set(0,.58,-.36);
  const cap=new THREE.Mesh(lidGeometry,chestWood);
  cap.position.set(0,.08,.36);cap.castShadow=true;lid.add(cap);
  if(structure.cellSize<=1.05){for(const x of [-.31,.31]){const strap=new THREE.Mesh(bandBody,chestMetal);strap.position.set(x,.27,0);chest.add(strap);const capBand=new THREE.Mesh(bandLid,chestMetal);capBand.position.set(x,.08,.36);lid.add(capBand);for(const y of [.13,.40]){const stud=new THREE.Mesh(studGeometry,chestMetal);stud.position.set(x,y,.369);chest.add(stud)}}}chest.add(lid);
  const lock=new THREE.Mesh(lockGeometry,chestMetal);
  lock.name='treasure_chest_lock';lock.position.set(0,.52,.386);chest.add(lock);
 }
 root.userData.upperFloorDecorations=plans.map(p=>({floor:p.floor,theme:p.theme,partCount:p.parts.length}));
 root.userData.upperFloorRooms=plans.map(p=>({floor:p.floor,rooms:p.rooms.map(room=>({
  id:room.id,name:room.label,kind:room.kind,bounds:room.bounds,door:room.door
 }))}));
 root.userData.groundFloorRooms=plans.find(p=>p.floor===1)?.rooms??[];
 root.userData.upperFloorLoot=loots;
 root.userData.roomItemPlan=loots;
 return group;
}

export function renderCatalogBuildingStructure(THREE,root,structure,{mergeGeometries=null,floorMaterials=null}={}){
 const stairs=renderSpiralStairBOM(THREE,root,structure,{mergeGeometries});
 const roofPlan=roofAccessPlan(structure);
 if(roofPlan){
  // Ladder rungs, rails and hatch are modeled once in the catalog template;
  // instanced town copies reuse the same buffers without per-frame geometry.
  const details=root.getObjectByName('architectural_details')??root;
  const roof=root.getObjectByName('removable_roof');
  const ladderMaterial=new THREE.MeshStandardMaterial({color:0x555f64,metalness:.58,roughness:.4});
  const ladderParts=[];
  const part=(w,h,d,x,y,z)=>{
   const geo=new THREE.BoxGeometry(w,h,d);geo.translate(x,y,z);ladderParts.push(geo);
  };
  const ladderHeight=roofPlan.finishY-roofPlan.startY,railExtension=structure.cellSize<=1.05?.85:0;
  for(const side of [-1,1])part(.12,ladderHeight+railExtension,.13,
   roofPlan.ladderX+side*.44,roofPlan.startY+(ladderHeight+railExtension)/2,roofPlan.ladderZ);
  const rungs=Math.max(2,Math.floor(ladderHeight/.38));
  for(let step=1;step<=rungs;step++){
   const rung=new THREE.CylinderGeometry(.047,.047,.95,8);rung.rotateZ(Math.PI/2);rung.translate(roofPlan.ladderX,roofPlan.startY+ladderHeight*step/(rungs+1),roofPlan.ladderZ);ladderParts.push(rung);
  }
  const joined=mergeGeometries?.(ladderParts,false);
  if(joined){
   for(const geo of ladderParts)geo.dispose();
   const ladder=new THREE.Mesh(joined,ladderMaterial);
   ladder.name='roof_access_ladder';ladder.castShadow=true;details.add(ladder);
  }else for(const geo of ladderParts){
   const section=new THREE.Mesh(geo,ladderMaterial);section.castShadow=true;details.add(section);
  }
  if(roof){
   const hatchMaterial=new THREE.MeshStandardMaterial({color:0x715b46,roughness:.86});
   for(const side of [-1,1]){
    const trim=new THREE.Mesh(new THREE.BoxGeometry(.18,.24,1.7),hatchMaterial);
    trim.position.set(roofPlan.ladderX+side*.88,roofPlan.finishY,
     roofPlan.ladderZ);trim.castShadow=true;roof.add(trim);
   }
   for(const side of [-1,1]){
    const trim=new THREE.Mesh(new THREE.BoxGeometry(1.8,.24,.18),hatchMaterial);
    trim.position.set(roofPlan.ladderX,roofPlan.finishY,
     roofPlan.ladderZ+side*.78);trim.castShadow=true;roof.add(trim);
   }
   if(roofPlan.castle){
    // The castle has a flat walkable battlement; keep a genuine hatch opening
    // above the ladder instead of sending the soldier through a solid slab.
    const {width,depth}=structure.floors[0].footprint;
    const x=roofPlan.ladderX,z=roofPlan.ladderZ,hole=1.9;
    const rectangles=[
     [-width/2,-depth/2,x-hole/2+width/2,depth],
     [x+hole/2,-depth/2,width/2-x-hole/2,depth],
     [x-hole/2,-depth/2,hole,z-hole/2+depth/2],
     [x-hole/2,z+hole/2,hole,depth/2-z-hole/2]
    ];
    const battlementMaterial=floorMaterials?.[3]??new THREE.MeshStandardMaterial({color:0xa99d8c,roughness:.9});
    for(const [left,back,w,d] of rectangles){
     if(w<=.1||d<=.1)continue;
     const slab=new THREE.Mesh(new THREE.BoxGeometry(w,.20,d),battlementMaterial);
     slab.position.set(left+w/2,roofPlan.finishY-.10,back+d/2);
     slab.name='roof_walkable_battlement';slab.receiveShadow=true;slab.castShadow=true;
     roof.add(slab);
    }
   }
  }
  root.userData.roofAccess={x:roofPlan.ladderX,z:roofPlan.ladderZ,
   startY:roofPlan.startY,finishY:roofPlan.finishY,level:structure.floors.length+1};
 }
 // Upper decks are retained in the BOM, but hidden in the tactical camera:
 // otherwise the castle would conceal every soldier fighting downstairs.
 const decks=new THREE.Group();decks.name='interior_upper_floor_decks';decks.visible=false;root.add(decks);
 const stone=new THREE.MeshStandardMaterial({color:0xb3aa9b,roughness:.9});
 for(const floor of structure.floors.slice(1)){
  const {width,depth}=floor.footprint,{x,z}=floor.stairOpening;
  const halfHole=floor.stairOpening.width/2;
  const west=x-halfHole,east=x+halfHole,north=z-halfHole,south=z+halfHole;
  const rectangles=[
   [-width/2,-depth/2,Math.max(.1,west+width/2),depth],
   [east,-depth/2,Math.max(.1,width/2-east),depth],
   [west,-depth/2,Math.max(.1,east-west),Math.max(.1,north+depth/2)],
   [west,south,Math.max(.1,east-west),Math.max(.1,depth/2-south)]
  ];
  for(const [left,back,w,d] of rectangles){
   if(w<=.1||d<=.1)continue;
   const geometry=new THREE.BoxGeometry(w,.20,d);
   const uv=geometry.getAttribute('uv'),normal=geometry.getAttribute('normal'),position=geometry.getAttribute('position');
   const unit=floor.index===3?3.0:3.6;
   // World-aligned tile coordinates prevent a castle-sized roof from showing
   // one gigantic stretched stone slab. The same 1k PBR texture is repeated.
   for(let i=0;i<uv.count;i++)if(Math.abs(normal.getY(i))>.5)
    uv.setXY(i,(left+w/2+position.getX(i))/unit,(back+d/2+position.getZ(i))/unit);
   uv.needsUpdate=true;
   const floorMaterial=floorMaterials?.[floor.index]??stone;
   const slab=new THREE.Mesh(geometry,floorMaterial);
   slab.position.set(left+w/2,floor.baseY,back+d/2);
   slab.name='floor_'+floor.index+'_slab';slab.castShadow=true;slab.receiveShadow=true;
   slab.userData.surface={floor:floor.index,uvTileMetres:unit,pbr:Boolean(floorMaterial.map)};
   decks.add(slab);
  }
  // Bridge the last tread to the slab along the same radial arrival route; retain the rest of the stairwell.
  const s=structure.stair.stair,a=s.startAngle+(s.clockwise?-1:1)*s.turns*2*Math.PI,r=(s.innerRadius+s.outerRadius)/2,end=halfHole/Math.max(Math.abs(Math.cos(a)),Math.abs(Math.sin(a)))+.12,span=end-r+.12;
  const landingWidth=Math.max(.95,Math.min(2.8,(s.outerRadius-s.innerRadius)*.92));const landing=new THREE.Mesh(new THREE.BoxGeometry(span+.25,.20,landingWidth),floorMaterials?.[floor.index]??stone);
  landing.position.set(s.x+Math.cos(a)*(r+end)/2,floor.baseY,s.z+Math.sin(a)*(r+end)/2);landing.rotation.y=-a;landing.name='floor_'+floor.index+'_slab_landing';landing.castShadow=true;landing.receiveShadow=true;decks.add(landing);
 }
 const furnishings=renderUpperFloorDecorations(THREE,root,structure,{mergeGeometries});
 root.userData.structure=structure;
 root.userData.entryDoor=structure.entrance.door;
 root.userData.floorCount=structure.floors.length;
 root.userData.upperFloorSurfaces=structure.floors.slice(1).map(f=>({
  floor:f.index,material:f.index===3?'royal-polished-stone':'sandstone-tiles',uvTileMetres:f.index===3?3:3.6
 }));
 return {stairs,decks,furnishings};
}
