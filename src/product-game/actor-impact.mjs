// Shared planar actor collision and stagger primitives. Coordinates in metres.
export function collisionRecoil(a,b,{radiusA=.35,radiusB=.35,massA=1,massB=1,speedA=0,speedB=0}={}){
 const dx=b.x-a.x,dz=b.z-a.z,d=Math.hypot(dx,dz),overlap=radiusA+radiusB-d;
 if(overlap<=0)return null;
 const nx=d>1e-6?dx/d:1,nz=d>1e-6?dz/d:0,total=Math.max(.01,massA)+Math.max(.01,massB);
 const impulse=overlap+Math.min(.45,Math.max(0,speedA+speedB)*.06);
 return {a:{x:-nx*impulse*Math.max(.01,massB)/total,z:-nz*impulse*Math.max(.01,massB)/total},b:{x:nx*impulse*Math.max(.01,massA)/total,z:nz*impulse*Math.max(.01,massA)/total}};
}
export function updateStagger(state,now,{hit=0,guard=false,parry=false}={}){
 const dt=Math.max(0,now-(state.at??now));
 let value=Math.max(0,(state.value??0)-dt*18),downUntil=state.downUntil??0;
 if(now>=downUntil){value+=Math.max(0,hit)*(parry?.1:guard?.35:1);if(value>=100){value=0;downUntil=now+2.5;}}
 return {value,downUntil,at:now,down:now<downUntil};
}
