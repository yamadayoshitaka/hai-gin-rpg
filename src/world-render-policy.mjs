// Shared rendering policy for static, batched, and streamed meshes. Collision is independent.
// The enter radius is the preparation/display radius; a wider exit radius prevents chatter.
export function stableRenderRange(distance,range,previousVisible=false,margin=8){
 return distance<=range+(previousVisible?margin:0);
}
export function regionalStreamPlan(sites,x,z,quality=1,pressure=0){
 const q=[0,1,2][quality]??1,load=[210,255,300][q],retain=load+65;
 const byDistance=sites.map(s=>({s,d:Math.hypot(Math.max(s.bounds[0]-x,0,x-s.bounds[1]),Math.max(s.bounds[2]-z,0,z-s.bounds[3]))})).sort((a,b)=>a.d-b.d);
 // Never revoke a near site just because instantaneous FPS changed. Pressure limits concurrent work only.
 return {load,retain,near:byDistance.filter(o=>o.d<=load),retained:new Set(byDistance.filter(o=>o.d<=retain).map(o=>o.s.id)),concurrency:pressure>=2?1:2};
}
export function townRenderVisible({ground=false,water=false,decoration=false,shell=false,defense=false,detail=0,distance=0,quality=1,previousVisible=false}={}){
 if(ground||water)return true;
 if(defense)return stableRenderRange(distance,180,previousVisible,24);
 if(shell)return stableRenderRange(distance,[200,240,300][quality]??240,previousVisible,28);
 if(decoration||detail===2)return stableRenderRange(distance,[18,22,26][quality]??22,previousVisible,5);
 if(detail===0)return stableRenderRange(distance,[75,105,140][quality]??105,previousVisible,16);
 return stableRenderRange(distance,[30,42,56][quality]??42,previousVisible,8);
}
export function castleStructuralVisible({critical=false,shell=false,distance=0,verticalDistance=0}={}){
 return shell||critical&&distance<15&&verticalDistance<12;
}
export function castleLodBand(distance,previous=-1){if(previous===0&&distance<20)return 0;if(previous===1&&distance>=16&&distance<48)return 1;if(previous===2&&distance>=42)return 2;return distance<18?0:distance<45?1:2;}
export function castleLodDetail(name){
 if(/fork_tine|chest_rivet|clock_mark|book_spine_trim|candle_drip|nail|screw|hinge_pin|petal|leaf_cluster|paper_document|cutlery|rivet|trim_detail/i.test(name))return 2;
 if(/wall_clock|furniture|chair|table|desk|shelf|book|cup|goblet|plate|ceramic|candle|flower|foliage|curtain|painting|vase|crate|barrel|bench|bed|cabinet|wardrobe|lantern|clock|bottle|pot|small_prop/i.test(name))return 1;
 return 0;
}
export function regionalRenderVisible({name='',distance=0,verticalDistance=0,inside=false,levelDelta=0,quality=1,previous=-1,previousVisible=false,pressure=0}={}){
 const band=castleLodBand(distance,previous),detail=castleLodDetail(name),q=[0,1,2][quality]??1;
 const portal=/stair|landing|arrival|departure|lift|shaft/i.test(name);
 const ground=/floor|ground|paving|road|roof_slab/i.test(name)&&!/trim|guard|rail/i.test(name);
 if(inside&&Math.abs(levelDelta)>1&&!(portal&&verticalDistance<10))return {visible:false,band,detail};
 if(ground||portal&&distance<15)return {visible:true,band,detail};
 // Keep full silhouettes; only detail meshes lose their render layer. High pressure
 // may defer far tiny items, never nearby architecture, portals, or furniture.
 const limit=detail===0?(inside?[45,60,80][q]:[200,240,300][q]):detail===1?(pressure>=2?[20,22,26][q]:[32,44,58][q]):[18,22,26][q];
 return {visible:stableRenderRange(distance,limit,previousVisible,detail===0?20:detail===1?8:5),band,detail};
}
