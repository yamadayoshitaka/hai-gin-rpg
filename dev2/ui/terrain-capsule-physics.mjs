// D2-04 T03/T04: swept capsule-foot support and vertical dynamics, no viewer-specific height.
const EPS=1e-6;
export function capsuleSupport(height,x,z,r=.3){
 let y=height(x,z);
 // Lower hemisphere is tangent at center; side probes account for penetration on slopes.
 for(const fraction of [.5,1]){
  const d=r*fraction, rise=r-Math.sqrt(Math.max(0,r*r-d*d));
  for(let k=0;k<8;k++){const a=k*Math.PI/4;y=Math.max(y,height(x+Math.cos(a)*d,z+Math.sin(a)*d)-rise);}
 }
 return y;
}
export function sweepCapsule({x,z,y,targetX,targetZ,height,radius=.3,maxSlopeDeg=40,stepM=.35,swimming=false,normalAt=null}){
 const dist=Math.hypot(targetX-x,targetZ-z),samples=Math.max(1,Math.ceil(dist/(radius*.5)));
 const startSupport=capsuleSupport(height,x,z,radius);
 let sx=x,sz=z,ground=startSupport;
 for(let i=1;i<=samples;i++){
  const nx=x+(targetX-x)*i/samples,nz=z+(targetZ-z)*i/samples;
  const floor=capsuleSupport(height,nx,nz,radius),step=Math.hypot(nx-sx,nz-sz);
  // Reject a wall/steep uphill penetration, not downward ledges or shoreline descent.
  const delta=floor-ground, limit=Math.tan(maxSlopeDeg*Math.PI/180)*step+EPS;
  // The shared layer-1 triangle normal is the collision authority for steep uphill faces.
  // Height sweep remains authoritative for step clearance and downward ledges.
  const n=normalAt?normalAt(nx,nz):null;
  const steepUphill=Boolean(n&&n.length===3&&n.every(Number.isFinite)&&n[1]>EPS&&n[1]<Math.cos(maxSlopeDeg*Math.PI/180)&&delta>EPS);
  if(steepUphill&&!swimming)break;
  if(delta>limit&&floor>Math.max(y??startSupport,startSupport)+stepM&&(!swimming||floor>y+stepM))break;
  sx=nx;sz=nz;ground=floor;
 }
 return {x:sx,z:sz,supportY:ground,moving:Math.hypot(sx-x,sz-z)>EPS};
}
export function stepGroundVertical({y,velocity=0,fallStartY=null,fallSeconds=0,supportY,dt,hp,stepM=.35}){
 const damageFor=(seconds)=>seconds>=3?Math.min(100,Math.ceil((seconds-3)*25)+10):0;
 if(y===null)return {y:supportY,velocity:0,fallStartY:null,fallSeconds:0,hp,landed:false,down:false};
 if(supportY>=y- EPS&&velocity<=0&&fallStartY!==null){
  const drop=Math.max(0,fallStartY-supportY),damage=damageFor(fallSeconds+dt);
  return {y:supportY,velocity:0,fallStartY:null,fallSeconds:0,hp:Math.max(0,hp-damage),landed:drop>.8,down:damage>0};
 }
 // Terrain rises into the capsule only after horizontal sweep has admitted the step.
 if(fallStartY===null&&supportY>=y-stepM&&velocity<=0)return {y:supportY,velocity:0,fallStartY:null,fallSeconds:0,hp,landed:false,down:false};
// The terrain is the authoritative support surface. A capsule already below it
// must be resolved before integration; never integrate a further downward step.
if(y<supportY-EPS){
 const drop=fallStartY===null?0:Math.max(0,fallStartY-supportY);
 const damage=damageFor(fallSeconds+dt);
 return {y:supportY,velocity:0,fallStartY:null,fallSeconds:0,hp:Math.max(0,hp-damage),landed:drop>.8,down:damage>0};
}
 const start=fallStartY??y,v=Math.max(-55,velocity-22*dt),next=y+(velocity+v)*.5*dt;
 if(next>supportY)return {y:next,velocity:v,fallStartY:start,fallSeconds:fallSeconds+dt,hp,landed:false,down:false};
 const drop=Math.max(0,start-supportY),damage=drop>2?Math.ceil((drop-2)*9):0;
 return {y:supportY,velocity:0,fallStartY:null,fallSeconds:0,hp:Math.max(0,hp-damage),landed:drop>.8,down:damage>0};
}
