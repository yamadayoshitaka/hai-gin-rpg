// Runtime adapter for the approved 10x capital plan. Keep the existing castle, river,
// and inner town at their authored elevation; grade the outer districts separately later.
export const TWIN_TOWER_ID='tower_twin_complex_001';
export const TWIN_TOWER_NAME='双塔複合施設';
export function expandCapitalPlan(core,terrain,plots,roads){
 const coreW=core.bounds[1]-core.bounds[0],coreD=core.bounds[3]-core.bounds[2];
 const width=Number(terrain.size.width),depth=Number(terrain.size.depth);
 if(!Number.isFinite(width)||!Number.isFinite(depth)||Math.abs(width*depth/(coreW*coreD)-10)>1e-6)throw Error('Capital expansion area mismatch');
 const bounds=[-width/2,width/2,0,depth],offset=depth/2;
 const outsideCore=(x,z,pad=0)=>x<core.bounds[0]-pad||x>core.bounds[1]+pad||z>core.bounds[3]+pad;
 const tower={id:TWIN_TOWER_ID,x:Math.max(85,core.bounds[1]+28),z:27,rotate:0,expanded:true};
 const extra=plots.filter(p=>Number.isFinite(p.x)&&Number.isFinite(p.z)&&outsideCore(p.x,p.z+offset,12)&&p.z+offset>12&&p.z+offset<depth-12&&Math.abs(p.x)<width/2-12&&Math.hypot(p.x-tower.x,p.z+offset-tower.z)>34)
 .map(p=>({id:p.id,x:p.x,z:p.z+offset,rotate:p.rotation||0,expanded:true,district:p.district,condition:'intact'}));
 const roadPieces=[];
 for(const r of roads){
  const dx=r.b.x-r.a.x,dz=r.b.z-r.a.z,length=Math.hypot(dx,dz),n=Math.ceil(length/12);
  for(let i=0;i<n;i++){const f=(i+.5)/n,x=r.a.x+dx*f,z=r.a.z+dz*f+offset;if(outsideCore(x,z,9)&&Math.abs(x)<width/2&&z>0&&z<depth)roadPieces.push({x,z,length:length/n+.08,width:r.width,yaw:Math.atan2(dx,dz)});}
 }
 // Keep the existing inner gate as a connection between the old and new districts.
 for(let z=core.bounds[3]+6;z<depth-5;z+=12)roadPieces.push({x:0,z,length:12.1,width:8,yaw:0});
 return {...core,bounds,coreBounds:[...core.bounds],objects:[...core.objects,tower,...extra],expandedRoads:roadPieces,expandedTown:true,areaRatio:width*depth/(coreW*coreD),expandedPlots:extra.length};
}

// Castle local Y=0 is absolute elevation 40m. The old inner town and all
// castle floors remain unchanged; only outer streets descend to the datum.
export const CAPITAL_CASTLE_ELEVATION=40;
export function capitalGroundY(x,z,core,pads=[]){
 const d=Math.hypot(Math.max(core[0]-x,0,x-core[1]),Math.max(core[2]-z,0,z-core[3]));
 const u=Math.min(1,d/275);
 const natural=-.16-CAPITAL_CASTLE_ELEVATION*u*u*(3-2*u);
 let chosen=null,weight=0;
 for(const p of pads){
  const b=p.bounds,dist=Math.hypot(Math.max(b[0]-x,0,x-b[1]),Math.max(b[2]-z,0,z-b[3]));
  const a=Math.max(0,1-dist/8),k=a*a*(3-2*a);
  if(k>weight){chosen=p;weight=k;}
 }
 return chosen?natural+(chosen.y-natural)*weight:natural;
}
