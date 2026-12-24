// DEV2: continent sector coordinates and cancellable neighbor prefetch.
// Pure helper; no asset creation. Only registered 2D sector layouts may be loaded.
export const ERINDOR_GRID=Object.freeze({columns:10,rows:10,sectorWidth:120,sectorHeight:90,cellSizeM:2});
export function sectorAtCell(x,z,grid=ERINDOR_GRID){
 if(!Number.isFinite(x)||!Number.isFinite(z)||x<0||z<0||x>=grid.columns*grid.sectorWidth||z>=grid.rows*grid.sectorHeight)return null;
 return {column:Math.floor(x/grid.sectorWidth),row:Math.floor(z/grid.sectorHeight)};
}
// A 3D preview renders a sector in local meters; streaming uses continent cells.
export function continentCellFromLocalMeters(localX,localZ,baseColumn,baseRow,grid=ERINDOR_GRID){
 if(![localX,localZ,baseColumn,baseRow].every(Number.isFinite)||!Number.isInteger(baseColumn)||!Number.isInteger(baseRow)||baseColumn<0||baseRow<0||baseColumn>=grid.columns||baseRow>=grid.rows)return null;
 const x=baseColumn*grid.sectorWidth+Math.floor(localX/grid.cellSizeM);
 const z=baseRow*grid.sectorHeight+Math.floor(localZ/grid.cellSizeM);
 return sectorAtCell(x,z,grid)?{x,z}:null;
}
export function sectorKey(column,row){return column+','+row}
export function neighborSectors(column,row,grid=ERINDOR_GRID,radius=1){
 const out=[];for(let z=Math.max(0,row-radius);z<=Math.min(grid.rows-1,row+radius);z++)for(let x=Math.max(0,column-radius);x<=Math.min(grid.columns-1,column+radius);x++)out.push({column:x,row:z,key:sectorKey(x,z),distance:Math.max(Math.abs(x-column),Math.abs(z-row))});
 return out.sort((a,b)=>a.distance-b.distance);
}
// loadSector is supplied by the caller and must resolve only authored 2D layouts.
// An absent sector returns null; it is never replaced by synthetic unregistered terrain.
export function createSectorStreamer({loadSector,unloadSector=()=>{},grid=ERINDOR_GRID,radius=1}){
 if(typeof loadSector!=='function')throw Error('loadSector required');
 const loaded=new Map(),pending=new Map(),missing=new Set();
 let disposed=false,requestId=0;
 async function update(cellX,cellZ){
  if(disposed)return {current:null,loaded:[]};
  const current=sectorAtCell(cellX,cellZ,grid);
  if(!current)return {current:null,loaded:[...loaded.keys()]};
  const targets=neighborSectors(current.column,current.row,grid,radius);
  const wanted=new Set(targets.map(s=>s.key));
  const mine=++requestId;
  for(const [key,value] of loaded)if(!wanted.has(key)){loaded.delete(key);unloadSector(value,key)}
  await Promise.all(targets.map(async sector=>{
   if(loaded.has(sector.key)||missing.has(sector.key))return;
   let task=pending.get(sector.key);
   if(!task){
    task=Promise.resolve().then(()=>loadSector(sector.column,sector.row));
    pending.set(sector.key,task);
    void task.finally(()=>{if(pending.get(sector.key)===task)pending.delete(sector.key)}).catch(()=>{});
   }
   try{
    const data=await task;
    if(disposed||mine!==requestId)return;
    if(data==null){missing.add(sector.key);return}
    if(wanted.has(sector.key)&&!loaded.has(sector.key))loaded.set(sector.key,data);
   }catch(error){if(!disposed&&mine===requestId)throw error}
  }));
  return {current,loaded:[...loaded.keys()]};
 }
 return {update,loaded,dispose(){
  if(disposed)return;
  disposed=true;requestId++;
  for(const [key,value] of loaded)unloadSector(value,key);
  loaded.clear();pending.clear();missing.clear();
 }};
}
