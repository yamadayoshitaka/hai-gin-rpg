// P611 guide spline: C1 cubic Hermite segments, arc-length sampling.
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),mix=(a,b,t)=>a+(b-a)*t;
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),lerp=(a,b,t)=>a.map((x,i)=>mix(x,b[i],t));
const dist=(a,b)=>Math.hypot(...sub(a,b));
export const ARCH_DEFAULTS={fringeArchHeight:.65,fringeArchWidth:.65,fringeCenterDepth:.25,fringeSideLift:.15,fringeSmoothness:.75,fringeTipLightness:.95,antennaArch:.6,antennaReturn:.4,antennaTipLightness:.98};
export const GUIDE_DEFAULTS={rootLift:.5,archHeight:.5,archWidth:.5,tipDirection:0,thickness:.5,twist:0,spread:.5,smoothness:.75};
export function splineSample(control,t,tension=.75){
 const n=control.length-1,u=clamp(t,0,1)*n,j=Math.min(n-1,Math.floor(u)),v=u-j,p=control[j],q=control[j+1],s=clamp(tension,.15,1);
 const m0=mul(sub(control[Math.min(n,j+1)],control[Math.max(0,j-1)]),j===0?s:s*.5);
 const m1=mul(sub(control[Math.min(n,j+2)],control[j]),j+1===n?s:s*.5);
 const v2=v*v,v3=v2*v;
 return p.map((x,k)=>(2*v3-3*v2+1)*x+(v3-2*v2+v)*m0[k]+(-2*v3+3*v2)*q[k]+(v3-v2)*m1[k]);
}
export function resampleSpline(control,count,tension=.75){
 const N=Math.max(48,count*3),points=[],lengths=[0];
 for(let i=0;i<=N;i++){const p=splineSample(control,i/N,tension);if(i)lengths.push(lengths[i-1]+dist(p,points[i-1]));points.push(p)}
 const total=lengths[N];let j=1;
 return Array.from({length:count},(_,i)=>{const d=total*i/(count-1);while(j<N&&lengths[j]<d)j++;return lerp(points[j-1],points[j],clamp((d-lengths[j-1])/Math.max(1e-10,lengths[j]-lengths[j-1]),0,1))});
}
// The six points are world-space controls, not a straight strand with
// a modified end point. Strand variation is correlated within each lock.
export function frontGuide({root,rootNormal,route,meta,side,lane,lock,settings,global,random,antenna,clearance,offsets}){
 const [cx,top,cz]=meta.center,H=meta.head_height,A={...ARCH_DEFAULTS,...global},L={...GUIDE_DEFAULTS,...lock};
 const jitter=(random-.5),width=clamp(meta.width/H,.35,.95);
 const az=clamp((settings.direction||0)/85,-1,1),sign=side;
 const x0=root[0]-cx;
 let tipX=antenna?sign*H*(width*.46+.035+.055*A.antennaArch-.075*A.antennaReturn+L.tipDirection*.035)+jitter*H*.008:
 sign*H*(width*(.14+.115*lane)*(.75+.5*A.fringeArchWidth)+.055*A.fringeCenterDepth+az*.055)+jitter*H*(.012+.017*L.spread);
 const depth=antenna?clamp(settings.length,.12,2.5):clamp(settings.length,.05,.62);
 const shaped=antenna?depth:clamp(depth+(lane-1)*.055*A.fringeArchHeight-(lane/2)*.055*A.fringeSideLift+.045*A.fringeCenterDepth*(1-lane/2),.08,.67);
 let tipY=top-H*shaped+jitter*H*(settings.cut==='blunt'?.005:.05*clamp(L.shaggy,0,1));
 function front(x,y,lift){
  // Solve a conservative front radial envelope for this x/y, rather
  // than pulling the guide through the forehead or eyeball.
  let z=Math.max(.035*H,clearance(Math.atan2(x,.30*H),y)+lift);
  for(let i=0;i<3;i++){const a=Math.atan2(x,z),r=clearance(a,y)+lift;z=Math.max(.035*H,Math.sqrt(Math.max(0,r*r-x*x)))}
  return [cx+x,y,cz+z];
 }
 const lifted=add(root,mul(rootNormal,H*(.008+.023*L.rootLift)));
 const r1=route[Math.max(1,Math.round((route.length-1)*.19))];
 const r2=route[Math.max(2,Math.round((route.length-1)*.38))];
 const p1=lerp(lifted,r1,.65),p2=lerp(r2,front(mix(x0,tipX,.43)+sign*H*.035*L.archWidth,Math.max(tipY+.09*H,Math.min(root[1]+.018*H,top-H*(.085+.04*lane))),H*(.035+.02*L.thickness)),.48);
 const midX=mix(x0,tipX,.76)+sign*H*(.035+.08*A.fringeArchHeight+.045*(L.curve||0)+(antenna?.08*A.antennaArch:0));
 const p3=front(midX,mix(p2[1],tipY,.48),H*(.023+.025*L.thickness));
 const p4=front(tipX+sign*H*(.023+.065*(L.tipCurve||0)+(antenna?.065*A.antennaReturn:0)),mix(p3[1],tipY,.72),H*.020);
 const p5=front(tipX,tipY,H*.012);
 const ctrl=[root.slice(),p1,p2,p3,p4,p5];
 // Use measured signed horizontal drift, never force opposite sign by side.
 const ref=global.sourceGuides?.[lock.id];
 if(ref?.points?.length===6&&ref.confidence>.2){const w=clamp(.55+ref.confidence*.35,0,.92);for(let i=1;i<6;i++){const q=ref.points[i],prev=ref.points[0],x=H*(q[0]+(x0/H-prev[0])*.35*(1-i/5))+jitter*H*.018;const y=top-H*q[1];const measured=front(x,y,H*(.021+.025*L.thickness)+H*q[2]*.35);if(Number.isFinite(q[3]))measured[2]=antenna?cz+H*clamp(q[3],-.80,.85):Math.max(measured[2],cz+H*clamp(q[3],.04,.85));ctrl[i]=lerp(ctrl[i],measured,w)}}
 else if(!antenna&&['left','right','flat'].includes(settings.fringeStyle)){const direction=settings.fringeStyle==='left'?-1:settings.fringeStyle==='right'?1:0;for(let i=1;i<6;i++){const t=i/5,x=x0+direction*H*.24*t;ctrl[i]=lerp(ctrl[i],front(x,ctrl[i][1],H*.03),.8*t)}}
 for(let i=1;i<6;i++)if(Array.isArray(offsets?.[i]))for(let k=0;k<3;k++)ctrl[i][k]+=H*clamp(Number(offsets[i][k])||0,-.2,.2);
 return ctrl;
}
export function keepExterior(points,meta,clearance){const [cx,,cz]=meta.center,H=meta.head_height;return points.map((p,i)=>{if(!i)return p;const a=Math.atan2(p[0]-cx,p[2]-cz),r=Math.hypot(p[0]-cx,p[2]-cz),min=clearance(a,p[1])+.005*H;if(r>=min)return p;return [cx+Math.sin(a)*min,p[1],cz+Math.cos(a)*min]})}
export function braidCrossing(t,lane,cycles,sign=1){const u=clamp(t,0,1)*cycles*2+lane*2/3;return [Math.sin(Math.PI*u)*sign,Math.sin(2*Math.PI*u+.5*Math.PI)*sign]}

