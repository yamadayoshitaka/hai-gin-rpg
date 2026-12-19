// World coordinates in meters; normalized stick input, no run mode.
export function createWorldOverviewMovement(terrain,session,{speed=12,canMove=()=>true,onPosition}={}){
 if(!Number.isFinite(speed)||speed<=0)throw Error('Invalid movement speed');
 const g=terrain.grid,b=terrain.bounds;
 function land(x,z){if(x<b.minX||x>b.maxX||z<b.minZ||z>b.maxZ)return false;const u=Math.max(0,Math.min(g.columns-1,(x-g.origin[0])/g.stepX)),v=Math.max(0,Math.min(g.rows-1,(z-g.origin[1])/g.stepZ)),i=Math.floor(u),j=Math.floor(v),a=u-i,c=v-j,i1=Math.min(i+1,g.columns-1),j1=Math.min(j+1,g.rows-1);return ((g.heightRows[j][i]*(1-a)+g.heightRows[j][i1]*a)*(1-c)+(g.heightRows[j1][i]*(1-a)+g.heightRows[j1][i1]*a)*c)>=0;}
 return Object.freeze({tick(stickX,stickY,dt){const s=session.snapshot();if(s.type!=='world'||s.pending)return s.position;if(![stickX,stickY,dt].every(Number.isFinite)||dt<0)throw Error('Invalid movement input');const norm=Math.max(1,Math.hypot(stickX,stickY)),distance=speed*Math.min(dt,.1),x=s.position[0]+stickX/norm*distance,z=s.position[1]+stickY/norm*distance;if((x!==s.position[0]||z!==s.position[1])&&land(x,z)&&canMove(x,z,s.position)){session.updatePosition([x,z]);onPosition?.([x,z]);}return session.snapshot().position;}});
}
