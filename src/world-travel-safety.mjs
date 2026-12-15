// Pure helpers shared by terrain seam repair and temporary map travel.
export const containsXZ=(r,x,z,pad=0)=>!!r&&x>=r[0]-pad&&x<=r[1]+pad&&z>=r[2]-pad&&z<=r[3]+pad;
export function groundSealRects(rect,excluded=[],step=2){
 const [x0,x1,z0,z1]=rect;if(!(x1>x0&&z1>z0))return [];
 const cuts=excluded.filter(r=>r[1]>x0&&r[0]<x1&&r[3]>z0&&r[2]<z1);
 // Exact edges avoid slivers at the foundation and stair openings.
 const axis=(lo,hi,edges)=>[...new Set([lo,hi,...Array.from({length:Math.ceil((hi-lo)/step)},(_,i)=>lo+i*step),...edges.filter(v=>v>lo&&v<hi)])].sort((a,b)=>a-b);
 const zs=axis(z0,z1,cuts.flatMap(r=>r.slice(2,4))),out=[],active=new Map();
 for(let j=0;j<zs.length-1;j++){const z=(zs[j]+zs[j+1])/2,intervals=cuts.filter(r=>z>r[2]&&z<r[3]).map(r=>[Math.max(x0,r[0]),Math.min(x1,r[1])]).sort((a,b)=>a[0]-b[0]);let x=x0;const spans=[];for(const [a,b] of intervals){if(a>x)spans.push([x,a]);x=Math.max(x,b);}if(x<x1)spans.push([x,x1]);const next=new Map();for(const [a,b] of spans){const key=a+','+b,prev=active.get(key);if(prev){prev[3]=zs[j+1];next.set(key,prev);}else{const r=[a,b,zs[j],zs[j+1]];out.push(r);next.set(key,r);}}active.clear();for(const [k,r] of next)active.set(k,r);}

 return out;
}
export function travelOffsets(max=12){const out=[[0,0]];for(let r=1;r<=max;r+=1)for(let i=0;i<Math.max(8,Math.ceil(r*4));i++){const a=i*Math.PI*2/Math.max(8,Math.ceil(r*4));out.push([Math.cos(a)*r,Math.sin(a)*r]);}return out;}
export function safeTravelPosition(x,z,check,max=12){if(!Number.isFinite(x)||!Number.isFinite(z))return null;for(const [dx,dz] of travelOffsets(max)){const y=check(x+dx,z+dz);if(Number.isFinite(y))return {x:x+dx,y,z:z+dz};}return null;}
