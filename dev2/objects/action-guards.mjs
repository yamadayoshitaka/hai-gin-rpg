const finite=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0;
const sufficient=(a,b)=>finite(a)&&finite(b)&&a>=b;
const actorOwns=(c,id)=>typeof c.actor?.id==='string'&&c.actor.id.length>0&&id===c.actor.id;
export const actionGuards={
 targetExists:c=>!!c.target,
 targetIsCharacter:c=>c.target?.domain==='person',
 motionPreviewAllowed:c=>c.previewMode===true,
 targetMotionRegistered:c=>typeof c.requestedClip==='string'&&Array.isArray(c.registeredClips)&&c.registeredClips.includes(c.requestedClip),
 targetIntact:c=>c.target.intact===true,
 seatAvailable:c=>c.target.occupancy==='unoccupied',
 actorWithinReach:c=>sufficient(c.actor?.reachM,c.distanceM),
 supportCapacitySufficient:c=>sufficient(c.target.supportCapacityN,c.actor?.loadN),
 occupiedByActor:c=>actorOwns(c,c.target.occupantId),
 targetMovable:c=>c.target.movable===true,
 targetUnoccupied:c=>c.target.occupancy==='unoccupied',
 actorCanLiftMass:c=>sufficient(c.actor?.liftCapacityKg,c.target.massKg),
 targetNotHeld:c=>c.target.held===false,
 heldByActor:c=>c.target.held===true&&actorOwns(c,c.target.holderId),
 placementClear:c=>c.placementClear===true,
 targetGrounded:c=>c.target.grounded===true,
 actorCanOvercomeFriction:c=>sufficient(c.actor?.pushForceN,c.target.requiredMoveForceN),
 actorCanThrowMass:c=>sufficient(c.actor?.throwCapacityKg,c.target.massKg),
 actorCanAttack:c=>c.actor?.canAttack===true,
 targetWithinAttackReach:c=>sufficient(c.actor?.attackReachM,c.distanceM),
 targetOperable:c=>c.target.operable===true,
 targetUnlocked:c=>c.target.locked===false,
 targetClosed:c=>c.target.opening==='closed',
 targetOpen:c=>c.target.opening==='open',
 openingClear:c=>c.openingClear===true,
 destinationFloorValid:c=>Number.isInteger(c.destinationFloor)&&Array.isArray(c.target.floors)&&c.target.floors.includes(c.destinationFloor)
};

