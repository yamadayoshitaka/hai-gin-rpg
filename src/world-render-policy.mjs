// Shared rendering policy for both unbatched and batched town meshes.
// Never use render visibility to decide physical collision or damage.
export function townRenderVisible({ground=false,water=false,decoration=false,shell=false,defense=false,detail=0,distance=0,quality=1}={}){
 if(ground||water)return true;
 if(decoration)return distance<18;
 if(distance<18)return true;
 if(defense)return distance<180;
 if(shell)return distance<([75,110,150][quality]??110);
 return distance<([25,38,52][quality]??38)&&detail<2;
}
export function castleStructuralVisible({critical=false,shell=false,distance=0,verticalDistance=0}={}){
 return shell||critical&&distance<15&&verticalDistance<12;
}

export function castleLodBand(distance,previous=-1){if(previous===0&&distance<20)return 0;if(previous===1&&distance>=16&&distance<48)return 1;if(previous===2&&distance>=42)return 2;return distance<18?0:distance<45?1:2;}
export function castleLodDetail(name){if(/spire|roof|wall|floor|stair|landing|gate|door|guard|rail|baluster|tower|column|pillar|arch|bridge|throne|shield|banner|lift|paving|ground|tree_trunk/i.test(name))return 0;if(/fork_tine|chest_rivet|clock_mark|book_spine_trim|candle_drip|nail|screw|hinge_pin|petal|leaf_cluster|paper_document|cutlery|rivet|trim_detail/i.test(name))return 2;if(/furniture|chair|table|desk|shelf|book|cup|goblet|plate|ceramic|candle|flower|foliage|curtain|painting|vase|crate|barrel|bench|bed|cabinet|wardrobe|lantern|clock|bottle|pot|small_prop/i.test(name))return 1;return 0;}

export function regionalRenderVisible({name='',distance=0,verticalDistance=0,inside=false,levelDelta=0,quality=1,previous=-1,pressure=0}={}){
 const band=castleLodBand(distance,previous),detail=castleLodDetail(name);
 const portal=/stair|landing|arrival|departure|lift|shaft/i.test(name);
 const ground=/floor|ground|paving|road|roof_slab/i.test(name)&&!/trim|guard|rail/i.test(name);
 if(inside&&Math.abs(levelDelta)>1&&!(portal&&verticalDistance<10))return {visible:false,band,detail};
 if(ground||portal&&distance<15)return {visible:true,band,detail};
 const max=[0,1,2][quality]??1;
 const extra=pressure>=2&&detail>0?1:0;
 const visible=detail+band+extra<=2&&(detail===0||distance<([25,38,52][max]))&&(inside||distance<([75,110,150][max]));
 return {visible,band,detail};
}
