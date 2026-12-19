// Logical area registry; geometry and interior portal graphs remain independent.
export const AREA_TYPES=Object.freeze(['world','settlement','castle','tower','dungeon','battle']);
const point=(v,n)=>{if(!Array.isArray(v)||v.length!==n||!v.every(Number.isFinite))throw new TypeError('Invalid coordinates');return Object.freeze([...v]);};
const id=v=>{if(typeof v!=='string'||!v.trim())throw new TypeError('Invalid ID');return v;};
export function createWorldAreaRegistry(definitions){
 const areas=new Map();
 for(const d of definitions){
  const areaId=id(d.areaId);
  if(areas.has(areaId)||!AREA_TYPES.includes(d.type))throw Error('Invalid or duplicate area: '+areaId);
  const assetRefs=Object.freeze([...new Set((d.assetRefs??[]).map(id))]);
  areas.set(areaId,Object.freeze({...d,areaId,assetRefs,worldPosition:point(d.worldPosition,2),entrySpawn:point(d.entrySpawn,3),returnSpawn:point(d.returnSpawn,2),revision:id(d.revision)}));
 }
 for(const a of areas.values())if(a.type!=='world'&&areas.get(a.worldAreaId)?.type!=='world')throw Error('Missing parent world: '+a.areaId);
 return Object.freeze({
  get(areaId){return areas.get(areaId)??null;},
  list(worldAreaId){return [...areas.values()].filter(a=>worldAreaId===undefined||a.worldAreaId===worldAreaId);},
  nearby(worldAreaId,position,radius){point(position,2);if(!Number.isFinite(radius)||radius<0)throw Error('Invalid radius');return [...areas.values()].filter(a=>a.worldAreaId===worldAreaId).map(area=>({area,distance:Math.hypot(area.worldPosition[0]-position[0],area.worldPosition[1]-position[1])})).filter(x=>x.distance<=radius).sort((a,b)=>a.distance-b.distance||a.area.areaId.localeCompare(b.area.areaId));}
 });
}
