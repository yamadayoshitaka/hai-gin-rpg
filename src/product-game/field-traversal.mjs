// Traversal is a swept, stick-directed move to a reachable raised walkable surface.
// All coordinates are metres; callers supply the same world collision as locomotion.
export function traversalPose(t,elapsed){
 const p=Math.min(1,Math.max(0,elapsed/t.duration)),lift=Math.min(1,p/.38),along=Math.max(0,Math.min(1,(p-.38)/.48)),land=Math.max(0,(p-.86)/.14);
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
