// Traversal is a swept, stick-directed move to a reachable raised walkable surface.
// All coordinates are metres; callers supply the same world collision as locomotion.
export function traversalPose(t,elapsed){
 const p=Math.min(1,Math.max(0,elapsed/t.duration)),lift=Math.min(1,p/.38),along=Math.max(0,Math.min(1,(p-.38)/.48)),land=Math.max(0,(p-.86)/.14);
 if(t.kind==='combat-jump'){const time=p*t.duration;return [t.from[0]+(t.to[0]-t.from[0])*p,t.from[1]+(t.to[1]-t.from[1])*p+.5*t.gravity*time*(t.duration-time),t.from[2]+(t.to[2]-t.from[2])*p];}
 const smooth=v=>v*v*(3-2*v),y=t.from[1]+(t.to[1]-t.from[1]+t.clearance)*smooth(lift)-t.clearance*smooth(land);
 return [t.from[0]+(t.to[0]-t.from[0])*smooth(along),y,t.from[2]+(t.to[2]-t.from[2])*smooth(along)];
}
export function planTraversal({x,y,z,dx,dz,height,radius,ground,canStand,blocked}){
 const n=Math.hypot(dx,dz);if(n<1e-8||!Number.isFinite(y)||height<=0)return null;
 const maxRise=height*.70,ux=dx/n,uz=dz/n;
 for(const distance of [.32,.46,.60,.78,.96,1.14].map(v=>v+radius*.5)){
  const a=x+ux*distance,b=z+uz*distance,top=ground(a,b,y,maxRise),rise=top-y;
  if(!Number.isFinite(top)||rise<=.35||rise>maxRise+1e-6||!canStand(a,b,top))continue;
  const kind=rise<=height*.34?'step':rise<=height*.52?'jump':'climb',t={kind,clip:kind==='step'?'step_up':kind==='climb'?'ledge_climb':'jump',from:[x,y,z],to:[a,top,b],duration:kind==='step'?.42:kind==='jump'?.65:.85,clearance:kind==='step'?.07:.14};
  let safe=true;
  for(let i=1;i<=20;i++){const [px,py,pz]=traversalPose(t,t.duration*i/20);if(blocked(px,py,pz)||ground(px,pz,y,maxRise)>py+.015){safe=false;break;}}
  if(safe)return t;
 }
 return null;
}

// The combat leap uses actual configured gravity and the same swept traversal/landing contract.
export function planCombatJump({x,y,z,target,gravity,ground,canStand,blocked,dashing=false}){
 if(![x,y,z,target?.x,target?.z,gravity].every(Number.isFinite)||gravity<3||gravity>30||typeof ground!=='function'||typeof canStand!=='function'||typeof blocked!=='function')return null;
 const floor=ground(x,z,y);if(!Number.isFinite(floor)||Math.abs(y-floor)>.08||!canStand(x,y,z))return null;
 const dx=target.x-x,dz=target.z-z,d=Math.hypot(dx,dz);if(d<.05)return null;
 const distance=Math.min(dashing?2.2:1.15,Math.max(0,d-1.45)),duration=Math.max(.45,Math.min(.9,Math.sqrt(8*(dashing?.32:.5)/gravity)));
 for(const fraction of [1,.5,0]){const a=x+dx/d*distance*fraction,b=z+dz/d*distance*fraction,top=ground(a,b,y);if(!Number.isFinite(top)||Math.abs(top-y)>.08||!canStand(a,top,b))continue;
  const t={kind:'combat-jump',clip:'jump_slash',from:[x,y,z],to:[a,top,b],duration,gravity};let safe=true;
  for(let i=1;i<=24;i++){const [px,py,pz]=traversalPose(t,duration*i/24),g=ground(px,pz,y);if(!Number.isFinite(g)||g>py+.015||blocked(px,py,pz)){safe=false;break;}}
  if(safe)return t;
 }return null;
}
