// DEV2 canonical layer-1 physics contract. Pure functions; no map writes or unregistered meshes.
// All vertical positions in metres; +Y up. Never treat decorative layer-3 as ground.
export const PHYSICS=Object.freeze({gravity:9.81,terminalVelocity:55,waterDensity:1000,airDensity:1.225});
const finite=(n,label)=>{if(!Number.isFinite(n))throw Error(label+' must be finite');return n};
const clamp=(v,lo,hi)=>Math.min(hi,Math.max(lo,v));
export function stepVertical({height,velocity,groundHeight,dt,gravity=PHYSICS.gravity,terminalVelocity=PHYSICS.terminalVelocity}){
 [height,velocity,groundHeight,dt,gravity,terminalVelocity].forEach((n,i)=>finite(n,['height','velocity','groundHeight','dt','gravity','terminalVelocity'][i]));
 if(dt<0||dt>0.1||gravity<=0||terminalVelocity<=0)throw Error('invalid physics step');
 const nextVelocity=clamp(velocity-gravity*dt,-terminalVelocity,terminalVelocity);
 const nextHeight=height+nextVelocity*dt;
 if(!Number.isFinite(nextHeight))throw Error('invalid physics position overflow');
 const landed=height>groundHeight&&nextHeight<=groundHeight;
 const supported=nextHeight<=groundHeight;
 return {height:supported?groundHeight:nextHeight,velocity:supported?0:nextVelocity,landed,supported,fallSpeedAtImpact:landed?Math.max(0,-nextVelocity):0};
}
export function buoyancyForce({massKg,displacedVolumeM3,submergedFraction=1,waterDensity=PHYSICS.waterDensity,gravity=PHYSICS.gravity}){
 [massKg,displacedVolumeM3,submergedFraction,waterDensity,gravity].forEach((n,i)=>finite(n,['massKg','volume','fraction','density','gravity'][i]));
 if(massKg<=0||displacedVolumeM3<0||submergedFraction<0||submergedFraction>1||waterDensity<=0||gravity<=0)throw Error('invalid buoyancy input');
 const upwardN=waterDensity*gravity*displacedVolumeM3*submergedFraction,weightN=massKg*gravity;
 if(!Number.isFinite(upwardN)||!Number.isFinite(weightN))throw Error('invalid buoyancy force overflow');
 return {upwardN,weightN};
}
// hp is the starting HP at the beginning of the current uninterrupted dive;
// pass elapsed submergedSeconds since that dive began, not a per-frame HP value.
// The player-state adapter must reset the baseline after surfacing.
export function underwaterVitality({submergedSeconds,hp,maxHp,damagePerSecond,oxygenGraceSeconds=25,deathSeconds=30}){
 [submergedSeconds,hp,maxHp,damagePerSecond,oxygenGraceSeconds,deathSeconds].forEach((n,i)=>finite(n,['time','hp','maxHp','damage','grace','death'][i]));
 if(submergedSeconds<0||maxHp<=0||hp<0||hp>maxHp||damagePerSecond<0||oxygenGraceSeconds<0||deathSeconds<=oxygenGraceSeconds)throw Error('invalid underwater vitality');
 const damageDuration=Math.max(0,Math.min(submergedSeconds,deathSeconds)-oxygenGraceSeconds);
 const nextHp=submergedSeconds>=deathSeconds?0:clamp(hp-damagePerSecond*damageDuration,0,maxHp);
 return {hp:nextHp,oxygenRemainingSeconds:Math.max(0,oxygenGraceSeconds-submergedSeconds),drowning:submergedSeconds>=oxygenGraceSeconds,dead:nextHp===0};
}
