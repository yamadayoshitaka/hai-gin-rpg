import fs from 'node:fs';
import assert from 'node:assert/strict';
import {bakeBuildings,buildingCollision,buildingGround,buildingBlocked,createBuildingDoorRegistry} from '../../src/product-game/map-studio-buildings.mjs';
const path='data/map-studio/objects.json',original=fs.readFileSync(path,'utf8'),master=JSON.parse(original),ids=['house','house-garden','large-house','shop','tavern','inn','manor','smithy','church'];
const A=n=>'arch-assembly-'+n,P=n=>'arch-part-'+n;
const part=(id,objectId,position,scale=[1,1,1],rotation=[0,0,0])=>({id,objectId,position,scale,rotation});
const bake=o=>{const b=bakeBuildings({buildings:[{id:'test',objectId:o.id,position:[0,0,0],scale:1,yaw:0}]},master);return {b,coll:buildingCollision(b)}};
const report=[];
for(const id of ids){
 const o=master.objects.find(o=>o.id===A(id)),d=o.design;
 d.parts=d.parts.filter(p=>!p.id.startsWith('res-access-'));d.lights=(d.lights??[]).filter(l=>!l.id.startsWith('res-access-'));
 const row={id,stairs:0,doors:0,curtains:0,fixtures:0,unresolved:[]};
 // Repair actual blocking geometry identified by capsule diagnostics.
 if(id==='large-house')for(const [a,b] of [['living-1','living-2'],['living-8','living-9']]){
  const l=d.parts.find(p=>p.id===a),r=d.parts.find(p=>p.id===b),lo=l.position[0]-l.scale[0]/2,hi=r.position[0]+r.scale[0]/2;
  const left=-6.15,right=-4.75;l.position[0]=(lo+left)/2;l.scale[0]=left-lo;r.position[0]=(right+hi)/2;r.scale[0]=hi-right;
 }
 if(id==='shop'){const table=d.parts.find(p=>p.id==='layout-0');table.position[2]=1.4;}
 if(id==='manor'&&!d.parts.some(p=>p.id==='layout-17-right')){
  const wall=d.parts.find(p=>p.id==='layout-17'),right=structuredClone(wall);wall.position[0]=-9.35;wall.scale[0]=3.3;right.id='layout-17-right';right.position[0]=-3.65;right.scale[0]=5.3;d.parts.push(right);
 }

 // For the garden house, original solid rear walls have no window. Cut exact
 // openings and re-use the existing window ASSY; preserve support around them.
 if(id==='house-garden'){
  for(const floor of [0,1]){
   const y=floor?3.5:.25,z=-4.875,original=d.parts.find(p=>p.id==='rear-'+floor);
   if(original){d.parts=d.parts.filter(p=>p!==original);const structural=['0','1','2'].map(i=>o.id+'/garden-window-wall-'+floor+'-'+i);for(const g of o.physics.supportGroups??[])g.faces=g.faces.map(face=>face.flatMap(v=>v===o.id+'/rear-'+floor?structural:[v]));for(const [i,[lo,hi]] of [[-6,-3.0],[-2,2],[3,6]].entries())d.parts.push(part('garden-window-wall-'+floor+'-'+i,P('plaster'),[(lo+hi)/2,y,z],[hi-lo,3,.25]));for(const x of [-2.5,2.5]){d.parts.push(part('garden-window-sill-'+floor+'-'+x,P('plaster'),[x,y,z],[1,1,.25]),part('garden-window-lintel-'+floor+'-'+x,P('plaster'),[x,y+2.2,z],[1,.8,.25]),part('garden-window-'+floor+'-'+x,A('window'),[x,y+1,z]));}}
  }
 }
 // Stair treads are authoritative. Detect each flight by contiguous rises.
 const treads=d.parts.filter(p=>p.objectId===P('stone-deck')&&p.scale[1]===.25&&p.scale[0]===2&&p.scale[2]<=.5&&p.position[1]>=.25).sort((a,b)=>a.position[1]-b.position[1]);
 if(id==='house-garden')for(const t of treads)t.scale[2]=.3;
 const flights=[];for(const t of treads){let f=flights.at(-1);if(!f||Math.abs(t.position[1]-f.at(-1).position[1]-.25)>.001||Math.abs(t.position[0]-f.at(-1).position[0])>.01||Math.abs(t.position[2]-f.at(-1).position[2])>.4){f=[];flights.push(f)}f.push(t)}
 for(const [i,f] of flights.entries()){
  if(f.length<10)continue;
  const first=f[0],last=f.at(-1),[x,y,z]=last.position,top=y+.25,zBack=z-last.scale[2]/2,zFront=first.position[2]+first.scale[2]/2;
  // Preserve existing prior repairs, but replace rail material with non-walkable wood.
  for(const p of d.parts.filter(p=>/^(stair-(post|rail)|upper-opening-)/.test(p.id)))if(p.objectId===P('timber'))p.objectId=P('wood-aged');
  const upper=d.parts.filter(p=>p.objectId===P('timber')&&Math.abs(p.position[1]-y)<.001&&p.scale[1]===.25&&p.scale[0]>=2&&Math.abs(p.position[0]-x)<.1);
  const back=upper.filter(p=>p.position[2]+p.scale[2]/2<=zBack+.05).sort((a,b)=>(b.position[2]+b.scale[2]/2)-(a.position[2]+a.scale[2]/2))[0];
  if(back){const edge=back.position[2]+back.scale[2]/2,gap=zBack-edge;if(gap>.02)d.parts.push(part('res-access-landing-'+i,P('timber'),[x,y,(edge+zBack)/2],[3,.25,gap+.02]));}
  // Add continuous upper-floor shaft guard on the accessible left edge, without
  // cutting off the rear landing. Existing garden and large-house rails remain.
  if(!['house-garden','large-house'].includes(id)){
   for(const [j,t] of f.entries())for(const sign of [-1,1]){
    const [tx,ty,tz]=t.position,xx=tx+sign*.95;
    d.parts.push(part('res-access-stair-post-'+i+'-'+j+'-'+sign,P('wood-aged'),[xx,ty+.25,tz],[.1,.95,.1]),part('res-access-stair-rail-'+i+'-'+j+'-'+sign,P('wood-aged'),[xx,ty+1.1,tz],[.13,.14,.38]));
   }
   const len=zFront-zBack;for(let zz=zBack+.13;zz<zFront;zz+=.38)d.parts.push(part('res-access-edge-post-'+i+'-'+Math.round(zz*100),P('wood-aged'),[x-1.5,top,zz],[.12,.95,.12]));
   d.parts.push(part('res-access-edge-rail-'+i,P('wood-aged'),[x-1.5,top+.87,(zFront+zBack)/2],[.14,.14,len]));
  }
  // Front slab to lower flight start: add a level approach on the start floor
  // when it is above ground and there is an existing slab behind the start.
  if(first.position[1]>.3){const startY=first.position[1],front=d.parts.filter(p=>p.objectId===P('timber')&&Math.abs(p.position[1]+p.scale[1]-startY)<.001&&Math.abs(p.position[0]-x)<.1&&p.position[2]-p.scale[2]/2>=zFront-.05).sort((a,b)=>(a.position[2]-a.scale[2]/2)-(b.position[2]-b.scale[2]/2))[0];if(front){const edge=front.position[2]-front.scale[2]/2,gap=edge-zFront;if(gap>.02)d.parts.push(part('res-access-approach-'+i,P('timber'),[x,startY-.25,(edge+zFront)/2],[3,.25,gap+.02]));}}
  if(i===flights.length-1&&id!=='house-garden'){const frontSlab=d.parts.filter(p=>p.objectId===P('timber')&&Math.abs(p.position[1]-y)<.001&&Math.abs(p.position[0]-x)<.1&&p.position[2]-p.scale[2]/2>=zFront-.05).sort((a,b)=>(a.position[2]-a.scale[2]/2)-(b.position[2]-b.scale[2]/2))[0];if(frontSlab){const edge=frontSlab.position[2]-frontSlab.scale[2]/2;for(let dx=-1.4;dx<=1.4;dx+=.35)d.parts.push(part('res-access-top-post-'+Math.round(dx*100),P('wood-aged'),[x+dx,top,edge],[.12,.95,.12]));d.parts.push(part('res-access-top-rail',P('wood-aged'),[x,top+.87,edge],[3,.14,.14]));}}
  row.stairs++;
 }
 // Use every real registered façade window (not a fictitious opening).
 for(const w of d.parts.filter(p=>p.objectId===A('window'))){if(d.parts.some(p=>p.objectId===A('curtain')&&p.id.includes(w.id)))continue;const [x,y,z]=w.position,side=Math.sign(z)||1;d.parts.push(part('res-access-curtain-'+w.id,A('curtain'),[x,y,z-side*.4],[w.scale[0],.75*w.scale[1],1]));row.curtains++;}
 // Match existing light position to a small ceiling fixture without adding
 // another active light per room. Existing fixtures remain untouched.
 for(const l of d.lights){if(d.parts.some(p=>p.objectId===A('royal-chandelier')&&Math.hypot(p.position[0]-l.position[0],p.position[2]-l.position[2])<.65&&Math.abs(p.position[1]-l.position[1])<.65))continue;const [x,y,z]=l.position;d.parts.push(part('res-access-fixture-'+l.id,A('royal-chandelier'),[x,y+.16,z],[.4,.5,.4]));row.fixtures++;}
 // Locate gaps between adjacent interior wall segments. A door is installed
 // only when both the closed state and the fully opened route can be proven.
 const walls=d.parts.filter(p=>/^(layout|living)-/.test(p.id)&&p.objectId===P('plaster-cracked')&&p.scale[1]>=2.5&&p.scale[2]<=.26&&p.scale[0]>.4);
 const gaps=[];
 for(const a of walls)for(const c of walls){if(a===c||Math.abs(a.position[1]-c.position[1])>.001||Math.abs(a.position[2]-c.position[2])>.001)continue;const left=a.position[0]+a.scale[0]/2,right=c.position[0]-c.scale[0]/2,gap=right-left;if(gap>=.85&&gap<=2.15&&d.mapFeatures.some(f=>f.type==='room'&&Math.abs(f.position[1]-a.position[1])<.01&&Math.abs(f.position[0]-(left+right)/2)<.8&&Math.abs(Math.abs(f.position[2]-a.position[2])-f.size[2]/2)<.6))gaps.push({id:a.id+'-'+c.id,x:(left+right)/2,y:a.position[1],z:a.position[2],gap});}
 if(['shop','smithy'].includes(id)){const f=d.mapFeatures.find(f=>f.type==='entrance');gaps.push({id:'entry',x:f.position[0],y:f.position[1],z:f.position[2]-.25,gap:1.8});}
 for(const g of gaps){
  if(id==='manor'&&g.id==='layout-17-layout-17-right'&&d.parts.some(p=>p.id==='res-access-door-layout-6-layout-7')){d.parts.push(part('res-access-lintel-study-connection',P('plaster-cracked'),[g.x,g.y+2.52,g.z],[g.gap,.73,.2]));continue;}
  if(d.parts.some(p=>p.objectId===A('door')&&Math.hypot(p.position[0]-g.x,p.position[2]-g.z)<.2&&Math.abs(p.position[1]-g.y)<.1))continue;
  const pid='res-access-door-'+g.id;d.parts.push(part(pid,A('door'),[g.x,g.y,g.z],[g.gap*.96,1.2,1]));
  const {b,coll}=bake(o),door=createBuildingDoorRegistry(b).find(d=>d.id.includes('/'+pid+'/'));
  let clear=!!door;
  if(door){const closed=door.state.pose();clear=buildingBlocked(closed.collision,g.x,g.z,g.y,.28,1.75);door.state.toggle();for(let i=0;i<20;i++)door.state.tick(.1,[],()=>true);
   const moved=new Map(door.state.pose().collision.map(p=>[p.path,p])),live=coll.map(p=>moved.get(p.path)??p);
   for(let dz=-.65;dz<=.651;dz+=.1)if(buildingBlocked(live,g.x,g.z+dz,g.y,.28,1.75)||Math.abs(buildingGround(live,g.x,g.z+dz,-Infinity,g.y)-g.y)>.35)clear=false;
  }
  if(clear){row.doors++;if(g.id!=='entry')d.parts.push(part('res-access-lintel-'+g.id,P('plaster-cracked'),[g.x,g.y+2.52,g.z],[g.gap,.73,.2]));}else{d.parts=d.parts.filter(p=>p.id!==pid);row.unresolved.push('door:'+g.id)}
 }
 const {coll}=bake(o);
 for(const [i,f] of flights.entries())if(f.length>=10){let ok=true;for(const t of f){const [x,y,z]=t.position;if(Math.abs(buildingGround(coll,x,z,-Infinity,y+.25)-(y+.25))>.06||buildingBlocked(coll,x,z,y+.25,.28,1.75))ok=false;}
  const t=f.at(-1),[x,y,z]=t.position;for(let dz=.02;dz<=1.2;dz+=.08){if(Math.abs(buildingGround(coll,x,z-dz,-Infinity,y+.25)-(y+.25))>.08||buildingBlocked(coll,x,z-dz,y+.25,.28,1.75))ok=false;}if(!ok)row.unresolved.push('stairs:'+i);
 }
 report.push(row);
}
const output=JSON.stringify(master,null,2)+'\n';
if(process.argv.includes('--check')){assert.equal(output,original,'committed master differs from reproducible batch');assert.ok(report.every(r=>r.unresolved.length===0),JSON.stringify(report));}
if(process.argv.includes('--apply'))fs.writeFileSync(path,output);
console.log(JSON.stringify(report,null,2));
