// Deterministic 2D field definition; no GLB or runtime side effects.
export function createField(mainland,islands,network={roads:[],rivers:[]}){
 const sectors=[...mainland.sectors,...islands.islands.flatMap(i=>i.sectors)];
 const by=new Map(sectors.map(s=>[s.x+','+s.z,s]));
 const byId=new Map(sectors.map(s=>[s.id,s]));
 const get=(x,z)=>by.get(x+','+z);
 const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
 function vertex(x,z){
  const sx=Math.floor(x/120),sz=Math.floor(z/90);
  const candidates=[];
  for(let a=sx-1;a<=sx;a++)for(let b=sz-1;b<=sz;b++){
   const s=get(a,b);if(s&&x>=a*120&&x<=(a+1)*120&&z>=b*90&&z<=(b+1)*90&&s.stageId&&s.terrainMode!=='highland-excavation')candidates.push(s);
  }
  if(candidates.length)return candidates[0].elevationM;
  const u=x/120-.5,v=z/90-.5,i=Math.floor(u),j=Math.floor(v),f=u-i,g=v-j;
  const h=(a,b)=>get(a,b)?.elevationM??0;
  let base=(1-f)*(1-g)*h(i,j)+f*(1-g)*h(i+1,j)+(1-f)*g*h(i,j+1)+f*g*h(i+1,j+1);
  let nearest=Infinity,target=base;
  for(let a=sx-1;a<=sx+1;a++)for(let b=sz-1;b<=sz+1;b++){
   const s=get(a,b);if(!s?.stageId||s.terrainMode==='highland-excavation')continue;
   const dist=Math.hypot(x-clamp(x,a*120,(a+1)*120),z-clamp(z,b*90,(b+1)*90));
   if(dist<nearest){nearest=dist;target=s.elevationM}
  }
  const t=clamp(nearest/60,0,1),blend=t*t*(3-2*t);
  let result=target+(base-target)*blend;
  const host=get(sx,sz);
  if(host?.terrainMode==='highland-excavation'){
   const lx=x-sx*120,lz=z-sz*90;
   const weight=clamp(Math.min(lx,120-lx,lz,90-lz)/12,0,1);
   const w=weight*weight*(3-2*weight);
   result=result*(1-w)+(host.elevationM+24)*w;
  }
  return Math.round(clamp(result,0,2400)*1000)/1000;
 }
 const links=new Map();
 for(const [kind,routes] of [['road',network.roads??[]],['river',network.rivers??[]]])for(const route of routes)for(let k=0;k<route.sectors.length;k++){
  const id=route.sectors[k],s=byId.get(id);if(!s)continue;
  const list=links.get(id)??[];links.set(id,list);
  for(const n of [route.sectors[k-1],route.sectors[k+1]]){const q=byId.get(n);if(q)list.push({kind,x:60+(q.x-s.x)*60,z:45+(q.z-s.z)*45});}
 }
 function distance(x,z,p){const dx=p.x-60,dz=p.z-45,t=clamp(((x-60)*dx+(z-45)*dz)/(dx*dx+dz*dz||1),0,1);return Math.hypot(x-60-t*dx,z-45-t*dz)}
 function cell(s,x,z,cornerHeights){
  if(!Number.isInteger(x)||!Number.isInteger(z)||x<0||x>=120||z<0||z>=90)throw RangeError('cell');
  const X=s.x*120+x,Z=s.z*90+z;
  const h=cornerHeights??[vertex(X,Z),vertex(X+1,Z),vertex(X+1,Z+1),vertex(X,Z+1)];
  const dx=(h[1]+h[2]-h[0]-h[3])/8,dz=(h[2]+h[3]-h[0]-h[1])/8;
  const angle=Math.atan(Math.hypot(dx,dz))*180/Math.PI;
  const elevation=h.reduce((a,b)=>a+b,0)/4;
  const noise=((Math.imul(X,73856093)^Math.imul(Z,19349663))>>>0)%100;
  let tileId=s.terrainMode==='highland-excavation'?'P1_PLATEAU_V1':s.stageId?'P1_GRASS_SOIL_V1':elevation>=1800?'P1_SNOW_ROCK_V1':angle>=45?'P1_CLIFF_SLOPE_V1':elevation>=1000?(noise<25?'P1_GRASS_ROCK_V1':'P1_MOUNTAIN_PASS_V1'):elevation>=300?(noise<35?'P1_FOREST_GRASS_V1':'P1_PLATEAU_V1'):elevation<20?'P1_COAST_INLAND_V1':noise<20?'P1_FOREST_GRASS_V1':'P1_GRASS_SOIL_V1';
  const baseTileId=tileId;
  const paths=links.get(s.id)??[];
  const road=!s.stageId&&paths.some(p=>p.kind==='road'&&distance(x+.5,z+.5,p)<=1.5);
  const river=!s.stageId&&paths.some(p=>p.kind==='river'&&distance(x+.5,z+.5,p)<=1);
  if(road&&river)tileId='P1_BRIDGE_V1';else if(river)tileId='P1_STREAM_V1';else if(road)tileId='P1_ROAD_GRAVEL_V1';
  return {baseTileId,road,river,roadWidthM:road?12:0,riverWidthM:river?8:0,riverDepthM:river?1.2:0,bridgeDeckHeightM:road&&river?Math.max(...h)+0.5:null,roadGradeWarning:road&&angle>15,tileId,x,z,cornerHeightsM:h,baseHeightM:Math.min(...h),slopeAngleDeg:angle,slopeGrade:angle<.001?0:angle<=15?1:angle<=30?2:3,slopeDirectionDeg:(Math.atan2(dx,-dz)*180/Math.PI+360)%360,sideAngleDeg:90,stageId:s.stageId,season:'spring',burnProgress:0,damageProgress:0};
 }
 return {sectors,vertex,cell};
}

