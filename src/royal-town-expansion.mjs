// Approved conceptual plan; normalized coordinates, north = negative Z.
export const ROYAL_TOWN_PLAN=Object.freeze({
 areaMultiplier:10, castleElevation:40,
 districts:[
 {id:'castle',name:'城',x:0,z:-.76,elevation:[40,40],radius:[.23,.18]},
 {id:'noble',name:'貴族街',x:0,z:-.43,elevation:[25,35],radius:[.34,.14]},
 {id:'garden',name:'庭園・神殿',x:-.62,z:-.35,elevation:[15,25],radius:[.22,.22]},
 {id:'garrison',name:'兵士詰所',x:.62,z:-.49,elevation:[20,30],radius:[.22,.19]},
 {id:'commerce',name:'商業街',x:-.42,z:.02,elevation:[10,20],radius:[.28,.19]},
 {id:'market',name:'市場・広場',x:0,z:.10,elevation:[10,10],radius:[.17,.15]},
 {id:'craft',name:'職人街',x:.45,z:.04,elevation:[10,15],radius:[.27,.22]},
 {id:'inn',name:'宿屋街',x:0,z:.43,elevation:[5,10],radius:[.40,.13]},
 {id:'residential',name:'住宅街',x:0,z:.72,elevation:[0,10],radius:[.67,.20]}
 ],
 gates:[{id:'south',x:0,z:1},{id:'west',x:-1,z:.12},{id:'east',x:1,z:.12}],
 roads:[['south','residential','inn','market','noble','castle'],['west','commerce','market','craft','east'],['garden','commerce'],['garrison','craft']],
 streaming:{districtBased:true,interiorOnDemand:true,farExteriorOnly:true}
});
export function royalTownDimensions(width,depth){
 if(!(width>0&&depth>0))throw Error('Invalid existing town dimensions');
 const scale=Math.sqrt(ROYAL_TOWN_PLAN.areaMultiplier);
 return {width:width*scale,depth:depth*scale};
}
