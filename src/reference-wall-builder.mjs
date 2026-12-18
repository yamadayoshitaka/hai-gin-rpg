// Generic rectangular wall decomposition, metres, Y-up; opening x is centre, y is bottom.
export function splitReferenceWall({width,height,thickness,openings=[]}){
 if(![width,height,thickness].every(v=>Number.isFinite(v)&&v>0))throw Error('Invalid wall dimensions');
 const rects=openings.map(o=>{if(![o.x,o.y,o.width,o.height].every(Number.isFinite)||o.width<=0||o.height<=0)throw Error('Invalid opening');const r={l:o.x-o.width/2,r:o.x+o.width/2,b:o.y,t:o.y+o.height};if(r.l< -width/2||r.r>width/2||r.b<0||r.t>height)throw Error('Opening outside wall');return r});
 for(let i=0;i<rects.length;i++)for(let j=0;j<i;j++){const a=rects[i],b=rects[j];if(a.l<b.r&&a.r>b.l&&a.b<b.t&&a.t>b.b)throw Error('Overlapping openings')}
 const xs=[...new Set([-width/2,width/2,...rects.flatMap(r=>[r.l,r.r])])].sort((a,b)=>a-b);
 const parts=[];
 for(let i=1;i<xs.length;i++){const l=xs[i-1],r=xs[i],x=(l+r)/2;const holes=rects.filter(q=>x>q.l&&x<q.r).sort((a,b)=>a.b-b.b);let y=0;const emit=t=>{if(t-y>1e-9)parts.push({position:[x,y,0],scale:[r-l,t-y,thickness],rotation:[0,0,0]})};for(const h of holes){emit(h.b);y=h.t}emit(height)}
 return parts;
}

 // Adapter for integrated reference design JSON; only measured front openings are emitted.
 export function buildReferenceFront(design){
 if(design.units!=='m'||design.axis!=='Y-up')throw Error('Unsupported reference coordinates');
 const e=design.envelope;
 const openings=design.openings.filter(o=>o.wall==='front').map(o=>{
 if(o.anchor!=='bottom center')throw Error('Unsupported opening anchor');
 return {x:o.position[0],y:o.position[1],width:o.size[0],height:o.size[1]};
 });
 return splitReferenceWall({width:e.width,height:e.wallHeight,thickness:e.wallThickness,openings}).map((p,i)=>({...p,id:'reference-front-'+i,objectId:'arch-part-plaster',position:[p.position[0],p.position[1],e.depth/2-e.wallThickness/2]}));
 }
