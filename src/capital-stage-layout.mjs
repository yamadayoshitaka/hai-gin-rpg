// A full-scale DEV settlement is a separate coordinate space from the compressed
// continent map. Six logical areas share one layout; render windows overlap.
const TILE=5,SIZE=112,CENTER=280,CASTLE=75,OUTER=Math.sqrt(11)*75;
const hash=(x,z)=>((Math.imul(x+19,73856093)^Math.imul(z+71,19349663))>>>0);
export const CAPITAL_STAGE_IDS=Object.freeze(['castle','north','east','south','west','field']);
export function capitalStageAt(x,z){
 const dx=x-CENTER,dz=z-CENTER;
 if(Math.max(Math.abs(dx),Math.abs(dz))<=CASTLE)return 'castle';
 if(Math.max(Math.abs(dx),Math.abs(dz))>OUTER)return 'field';
 return Math.abs(dx)>Math.abs(dz)?dx>0?'east':'west':dz>0?'south':'north';
}
export const capitalElevation=(x,z)=>{const d=Math.max(Math.abs(x-CENTER),Math.abs(z-CENTER));return d<=75?12:d>=110?0:12*(110-d)/35;};
export const CAPITAL_STAGE_PLAN=Object.freeze({id:'celestia-capital',units:'m',size:SIZE*TILE,castleWidth:150,townAreaRatio:10,outerHalfExtent:OUTER,stages:CAPITAL_STAGE_IDS});
function createLayout(){
 const buildings=[],enemies=[],vegetation=[];
 const place=(id,type,x,z,yaw=0,scale=1)=>buildings.push({id:'celestia-'+id,objectId:'arch-assembly-'+type,position:[x,capitalElevation(x,z),z],yaw,scale});
 place('royal-castle','royal-castle',CENTER,CENTER);
 // 10m modular barriers with an opening at each cardinal main road.
 const edge=OUTER-3;
 for(let k=-Math.floor(edge/10);k<=Math.floor(edge/10);k++){
  if(Math.abs(k)<=1)continue;
  for(const sign of [-1,1]){
   place('outer-ns-'+sign+'-'+k,'capital-iron-fence',CENTER+k*10,CENTER+sign*edge);
   place('outer-ew-'+sign+'-'+k,'capital-iron-fence',CENTER+sign*edge,CENTER+k*10,Math.PI/2);
  }
 }
 // Town plots are kept away from the high hill, road corridors and outer fence.
 const types=['house','house-garden','large-house','shop','tavern','inn'];
 for(let ix=-7;ix<=7;ix++)for(let iz=-7;iz<=7;iz++){
  if(Math.max(Math.abs(ix),Math.abs(iz))<4||ix===0||iz===0||Math.abs(ix)===4&&Math.abs(iz)<=1||Math.abs(iz)===4&&Math.abs(ix)<=1)continue;
  const x=CENTER+ix*30,z=CENTER+iz*30,n=hash(ix,iz);
  if(n%7===0){vegetation.push({id:'capital-tree-'+ix+'-'+iz,objectId:'tree-oak',position:[x,capitalElevation(x,z),z],scale:1.1,yaw:n%314/100});continue;}
  place('plot-'+ix+'-'+iz,types[n%types.length],x,z,iz>0?Math.PI:0,.82+(n%3)*.06);
 }
 for(const [i,dx,dz] of [[0,60,150],[1,-60,-150],[2,150,-60],[3,-150,60]]){
  const suffix='district-'+i; // civic buildings replace designated plots, preserving street clearance
  const id='celestia-plot-'+Math.round(dx/30)+'-'+Math.round(dz/30);
  const k=buildings.findIndex(p=>p.id===id);if(k>=0)buildings.splice(k,1);
  place(suffix,i%2?'clock-tower':'church',CENTER+dx,CENTER+dz,i%2?0:Math.PI,.9);
 }
 for(const dx of [-1,1])for(const dz of [-1,1])place('watch-'+dx+'-'+dz,'tower',CENTER+dx*edge,CENTER+dz*edge,0,1.6);
 for(const [i,dx,dz] of [[1,-6,91],[2,7,116],[3,4,151],[4,-6,184]])enemies.push({id:'capital-test-guard-'+i,objectId:'enemy-commander-female',modelRef:'commander-female',position:[CENTER+dx,capitalElevation(CENTER+dx,CENTER+dz),CENTER+dz],yaw:0,patrolRadius:2.5});
 return {buildings,enemies,vegetation};
}
const LAYOUT=createLayout();
export function capitalRegion(cx=56,cz=100,extent=24){
 const w=Math.min(SIZE,Math.max(24,Math.floor(extent))),h=w,x0=Math.max(0,Math.min(SIZE-w,Math.floor(cx)-Math.floor(w/2))),z0=Math.max(0,Math.min(SIZE-h,Math.floor(cz)-Math.floor(h/2))),wx=x0*TILE,wz=z0*TILE;
 const tiles=[],heights=[];
 for(let j=0;j<h;j++)for(let i=0;i<w;i++){
  const x=(x0+i+.5)*TILE-CENTER,z=(z0+j+.5)*TILE-CENTER,d=Math.max(Math.abs(x),Math.abs(z));
  const avenue=Math.abs(x)<8||Math.abs(z)<8;const crossStreet=Math.abs((x+15+300)%30-15)<3||Math.abs((z+15+300)%30-15)<3;
  tiles.push(avenue||d>100&&d<OUTER&&crossStreet?'road':d<75?'stone':'grass');
 }
 for(let j=0;j<=h;j++)for(let i=0;i<=w;i++)heights.push(capitalElevation(wx+i*TILE,wz+j*TILE));
 const local=p=>({...p,position:[p.position[0]-wx,p.position[1],p.position[2]-wz]});
 // Include intersecting castle/large buildings in adjacent windows so collision
 // does not vanish simply because their reference point is outside the window.
 const radius=p=>p.objectId.endsWith('royal-castle')?75:p.objectId.endsWith('iron-fence')?6:22;
 const inside=(p,pad=0)=>p.position[0]+pad>=wx&&p.position[0]-pad<wx+w*TILE&&p.position[2]+pad>=wz&&p.position[2]-pad<wz+h*TILE;
 const near=LAYOUT.buildings.filter(p=>inside(p,radius(p)));const nearIds=new Set(near.map(p=>p.id));
 const far=LAYOUT.buildings.filter(p=>!nearIds.has(p.id)&&inside(p,160));
 return {version:1,width:w,height:h,region:[x0,z0],continentOrigin:[wx,wz],capitalStagePlan:CAPITAL_STAGE_PLAN,tiles,heights,buildings:near.map(local),vegetation:LAYOUT.vegetation.filter(p=>inside(p)).map(local),guardrails:[],enemies:LAYOUT.enemies.filter(p=>inside(p)).map(local),props:[],entrances:[],scenery:{buildings:far.map(local),vegetation:[],props:[]},spawn:{characterId:'test-person',x:Math.max(.5,Math.min(w-.5,cx-x0+.5)),z:Math.max(.5,Math.min(h-.5,cz-z0+.5))}};
}
export function capitalWorldPosition(map,x,z){return [map.region[0]*TILE+x*TILE,map.region[1]*TILE+z*TILE];}
