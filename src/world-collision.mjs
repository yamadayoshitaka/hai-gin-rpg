import {CHUNK,meshHeight,elevation,coastDistance,waterSample} from './world-heightfield.mjs';
export function surfaceHeight(layout,active,x,z,craters=[]){const data=active.get(Math.floor(x/CHUNK)+','+Math.floor(z/CHUNK))?.data;return data?meshHeight(data,x,z):elevation(layout,x,z,craters);}
function segmentDistance(x,z,ax,az,bx,bz){const dx=bx-ax,dz=bz-az,t=Math.max(0,Math.min(1,((x-ax)*dx+(z-az)*dz)/(dx*dx+dz*dz||1)));return Math.hypot(x-ax-t*dx,z-az-t*dz);}
export function treeObstacleDistance(t,x,z){const s=t.scale??1;if(!t.fallen)return Math.hypot(x-t.x,z-t.z)-.24*s;const len=(t.type==='pine'?7:5)*s*.76;return segmentDistance(x,z,t.x,t.z,t.x-Math.cos(t.yaw)*len,t.z+Math.sin(t.yaw)*len)-.24*s;}
export function canWalk(layout,active,from,to,craters=[],radius=.45){
 if(coastDistance(layout,to.x,to.z)>=1||waterSample(layout,to.x,to.z).depth>.65)return false;
 const dist=Math.hypot(to.x-from.x,to.z-from.z);
 const h=surfaceHeight(layout,active,to.x,to.z,craters),old=surfaceHeight(layout,active,from.x,from.z,craters);
 if(Math.abs(h-old)>Math.max(.12,dist*1.2))return false;
 const cx=Math.floor(to.x/CHUNK),cz=Math.floor(to.z/CHUNK);
 for(let i=cx-1;i<=cx+1;i++)for(let j=cz-1;j<=cz+1;j++)for(const t of active.get(i+','+j)?.placements??[]){if(Math.abs(to.x-t.x)>10||Math.abs(to.z-t.z)>10)continue;const next=treeObstacleDistance(t,to.x,to.z);if(next<radius&&next<treeObstacleDistance(t,from.x,from.z))return false;}
 for(let i=cx-1;i<=cx+1;i++)for(let j=cz-1;j<=cz+1;j++)for(const rock of active.get(i+','+j)?.cover?.rocks??[]){if(Math.abs(to.x-rock.x)>3||Math.abs(to.z-rock.z)>3)continue;const next=Math.hypot(to.x-rock.x,to.z-rock.z);if(next<radius+rock.s&&next<Math.hypot(from.x-rock.x,from.z-rock.z))return false;}
 return true;
}
