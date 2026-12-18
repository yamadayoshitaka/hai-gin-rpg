export function treeBranchMesh(part,segments=12){
 if(!Number.isInteger(segments)||segments<3||segments>64||!Array.isArray(part.points)||part.points.length<2)throw Error('Invalid branch');
 const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>{const n=Math.hypot(...a);if(!n)throw Error('Degenerate path');return a.map(v=>v/n)};
 const positions=[],indices=[];let previous=null;
 for(let j=0;j<part.points.length;j++){const {position:p,radius:r}=part.points[j];if(!Array.isArray(p)||p.length!==3||!p.every(Number.isFinite)||!Number.isFinite(r)||r<=0)throw Error('Invalid point');const t=unit(sub(part.points[Math.min(j+1,part.points.length-1)].position,part.points[Math.max(0,j-1)].position));let u=previous?cross(t,cross(previous,t)):cross(t,Math.abs(t[1])<.9?[0,1,0]:[1,0,0]);if(Math.hypot(...u)<1e-8)u=cross(t,Math.abs(t[1])<.9?[0,1,0]:[1,0,0]);u=unit(u);previous=u;const v=cross(t,u);for(let i=0;i<segments;i++){const a=i*2*Math.PI/segments;positions.push(...p.map((x,k)=>x+r*(u[k]*Math.cos(a)+v[k]*Math.sin(a))));}}
 for(let j=0;j<part.points.length-1;j++)for(let i=0;i<segments;i++){const a=j*segments+i,b=j*segments+(i+1)%segments;indices.push(a,b,a+segments,b,b+segments,a+segments);}
 return {positions,indices,partId:part.id,status:'candidate',closed:false};
}
