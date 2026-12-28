// Shared terrain geometry, local coordinates in metres. Input corners NW NE SE SW.
export function terrainBase(cell,{bottomM,exposedEdges=[false,false,false,false]}={}){
 const h=cell.cornerHeightsM;
 if(!Array.isArray(h)||h.length!==4||h.some(v=>!Number.isFinite(v)))throw TypeError('corner heights');
 const bottom=bottomM??Math.min(...h)-4;
 if(!Number.isFinite(bottom)||bottom>Math.min(...h))throw RangeError('bottom');
 const origin=bottom,positions=[],indices=[];
 const top=[[0,h[0]-origin,0],[4,h[1]-origin,0],[4,h[2]-origin,4],[0,h[3]-origin,4]];
 const quad=(a,b,c,d)=>{const n=positions.length/3;positions.push(...a,...b,...c,...d);indices.push(n,n+1,n+2,n,n+2,n+3)};
 quad(top[0],top[3],top[2],top[1]);
 // A closed shared base needs a horizontal underside; internal side faces remain culled.
 quad([0,0,0],[4,0,0],[4,0,4],[0,0,4]);
 for(let e=0;e<4;e++)if(exposedEdges[e]){const a=top[e],b=top[(e+1)%4];quad(a,b,[b[0],0,b[2]],[a[0],0,a[2]])}
 return {originHeightM:origin,positions,indices,collision:{positions:[...positions],indices:[...indices]}};
}
export function cliffWall(a,b,upper,lower){
 if(upper.some((h,i)=>h<lower[i]))throw RangeError('cliff heights');
 return {angleDeg:90,positions:[a[0],upper[0],a[1],b[0],upper[1],b[1],b[0],lower[1],b[1],a[0],lower[0],a[1]],indices:[0,1,2,0,2,3],walkable:false};
}
