import master from '../../map-studio/materials.json' with {type:'json'};
// Rapier-backed candidate mechanics. All points are GLB/Three Y-up metres.
// Shared physical kernel, no master writes or production approval.
export const materialClass=id=>{const m=String(id||'').toUpperCase();return m.includes('WOOD')?'WOOD':m.includes('METAL')||m.includes('IRON')||m.includes('BRASS')?'METAL':m.includes('GLASS')?'GLASS':m.includes('FABRIC')||m.includes('SKIN')||m.includes('LEATHER')?'FABRIC':'STONE'};
const f=Object.fromEntries(master.materials.map(m=>[m.id,m.friction]));const combustible=id=>master.materials.find(m=>m.id===materialClass(id))?.combustible===true;
const v=(x=0,y=0,z=0)=>({x,y,z}),q0={x:0,y:0,z:0,w:1};
const speed=a=>Math.hypot(a.x,a.y,a.z);
export function createPhysics(R,{parts,domain='object',id='candidate',floor='STONE',onEvent=()=>{}}){
 if(!parts?.length||parts.length>256)throw Error('1–256 collider parts required');
 const world=new R.World(v(0,-9.81,0));world.timestep=1/60;
 const queue=new R.EventQueue(true),map=new Map(),pieces=new Map();
 let main,ground,held=false,drag=false,heat=0,burning=false,elapsed=0,lastDrag=0,disposed=false,material=parts[0].materialId;
 const isMovable=domain==='object'||domain==='person';
 const groundBody=world.createRigidBody(R.RigidBodyDesc.fixed().setTranslation(0,-.10,0));
 ground=world.createCollider(R.ColliderDesc.cuboid(40,.10,40).setFriction(f[floor]??.78).setRestitution(.12),groundBody);
 const center=parts.reduce((m,p)=>Math.min(m,p.center.y-p.half.y),Infinity);
 const base=v(0,-center+.025,0);
 const desc=isMovable?R.RigidBodyDesc.dynamic():R.RigidBodyDesc.fixed();
 main=world.createRigidBody(desc.setTranslation(base.x,base.y,base.z).setLinearDamping(.22).setAngularDamping(.6).setCcdEnabled(isMovable));
 const event=(eventId,partId,energyJ=0,at=main.translation(),speedMps=0)=>{const p=partId?parts.find(x=>x.id===partId):null;onEvent({eventId,objectId:id,instanceId:id,partId,materialId:p?.materialId||material,contactMaterialId:floor,positionM:[at.x,at.y,at.z],energyJ,speedMps})};
 function attach(p,body,local=true){
  if(![p.center.x,p.center.y,p.center.z,p.half.x,p.half.y,p.half.z,p.massKg].every(Number.isFinite)||Math.min(p.half.x,p.half.y,p.half.z,p.massKg)<=0)throw Error('invalid collider '+p.id);
  let d;
  if(p.vertices&&p.indices&&domain==='map_tile'){d=R.ColliderDesc.trimesh(Float32Array.from(p.vertices),Uint32Array.from(p.indices));}
  else d=R.ColliderDesc.cuboid(p.half.x,p.half.y,p.half.z);
  if(!d)throw Error('invalid collider shape');
  if(local&&!p.vertices)d.setTranslation(p.center.x,p.center.y,p.center.z).setRotation(p.rotation||q0);
  d.setMass(p.massKg).setFriction(f[materialClass(p.materialId)]).setRestitution(.16).setActiveEvents(R.ActiveEvents.COLLISION_EVENTS);
  const c=world.createCollider(d,body);map.set(c.handle,p.id);return c;
 }
 const colliders=new Map(parts.map(p=>[p.id,attach(p,main)]));
 let impactSpeed=new Map();
 function detach(id,pose){
  if(pieces.has(id)||!colliders.has(id))return false;
  const p=parts.find(x=>x.id===id);const c=colliders.get(id);
  const t=pose?.position||c.translation(),rot=pose?.rotation||c.rotation();
  world.removeCollider(c,true);map.delete(c.handle);colliders.delete(id);
  const body=world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(t.x,t.y,t.z).setRotation(rot).setCcdEnabled(true).setLinearDamping(.12));
  const pc=attach({...p,center:v(),rotation:q0,vertices:null,indices:null},body,false);body.setLinvel(main.linvel(),true);
  pieces.set(id,{body,collider:pc});event('part_break',id,0,t);
  if(!colliders.size){main.setBodyType(R.RigidBodyType.Fixed,true);event('assembly_collapse');}
  return true;
 }
 function action(name,arg={}){
  if(disposed)return false;
  if(name==='break'){if(domain==='map_tile')return false;return detach(arg.partId||[...colliders.keys()].at(-1),arg.pose);}
  if(name==='collapse'){if(domain==='map_tile')return false;for(const id of [...colliders.keys()])detach(id,arg.poses?.[id]);return true;}
  if(name==='burn'){if(domain==='map_tile'||!parts.some(p=>combustible(p.materialId)))return false;burning=!burning;if(burning)event('burn_loop');else event('burn_stop');return true;}
  if(!isMovable||!colliders.size)return false;
  if(name==='lift'){drag=false;event('drag_end');held=true;main.setBodyType(R.RigidBodyType.KinematicPositionBased,true);main.setNextKinematicTranslation(v(main.translation().x,Math.max(base.y+1.2,main.translation().y),main.translation().z));event('lift');return true;}
  if(name==='drop'){if(!held)return false;held=false;main.setBodyType(R.RigidBodyType.Dynamic,true);main.setLinvel(v(),true);event('place');return true;}
  if(name==='drag'){if(held)return false;drag=!drag;event(drag?'drag_start':'drag_end');return true;}
  if(name==='push'||name==='throw'||name==='strike'){held=false;drag=false;event('drag_end');main.setBodyType(R.RigidBodyType.Dynamic,true);const m=main.mass();main.applyImpulse(v(m*(name==='throw'?3.5:name==='strike'?2.4:1.6),m*(name==='throw'?3.5:.2),0),true);if(name==='strike')event('impact',null,.5*m*2.4**2,main.translation(),2.4);return true;}
  return false;
 }
 function step(){
  if(disposed)return;
  elapsed+=1/60;
  if(drag&&isMovable){let m=main.mass();const vel=main.linvel();main.applyImpulse(v(m*Math.max(0,1.2-vel.x)*.30,0,0),true);if(elapsed-lastDrag>.25){event('drag_loop',null,0,main.translation(),speed(vel));lastDrag=elapsed;}}
  impactSpeed=new Map([[main.handle,speed(main.linvel())],...[...pieces.values()].map(p=>[p.body.handle,speed(p.body.linvel())])]);
  world.step(queue);
  queue.drainCollisionEvents((a,b,started)=>{if(!started||a!==ground.handle&&b!==ground.handle)return;const h=a===ground.handle?b:a;const partId=map.get(h);if(!partId)return;const body=pieces.get(partId)?.body||main,s=impactSpeed.get(body.handle)||0;if(s>.45)event('impact',partId,.5*body.mass()*s*s,body.translation(),s);});
  if(burning){heat=Math.min(1,heat+1/480);if(heat===1){burning=false;for(const id of [...colliders.keys()])if(combustible(parts.find(p=>p.id===id).materialId))detach(id);event('burn_collapse');event('burn_stop');}}
 }
 return {world,main,pieces,colliders,base,step,action,syncStaticPart(id,pose){if(isMovable||domain==="map_tile"||!colliders.has(id))return;const c=colliders.get(id),t=main.translation();c.setTranslationWrtParent(v(pose.position.x-t.x,pose.position.y-t.y,pose.position.z-t.z));c.setRotationWrtParent(pose.rotation);},get heat(){return heat},get burning(){return burning},get held(){return held},get dragging(){return drag},setPartMaterial(id,mid){const p=parts.find(p=>p.id===id),c=colliders.get(id)||pieces.get(id)?.collider;if(!p||!c||!master.materials.some(m=>m.id===mid))return false;p.materialId=mid;c.setFriction(f[mid]);if(parts[0]===p)material=mid;return true;},setFloor(id){floor=id;ground.setFriction(f[id]??.78)},dispose(){if(disposed)return;disposed=true;queue.free();world.free()}};
}
