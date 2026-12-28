export function sectorLod(sectors,centerId,{middleRadius=2,farRadius=8}={}){
 const center=sectors.find(s=>s.id===centerId);if(!center)throw Error('unknown center');
 if(!Number.isInteger(middleRadius)||!Number.isInteger(farRadius)||middleRadius<2||farRadius<middleRadius)throw RangeError('radius');
 return sectors.map(s=>{const distance=Math.max(Math.abs(s.x-center.x),Math.abs(s.z-center.z));return {id:s.id,distance,lod:distance===0?'near':distance===1?'adjacent':distance<=middleRadius?'middle':distance<=farRadius?'far':'unloaded',retainData:distance<=1}}).sort((a,b)=>a.distance-b.distance||a.id.localeCompare(b.id));
}
