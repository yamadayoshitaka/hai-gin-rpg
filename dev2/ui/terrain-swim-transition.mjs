// T04/T05 transition guard: water below a cliff must not teleport a falling
// avatar to the sea surface. The same layer-1 seabed height drives depth.
export function shouldEnterSwimming({waterY,terrainY,avatarY,neckHeightM,hasAvatar=true,wasSwimming=false}){
 if(![waterY,terrainY,neckHeightM].every(Number.isFinite)||neckHeightM<=0)throw Error('invalid swim transition');
 // The dive controller keeps the feet at least 0.15m above seabed while
 // floating targets the neck 0.12m below the waterline: require 0.27m clearance.
 if(!hasAvatar||waterY-terrainY<neckHeightM+0.27)return false;
 if(avatarY===null)return true; // initial spawn in deep water
 if(!Number.isFinite(avatarY))throw Error('invalid avatar elevation');
 // Hysteresis: the swimming target is slightly ABOVE the entry threshold.
 // Preserve swimming until the seabed becomes too shallow, without toggling.
 if(wasSwimming&&avatarY<=waterY)return true;
 // Avatar root is at the feet; immersion begins once the neck reaches water.
 return avatarY+neckHeightM<=waterY+0.05;
}
