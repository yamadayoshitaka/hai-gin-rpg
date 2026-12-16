// Preserve horizontal travel speed on ordinary slopes; never treat a cliff as a walkable ramp.
export const MAX_WALK_GRADE=Math.tan(42*Math.PI/180);
export function slopeTravel(currentY,nextY,aheadY,step,lookAhead=.45){
 if(!Number.isFinite(currentY)||!Number.isFinite(nextY)||!Number.isFinite(aheadY)||step<=0)return {walkable:false,blocked:false,rise:0};
 const near=nextY-currentY,far=aheadY-nextY;
 const walkable=Math.abs(near)<=MAX_WALK_GRADE*step+.035&&Math.abs(far)<=MAX_WALK_GRADE*lookAhead+.035;
 return {walkable,blocked:near>MAX_WALK_GRADE*step+.035,rise:walkable?near:0};
}
export function walkableNormal(y){return Number.isFinite(y)&&y>=Math.cos(42*Math.PI/180);}
export function movementBudget({fps=60,cpu=0,calls=0,quality=1}={}){
 const pressure=Math.max(fps<15?3:fps<26?2:0,Math.min(3,(fps<40?1:0)+(cpu>23?1:0)+(calls>650?1:0)));
 return {pressure,detailMs:pressure>=2?1500:900,visibilityMs:pressure>=2?450:300,chunkMs:pressure>=2?240:120,propsRange:[70,105,150][quality]??105};
}
