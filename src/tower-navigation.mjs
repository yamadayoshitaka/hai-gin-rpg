import {spiralStairProgress} from './spiral-staircase.js';
// Local-space floor support; stair treads are handled by the existing stair collision system.
export function towerDeckSupports(floor,x,z,margin=0){
 const r=Math.hypot(x,z);
 if(r>floor.outerRadius-margin||r<floor.innerRadius+ (floor.innerRadius?margin:0))return false;
 const h=floor.liftOpening;
 if(h&&Math.abs(x-h.x)<h.width/2+margin&&Math.abs(z-h.z)<h.depth/2+margin)return false;
 return true;
}
export function towerGroundAt(towers,x,z,y,{stepHeight=.25,margin=0}={}){
 let best=null;
 for(const t of towers){
 const lx=x-t.x,lz=z-t.z;
 for(const f of t.navigation.floors){
 if(f.y<=y+stepHeight&&towerDeckSupports(f,lx,lz,margin)&&(best===null||f.y>best))best=f.y;
 }
 const stair=t.navigation.stair;
 if(stair?.stair){
 const hit=spiralStairProgress(stair.stair,{x:lx,z:lz});
 if(hit.onTreads&&hit.radius>=stair.stair.innerRadius+margin&&hit.radius<=stair.stair.outerRadius-margin){
 for(const flight of stair.flights){
 const step=flight.steps[Math.min(flight.steps.length-1,Math.floor(hit.progress*flight.steps.length))];
 const h=t.navigation.floors[flight.fromFloor-1].y+step.top;
 if(h<=y+stepHeight&&(best===null||h>best))best=h;
 }
 }
 }
 for(const b of t.navigation.bridges){
 const along=lx*Math.cos(b.angle)+lz*Math.sin(b.angle);
 const across=-lx*Math.sin(b.angle)+lz*Math.cos(b.angle);
 const start=t.navigation.floors[0].outerRadius;
 if(along>=start&&along<=start+b.length+.6&&Math.abs(across)<=1.65-margin&&b.y<=y+stepHeight&&(best===null||b.y>best))best=b.y;
 }
 }
 return best;
}

export function createTowerLiftMotion(lift,{speed=1.5}={}){
 if(!lift?.stops?.length||!(speed>0))throw Error('Invalid lift');
 let y=lift.stops[0].y,target=y;
 return {get y(){return y},get moving(){return y!==target},request(level){const stop=lift.stops.find(s=>s.level===level);if(!stop)return false;target=stop.y;return true},tick(dt){const delta=target-y;y+=Math.sign(delta)*Math.min(Math.abs(delta),speed*Math.max(0,dt));return y},supports(x,z,feetY,margin=0){return Math.abs(x-lift.x)<=lift.width/2-margin&&Math.abs(z-lift.z)<=lift.depth/2-margin&&Math.abs(feetY-y)<=.25}};
}

export function bindTowerLift(tower,{speed=1.5}={}){
 const lift=tower.userData.navigation?.lift;
 const platform=tower.getObjectByName('tower_lift_platform');
 if(!lift||!platform)return null;
 const motion=createTowerLiftMotion(lift,{speed});
 return {request:level=>motion.request(level),tick(dt,localFeet){
 const old=motion.y;
 const riding=localFeet&&motion.supports(localFeet.x,localFeet.z,localFeet.y);
 const y=motion.tick(dt);platform.position.y=y;
 if(riding)localFeet.y+=y-old;
 return {y,riding:Boolean(riding),moving:motion.moving};
 }};
}

export function bindTowerComplexLifts(root,options={}){
 const bindings=root.children.filter(t=>t.userData.navigation?.lift).map(t=>({tower:t,lift:bindTowerLift(t,options)})).filter(b=>b.lift);
 return {request(index,level){return bindings[index]?.lift.request(level)??false},tick(dt,worldFeet){
 root.updateWorldMatrix(true,false);
 return bindings.map(({tower,lift})=>{
 const local=worldFeet?tower.worldToLocal(worldFeet.clone()):null;
 const result=lift.tick(dt,local);
 if(result.riding)tower.localToWorld(local),worldFeet.copy(local);
 return result;
 });
 }};
}

export function bindTowerDetailVisibility(root){
 const groups=[];
 root.traverse(node=>{const m=/^tower_decor_(\d+)$/.exec(node.name);if(m)groups.push({node,floor:Number(m[1]),tower:node.parent});});
 let previous='';
 return function update(worldFeet,band){
 const floors=groups.map(g=>{const p=g.tower.worldToLocal(worldFeet.clone());return Math.round(p.y/(g.tower.userData.towerPlan?.rise??4.8))+1});
 const key=band+':'+floors.join(',');
 if(key===previous)return;previous=key;
 groups.forEach((g,i)=>{g.node.visible=band===0?Math.abs(g.floor-floors[i])<=1:band===1?g.floor===floors[i]:false});
 };
}
