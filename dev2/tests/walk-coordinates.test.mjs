import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {
 WALK_BUILD,WORLD,TAU,normalizeBearing,bearingOf,basis,worldFromInput,inputVector,
 stepPosition,modelRotationY,cameraPose,radarHeading,radarVector,radarPoint,
 radarArrowAngle,sectorAt,sectorCenter,bearingLabel,retireLegacyMovementOverrides
} from '../ui/walk-coordinates.mjs';
const near=(a,b,msg='')=>assert.ok(Math.abs(a-b)<1e-7,msg+' '+a+' != '+b);
const angle=(a,b)=>{near(Math.sin(a),Math.sin(b));near(Math.cos(a),Math.cos(b))};
const bounds={minX:2,maxX:10238,minZ:2,maxZ:5118};
const origin={x:5120,z:2560,heading:0};
const dirs=[[0,-1],[1,-1],[1,0],[1,1],[0,1],[-1,1],[-1,0],[-1,-1]];
// Explicit world anchors: north decreases Z and east increases X. These
// expectations deliberately do not depend on the production basis function.
test('world cardinal bearings, 2D north-up and r25 north-south regression',()=>{
 const cardinals=[[0,0,-1,'北'],[Math.PI/2,1,0,'東'],[Math.PI,0,1,'南'],[Math.PI*1.5,-1,0,'西']];
 for(const [h,x,z,label] of cardinals){
  const f=worldFromInput(1,0,h);near(f.x,x);near(f.z,z);
  angle(bearingOf(x,z),h);assert.equal(bearingLabel(h),label);
  let p=radarVector(x,z,0);near(p.x,x);near(p.y,z);
 }
 assert.ok(radarPoint(0,-100,0,0,1,300,300,0).y<150);
 assert.ok(radarPoint(0,100,0,0,1,300,300,0).y>150);
});
for(let cameraIndex=0;cameraIndex<8;cameraIndex++){
 test('8-direction movement, body, camera and radar at camera bearing '+cameraIndex*45+'°',()=>{
  const view=cameraIndex*Math.PI/4;
  for(let directionIndex=0;directionIndex<8;directionIndex++){
   const [sx,sy]=dirs[directionIndex],input=inputVector(sx,sy),expectedHeading=view+directionIndex*Math.PI/4;
   const m=stepPosition(origin,input,view,32,.25,bounds);
   assert.equal(m.moving,true);
   near(m.dx,8*Math.sin(expectedHeading));near(m.dz,-8*Math.cos(expectedHeading));angle(m.heading,expectedHeading);
   // Camera heading-up radar projects the actual displacement in the same
   // direction as the joystick; far radar always projects north-up.
   const r=radarVector(m.dx,m.dz,radarHeading('near',view));
   near(r.x,sx*8/Math.hypot(sx,sy));near(r.y,sy*8/Math.hypot(sx,sy));
   const northUp=radarVector(m.dx,m.dz,radarHeading('far',view));near(northUp.x,m.dx);near(northUp.y,m.dz);
   const a=radarArrowAngle(m.heading,view);near(Math.sin(a),r.x/8);near(-Math.cos(a),r.y/8);
   // Independently apply the standard Three.js right-handed Y rotation to
   // each possible model forward axis, including the registered +Z model.
   for(const localDeg of [0,90,180,270]){
    const local=localDeg*Math.PI/180,fx=Math.sin(local),fz=-Math.cos(local);
    const ry=modelRotationY(m.heading,localDeg);
    const worldX=Math.cos(ry)*fx+Math.sin(ry)*fz;
    const worldZ=-Math.sin(ry)*fx+Math.cos(ry)*fz;
    near(worldX,m.dx/8);near(worldZ,m.dz/8);
   }
   const camera=cameraPose(m.x,m.z,100,view,7,.15);
   const cameraDX=camera.target.x-camera.position.x,cameraDZ=camera.target.z-camera.position.z;
   angle(bearingOf(cameraDX,cameraDZ),view);
   const cameraScreenRight={x:-cameraDZ/9,z:cameraDX/9};
   near((m.dx*cameraScreenRight.x+m.dz*cameraScreenRight.z)/8,sx/Math.hypot(sx,sy));
  }
 });
}
test('zero/dead zone, mixed keys, clamping and no diagonal speed boost',()=>{
 const idle=inputVector(.02,-.02,0,0,.08);
 assert.deepEqual(idle,{forward:0,right:0,magnitude:0});
 assert.equal(inputVector(0,-.08,0,0,.08).magnitude,0);
 const stopped=stepPosition({...origin,heading:Math.PI/2},idle,0,32,.1,bounds);
 assert.equal(stopped.moving,false);near(stopped.x,origin.x);near(stopped.z,origin.z);near(stopped.heading,Math.PI/2);
 const diagonal=inputVector(1,-1,1,1);near(Math.hypot(diagonal.forward,diagonal.right),1);
 assert.equal(diagonal.magnitude,1);
 assert.equal(inputVector(0,1,1,0).magnitude,0);
 const half=stepPosition(origin,inputVector(.5,0),0,32,1,bounds);near(half.dx,16);near(half.dz,0);
 const blocked=stepPosition({x:2,z:2,heading:Math.PI},inputVector(0,-1),0,32,1,bounds);
 assert.equal(blocked.moving,false);angle(blocked.heading,Math.PI);
 const edge=stepPosition({x:2,z:10,heading:Math.PI},inputVector(-1,1),0,32,1,bounds);
 assert.equal(edge.moving,true);near(edge.dx,0);assert.ok(edge.dz>0);angle(edge.heading,Math.PI);
});
test('camera orbit keeps body stationary; next forward follows new view, no feedback loop',()=>{
 const h=normalizeBearing(-Math.PI/2);
 const idle=stepPosition(origin,inputVector(0,0),h,32,.05,bounds);angle(idle.heading,0);
 const first=stepPosition(idle,inputVector(0,-1),h,32,1,bounds);near(first.dx,-32);near(first.dz,0);
 let p=origin;for(let i=0;i<50;i++)p=stepPosition(p,inputVector(1,0),0,32,.05,bounds);
 near(p.x-origin.x,80);near(p.z,origin.z);angle(p.heading,Math.PI/2);
 const reverse=stepPosition(p,inputVector(-1,0),0,32,1,bounds);near(reverse.dx,-32);angle(reverse.heading,Math.PI*1.5);
});
test('full 800 sectors preserve 2D/world selection and radar orientation',()=>{
 const sectors=JSON.parse(readFileSync(new URL('../erindor-800-sectors.json',import.meta.url))).sectors;
 assert.equal(sectors.length,800);
 assert.equal(new Set(sectors.map(s=>s.id)).size,800);
 assert.equal(new Set(sectors.map(s=>s.index.join(','))).size,800);
 for(const s of sectors){
  const [sx,sz]=s.index,center=sectorCenter(sx,sz);
  assert.ok(sx>=0&&sx<WORLD.columns&&sz>=0&&sz<WORLD.rows);
  assert.deepEqual(sectorAt(center.x,center.z),s.index);
  const pos=radarPoint(center.x,center.z,0,0,1,0,0,0);
  near(pos.x,center.x);near(pos.y,center.z);
 }
 const c=sectorCenter(20,10),n=sectorCenter(20,9),e=sectorCenter(21,10);
 assert.ok(n.z<c.z);assert.ok(e.x>c.x);
 const p=radarPoint(n.x,n.z,c.x,c.z,.1,160,145,0);near(p.x,80);assert.ok(p.y<72.5);
 const eastUp=radarPoint(n.x,n.z,c.x,c.z,.1,160,145,Math.PI/2);assert.ok(eastUp.x<80);near(eastUp.y,72.5);
 assert.deepEqual(sectorAt(-1,-2),[0,0]);assert.deepEqual(sectorAt(99999,99999),[39,19]);
});
test('model orientation is explicit, storage overrides cannot mirror axes',()=>{
 const c=JSON.parse(readFileSync(new URL('../characters/character-master.json',import.meta.url))).characters;
 assert.ok(c.length>0);
 for(const a of c)assert.ok(Number.isFinite(a.model.localForwardHeadingDeg));
 assert.throws(()=>modelRotationY(0,undefined),/missing/);
 const store=new Map([['sr-commander-control-test','action'],['sr-commander-avatar-test','avatar'],['sr-commander-movement-test','{"horizontalSign":-1,"verticalSign":-1}']]);
 const storage={removeItem:key=>store.delete(key),setItem:(k,v)=>store.set(k,v)};
 retireLegacyMovementOverrides(storage);assert.equal(store.get('sr-commander-movement-schema'),'4');
 assert.equal(store.has('sr-commander-movement-test'),false);
 assert.equal(store.get('sr-commander-control-test'),'action');assert.equal(store.get('sr-commander-avatar-test'),'avatar');
 retireLegacyMovementOverrides({removeItem:()=>{throw Error('unavailable')}});
});
test('actual runtime links to coordinate functions, no secondary matrix/sign path',()=>{
 const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
 const walk=read('erindor-walk-prototype.html'),map=read('erindor-2d.html'),world=read('world-management.html'),settings=read('control-action-bindings.html');
 assert.ok(walk.includes(WALK_BUILD));assert.ok(walk.includes('操作再設計r26'));
 for(const s of ['inputVector(avatarDownTimer>0||!playerVitals.alive?0:stickX','stepPosition({x,z,heading:bodyHeading}','modelRotationY(bodyHeading,localForwardHeadingDeg)','cameraPose(x,z,avatarGroundY??h,viewHeading','radarHeading(radarMode,viewHeading)','radarPoint(x,z,centerX,centerZ','sectorAt(x,z)','retireLegacyMovementOverrides(localStorage)','avatarRoot.add(commander)','keys.clear()'])assert.ok(walk.includes(s),s);
 for(const s of ['movementFromStick','avatarModelOffset','headingFromVector','h/2-dz','commander.rotation.y=','camera.rotation.y=','horizontalSign','verticalSign'])assert.ok(!walk.includes(s),s);
 assert.equal((walk.match(/camera\.lookAt\(/g)||[]).length,1);
 assert.ok(map.includes('sectorCenter(selection.x,selection.z)'));assert.ok(map.includes('select(...sectorAt'));
 assert.ok(world.includes('sectorCenter(...row.index)'));assert.ok(settings.includes('retireLegacyMovementOverrides(localStorage)'));
 assert.ok(!settings.includes('id="horizontal-sign"'));assert.ok(!settings.includes('id="vertical-sign"'));
 const bindings=JSON.parse(read('characters/commander-control-bindings.json')),ui=JSON.parse(read('ui/ui-master.json'));
 assert.equal(bindings.schemaVersion,4);assert.equal(ui.components.radar.orientation,'near_camera_up_far_north_up');assert.equal(ui.components.cameraControl.restoreYawToCharacterFacing,false);
 for(const p of Object.values(bindings.profiles)){assert.equal(p.movement.coordinateContract,WALK_BUILD);assert.ok(!('horizontalSign' in p.movement));assert.ok(!('verticalSign' in p.movement));}
});

// The model bounds are read during awaited initialization; lexical state must exist first.
test('avatar camera height is initialized before model bounds calibration',()=>{
 const walk=readFileSync(new URL('../erindor-walk-prototype.html',import.meta.url),'utf8');
 const declaration=walk.indexOf('let avatarNeckHeightM=');
 const calibration=walk.indexOf('avatarNeckHeightM=Math.max');
 assert.ok(declaration>=0&&calibration>declaration,'model loading must not hit a temporal dead zone');
 assert.equal((walk.match(/let avatarNeckHeightM=/g)||[]).length,1);
});

test('radar double tap uses event timestamps and captures pointer releases',()=>{
 const walk=readFileSync(new URL('../erindor-walk-prototype.html',import.meta.url),'utf8');
 assert.ok(walk.includes('const now=e.timeStamp;const elapsed=now-lastRadarTap'));
 assert.ok(walk.includes('elapsed>=0&&elapsed<650'));
 assert.ok(walk.includes('radarPanel.setPointerCapture(e.pointerId)'));
});

test('layer 3 registered vegetation uses spatial instancing with real frustum bounds',()=>{
 const walk=readFileSync(new URL('../erindor-walk-prototype.html',import.meta.url),'utf8');
 assert.ok(walk.includes('for(const site of sites)'));
 assert.ok(walk.includes('Math.floor(site.x/size)'));
 assert.ok(walk.includes('new THREE.InstancedMesh(node.geometry,node.material,batch.length)'));
 assert.ok(walk.includes('instanced.computeBoundingSphere()'));
 assert.ok(walk.includes('instanced.frustumCulled=true'));
 assert.ok(!walk.includes('instanced.frustumCulled=false;scene.add(instanced)'));
});
