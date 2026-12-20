// Select lights only for the current position, not all 42 fixtures every frame.
export function worldBuildingLights(baked){
 const out=[];
 for(const p of baked?.placements||[]){
  const c=Math.cos(p.yaw??0),s=Math.sin(p.yaw??0),k=p.scale??1;
  for(const l of baked.definitions[p.objectId]?.lights||[]){
   const [x,y,z]=l.position;
   out.push({...l,id:p.id+'/'+l.id,position:[p.position[0]+k*(c*x+s*z),p.position[1]+k*y,p.position[2]+k*(-s*x+c*z)],range:l.range*k,intensity:l.intensity*k*k});
  }
 }
 return out;
}
export function selectBuildingLights(lights,position,{limit=4,blocked=()=>false}={}){
 return lights.map(l=>({l,d:Math.hypot(...l.position.map((n,i)=>n-position[i]))})).filter(({l,d})=>d<l.range).sort((a,b)=>a.d-b.d||a.l.id.localeCompare(b.l.id)).filter(({l})=>!blocked(l.position,position)).slice(0,limit).map(({l})=>l);
}
export function sceneLightProfile({indoors=false,night=false,weather='clear'}={}){
 if(indoors)return {ambient:night?.28:.48,directional:0}; // indirect fill preserves visibility between authored fixtures; no extra shadow lights.
 return {ambient:night?.55:1.6,directional:night?.25:weather==='clear'?2:.7};
}
export function gameClockMinute(elapsedSeconds,startMinute=720){return ((startMinute+Math.floor(Math.max(0,elapsedSeconds)/5))%1440+1440)%1440;}
