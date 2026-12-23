// Fully populated 96x72-cell DEV2 terrain showcase, deterministic and asset-free.
// Kept separate from the editable 32x24 map format.
export function createTerrainShowcase(tiles){
 const width=96,height=72,cellSizeM=2,terrain=new Map(),walkCells=[];
 const tileRegistry=[...tiles.values()].filter(t=>t.id&&t.materialId).map(t=>({id:t.id,materialId:t.materialId,shape:t.shape,walkable:t.walkable}));
 const placedTiles=[];
 const riverCenter=nz=>.32+.07*Math.sin(nz*11);
 const riverDistance=(nx,nz)=>Math.abs(nx-riverCenter(nz));
 const heightAt=(x,z)=>{const nx=x/width,nz=z/height;const ridge=Math.max(0,1-Math.abs(nx-.68)*3.1)*Math.max(0,1-Math.abs(nz-.42)*2.8);const bank=Math.max(-1,8*ridge+2.8*Math.sin(nx*13)*Math.cos(nz*10)+1.2*Math.sin(nx*29+nz*13));const channel=Math.max(0,1-riverDistance(nx,nz)/.07);return bank-1.8*channel*channel-.85*nz;};
 const vertexHeight=Array.from({length:(width+1)*(height+1)},(_,i)=>heightAt(i%(width+1),Math.floor(i/(width+1))));
 const at=(x,z)=>vertexHeight[z*(width+1)+x];
 const normalAt=(x,z)=>{const dx=heightAt(x+.25,z)-heightAt(x-.25,z),dz=heightAt(x,z+.25)-heightAt(x,z-.25),len=Math.hypot(dx*2,1,dz*2);return [-dx*2/len,1/len,-dz*2/len];};
 const preferred=['grass','slope','soil','sand','rock','cliff','snow','water','road','steps'];
 const available=preferred.filter(id=>tiles.has(id));
 if(!available.length)throw Error('テスト用地形チップがありません');
 const groupFor=id=>{let g=terrain.get(id);if(!g){const t=tiles.get(id);g={id,color:t.color,materialId:t.materialId,vertices:[],indices:[],uvs:[],normals:[]};terrain.set(id,g)}return g;};
 for(let z=0;z<height;z++)for(let x=0;x<width;x++){
  const nx=x/width,nz=z/height;
  const ridge=Math.max(0,1-Math.abs(nx-.68)*3.1)*Math.max(0,1-Math.abs(nz-.42)*2.8);
  const hill=8*ridge+2.8*Math.sin(nx*13)*Math.cos(nz*10)+1.2*Math.sin(nx*29+nz*13);
  const river=riverDistance(nx,nz)<.035;
  const coast=nz>.84+.04*Math.sin(nx*15);
  let id=hill>7?'snow':hill>4.2?'cliff':hill>2.7?'rock':hill>1.5?'slope':'grass';
  if((nx<.18&&nz<.48)||(.45<nx&&nx<.57&&nz>.65))id='soil';
  if(coast)id=nz>.9?'water':'sand';
  if(river)id='water';
  if(Math.abs(nz-.55)<.014&&!river&&!coast)id='road';
  if(Math.abs(nx-.52)<.018&&nz>.28&&nz<.52)id='steps';
  if(!tiles.has(id))id=available[(x+z)%available.length];
  const y=heightAt(x+.5,z+.5);
  const registeredTile=tiles.get(id);
  if(!registeredTile||!registeredTile.materialId)throw Error('未登録の地形材質: '+id);
  const g=groupFor(id),offset=g.vertices.length/3,cx=x*cellSizeM,cz=z*cellSizeM;
  // Riverbed is below the banks; water rides just above the bed and slopes downstream.
  const waterSurface=(vx,vz)=>at(vx,vz)+(id==='water'?.22:0);
  const y00=waterSurface(x,z),y10=waterSurface(x+1,z),y11=waterSurface(x+1,z+1),y01=waterSurface(x,z+1);
  g.vertices.push(cx,y00,cz,cx+cellSizeM,y10,cz,cx+cellSizeM,y11,cz+cellSizeM,cx,y01,cz+cellSizeM);
  g.normals.push(...normalAt(x,z),...normalAt(x+1,z),...normalAt(x+1,z+1),...normalAt(x,z+1));
  g.uvs.push(cx/2,cz/2,(cx+cellSizeM)/2,cz/2,(cx+cellSizeM)/2,(cz+cellSizeM)/2,cx/2,(cz+cellSizeM)/2);
  g.indices.push(offset,offset+3,offset+2,offset,offset+2,offset+1);
  const t=tiles.get(id);
  walkCells.push({height:y,effect:'normal',shape:t.shape,walkable:t.walkable,tile:id});
  placedTiles.push({x,z,tileId:id,height:y});
 }
 return {format:'silver-reign-map',version:1,width,height,cellSizeM,world:{minutes:720,season:'summer',weather:'clear',baseTemperatureC:20},terrain:[...terrain.values()],waterFlow:{dx:0,dz:1},walkCells,placedTiles,tileRegistry,models:{},instances:[]};
}
