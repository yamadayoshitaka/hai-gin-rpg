// Shared edge samples at full cell resolution; coarse interior uses a fan per boundary patch.
export function stitchedScenery(field,sector,step=10,vertexHeight=null){
 if(!Number.isInteger(step)||step<1||120%step||90%step)throw RangeError('step');
 const positions=[],indices=[],ids=new Map();
 const vertex=(x,z)=>{const key=x+','+z;if(ids.has(key))return ids.get(key);const i=positions.length/3;positions.push(x*4,(vertexHeight?.(sector,x,z)??field.vertex(sector.x*120+x,sector.z*90+z)),z*4);ids.set(key,i);return i};
 for(let z=0;z<90;z+=step)for(let x=0;x<120;x+=step){
 const ring=[];const edge=(a,b,dx,dz,n)=>{for(let k=0;k<n;k++)ring.push(vertex(a+dx*k/n,b+dz*k/n))};
 edge(x,z,0,step,x===0?step:1);edge(x,z+step,step,0,z+step===90?step:1);edge(x+step,z+step,0,-step,x+step===120?step:1);edge(x+step,z,-step,0,z===0?step:1);
 const c=vertex(x+step/2,z+step/2);for(let i=0;i<ring.length;i++)indices.push(c,ring[i],ring[(i+1)%ring.length]);
 }
 return {positions,indices,origin:[sector.x*480,0,sector.z*360],collision:false};
}
