// Bounded local A* for patrol/investigation. The host supplies the live collision
// predicate (including destruction); no diagonal corner-cutting or teleport.
export function planLocalRoute(start,goal,walkable,{cell=1,budget=240}={}){
 if(!Number.isFinite(cell)||cell<=0||!Number.isFinite(budget)||budget<=0||!start?.every(Number.isFinite)||!goal?.every(Number.isFinite)||start.length!==2||goal.length!==2)return [];
 const key=(x,z)=>x+','+z,origin=start.map(v=>Math.round(v/cell)),target=goal.map(v=>Math.round(v/cell));
 const heuristic=(x,z)=>Math.abs(x-target[0])+Math.abs(z-target[1]);
 const first={x:origin[0],z:origin[1],g:0,parent:null};const open=[first],costs=new Map([[key(first.x,first.z),0]]);let best=first;
 for(let i=0;i<budget&&open.length;i++){
  open.sort((a,b)=>a.g+heuristic(a.x,a.z)-b.g-heuristic(b.x,b.z));const n=open.shift();if(n.g!==costs.get(key(n.x,n.z)))continue;
  if(heuristic(n.x,n.z)<heuristic(best.x,best.z))best=n;
  if(n.x===target[0]&&n.z===target[1]){best=n;break;}
  for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1]]){
   const x=n.x+dx,z=n.z+dz,k=key(x,z),g=n.g+1;
   if((costs.get(k)??Infinity)<=g||!walkable(x*cell,z*cell)||!walkable((x+n.x)*cell/2,(z+n.z)*cell/2))continue;
   costs.set(k,g);open.push({x,z,g,parent:n});
  }
 }
 if(best===first)return [];
 const result=[];for(let n=best;n.parent;n=n.parent)result.unshift([n.x*cell,n.z*cell]);return result;
}
