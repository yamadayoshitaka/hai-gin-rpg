// Build foliage cards from supplied observed positions and local axes.
export function treeFoliageMesh(cards){
 const positions=[],indices=[],uv=[],evidence=[];
 for(const c of cards){const vectors=[c.center,c.right,c.up];if(vectors.some(v=>!Array.isArray(v)||v.length!==3||!v.every(Number.isFinite))||!c.evidence)throw Error('Invalid foliage observation');const [p,r,u]=vectors;const cross=[r[1]*u[2]-r[2]*u[1],r[2]*u[0]-r[0]*u[2],r[0]*u[1]-r[1]*u[0]];if(Math.hypot(...cross)<1e-8)throw Error('Degenerate card');const base=positions.length/3;for(const [a,b] of [[-1,-1],[1,-1],[1,1],[-1,1]])positions.push(...p.map((v,i)=>v+a*r[i]+b*u[i]));indices.push(base,base+1,base+2,base,base+2,base+3);uv.push(0,0,1,0,1,1,0,1);evidence.push(c.evidence);}
 return {positions,indices,uv,evidence,status:'candidate',doubleSided:true};
}
