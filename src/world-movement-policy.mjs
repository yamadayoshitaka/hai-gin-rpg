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

// Radial dead zone and soft axial lock. Diagonals keep their analog speed.
export function readWalkStick(x,y,axis=''){
 const length=Math.hypot(x,y);
 if(!Number.isFinite(length)||length<=.13)return {x:0,y:0,axis:''};
 const vertical=Math.abs(y)>=Math.abs(x),dominant=vertical?'y':'x';
 const angle=Math.atan2(Math.min(Math.abs(x),Math.abs(y)),Math.max(Math.abs(x),Math.abs(y)));
 const lock=(axis===dominant?14:10)*Math.PI/180;
 const end=Math.PI/4;
 const theta=angle<=lock?0:angle*(angle-lock)/(end-lock);
 const force=Math.min(1,(length-.13)/.79);
 const major=force*Math.cos(theta),minor=force*Math.sin(theta);
 return {x:Math.sign(x)*(vertical?minor:major),y:Math.sign(y)*(vertical?major:minor),axis:theta===0?dominant:''};
}
// Project the requested displacement onto the actual wall tangent.
// The caller sweeps the result against the same obstacles before accepting it.
export function wallTravel(x,z,nx,nz){
 const length=Math.hypot(nx,nz);
 if(!(length>.00001))return null;
 nx/=length;nz/=length;
 const along=x*(-nz)+z*nx;
 if(Math.abs(along)<Math.hypot(x,z)*.025||Math.abs(along)<1e-6)return null;
 return {x:-nz*along,z:nx*along};
}
export function boxContact(body,b,dx,dz){
 const tx=dx>0?(b.min.x-body.max.x)/dx:dx<0?(b.max.x-body.min.x)/dx:-Infinity;
 const tz=dz>0?(b.min.z-body.max.z)/dz:dz<0?(b.max.z-body.min.z)/dz:-Infinity;
 return tx>tz?{x:-Math.sign(dx),z:0}:{x:0,z:-Math.sign(dz)};
}
