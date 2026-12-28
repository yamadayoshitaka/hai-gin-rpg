// Interior cavity boundary mesh. Coordinates local to independent stage.
export function excavatedInterior(stage,placements){
 const floor=stage.floorElevationM,ceiling=floor+stage.wallHeightM,s=stage.cellSizeM;
 const cells=new Set(placements.filter(p=>p.layer===0).map(p=>p.x+','+p.z));
 const positions=[],indices=[];
 function quad(a,b,c,d){const i=positions.length/3;positions.push(...a,...b,...c,...d);indices.push(i,i+1,i+2,i,i+2,i+3)}
 for(const key of cells){const [x,z]=key.split(',').map(Number),a=x*s,b=z*s;
 quad([a,floor,b],[a,floor,b+s],[a+s,floor,b+s],[a+s,floor,b]);
 quad([a,ceiling,b],[a+s,ceiling,b],[a+s,ceiling,b+s],[a,ceiling,b+s]);
 const edges=[[0,-1,[a,b],[a+s,b]],[1,0,[a+s,b],[a+s,b+s]],[0,1,[a+s,b+s],[a,b+s]],[-1,0,[a,b+s],[a,b]]];
 for(const [dx,dz,p,q] of edges){if(cells.has((x+dx)+','+(z+dz)))continue;
 if(Math.abs(x-stage.entrance.x)<=1&&z===stage.entrance.z+1&&dz===1)continue;
 quad([p[0],floor,p[1]],[q[0],floor,q[1]],[q[0],ceiling,q[1]],[p[0],ceiling,p[1]]);
 }
 }
 return {positions,indices,collision:{positions:[...positions],indices:[...indices]},status:'interior-only-portal-alignment-pending'};
}
