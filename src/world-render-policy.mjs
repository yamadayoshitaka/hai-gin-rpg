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
