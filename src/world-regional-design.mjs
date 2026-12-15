// Candidate regional layouts, in metres. Do not claim live geometry until assembled and audited.
const room=(id,name,x,z,w,d)=>({id,name,rect:[x,z,w,d]});
function gridFloor(level,cols,rows,cell,labels){
 const rooms=[],links=[];
 for(let z=0;z<rows;z++)for(let x=0;x<cols;x++){const i=z*cols+x;rooms.push(room('r'+i,labels[i%labels.length],x*cell+2,z*cell+2,cell-4,cell-4));if(x)links.push(['r'+(i-1),'r'+i]);if(z&&(x===0||x===cols-1||((x+z+level)%3===0)))links.push(['r'+(i-cols),'r'+i]);}
 return {level,rooms,links,stairs:level>0?['r0','r'+(cols*rows-1)]:[],entry:'r0',exit:'r'+(cols*rows-1)};
}
const townBuildings=[];
for(const z of [-40,-16,16,40])for(const x of [-54,-36,-18,18,36,54]){
 const special=x===-18&&z===-16?'inn-review':x===18&&z===-16?'weapon_shop-review':x===-18&&z===16?'item_shop-review':x===18&&z===16?'church-review':x===54&&z===40?'manor-review':'house-review';
 townBuildings.push({assetId:special,x,z,yaw:x<0?Math.PI/2:-Math.PI/2});
}
export const REGIONAL_SITES=Object.freeze([
 {id:'celestia-town',name:'白銀の宿場町',type:'town',size:[132,112],buildings:townBuildings,roads:{width:6,main:12},plaza:[0,0,20,20],props:['crate-review','barrel-review','tree-review','bush-review'],status:'candidate_layout'},
 {id:'celestia-cave',name:'星見の洞窟',type:'cave',size:[112,84],floors:[gridFloor(0,4,3,28,['洞窟入口','水晶の間','岩棚','地底湖','採掘跡','星見の間']),gridFloor(1,4,3,28,['地下通路','水晶坑道','地底湖','隠し部屋','祭壇','最深部'])],status:'candidate_layout'},
 {id:'celestia-dungeon',name:'旧王国地下遺構',type:'dungeon',size:[120,96],floors:[0,1,2].map(n=>gridFloor(n,5,4,24,['入口広間','兵士詰所','石造回廊','保管庫','封印室','宝物庫','祭壇','ボスの間'])),status:'candidate_layout'},
 {id:'celestia-tower',name:'黎明の塔',type:'tower',size:[48,48],floors:[0,1,2,3,4,5].map(n=>gridFloor(n,2,2,24,['階段室','監視室','記録室','守護者の間'])),status:'candidate_layout'}
]);
export function regionalConnectivity(site){
 if(!site.floors)return true;
 return site.floors.every(f=>{const seen=new Set([f.entry]),q=[f.entry];while(q.length){const a=q.shift();for(const e of f.links){const b=e[0]===a?e[1]:e[1]===a?e[0]:null;if(b&&!seen.has(b)){seen.add(b);q.push(b);}}}return f.rooms.every(r=>seen.has(r.id));});
}
