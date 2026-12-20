import fs from 'node:fs';
import assert from 'node:assert/strict';
import {compileBuilding} from '../../src/product-game/building-compiler.mjs';
import {bakeBuildings,buildingCollision,buildingBlocked,buildingGround} from '../../src/product-game/map-studio-buildings.mjs';
const file='data/map-studio/objects.json',master=JSON.parse(fs.readFileSync(file)),byId=new Map(master.objects.map(o=>[o.id,o]));
const castle=byId.get('arch-assembly-royal-castle'),d=castle.design;
const asset=(n)=>'arch-assembly-'+n;
const part=(id,objectId,position,scale=[1,1,1],rotation=[0,0,0])=>({id,objectId,position,scale,rotation});
const design=parts=>({version:1,units:'m',axis:'Y-up',parts,connections:[],anchors:[],mapFeatures:[]});
const addObj=o=>{assert.ok(!byId.has(o.id),o.id);master.objects.push(o);byId.set(o.id,o)};
const register=(id,name,parts,dimensions,material='masonry-stone')=>{
 const o={...structuredClone(byId.get(asset('lift-landing'))),id,name,dimensions,material,design:design(parts),destructible:false,flammable:false,provenance:{method:'parametric-design',verificationStatus:'unverified',referenceImages:[],measurementRef:null}};
 addObj(o);const compiled=compileBuilding(master,id);o.physics={...o.physics,estimatedVolumeM3:compiled.stats.volumeM3,estimatedMassKg:compiled.stats.massKg,estimatedMassSource:'compiled-component-volume',solidFractionSource:'category-estimate'};return o;
};
const placement={id:'castle',objectId:castle.id,position:[0,0,0],yaw:0,scale:1};
const bake=()=>bakeBuildings({buildings:[placement]},master);
// Re-running removes only previously added, namespaced data, then regenerates.
const oldIDs=new Set(master.objects.filter(o=>/^arch-(?:part|assembly)-royal-(?:shaft-safety|room-fitout)-/.test(o.id)).map(o=>o.id));
d.parts=d.parts.filter(p=>!oldIDs.has(p.objectId));
master.objects=master.objects.filter(o=>!oldIDs.has(o.id));for(const id of oldIDs)byId.delete(id);
const safetyId='arch-part-royal-shaft-safety-iron',panelId=asset('royal-shaft-safety-panel');
const iron=structuredClone(byId.get('arch-part-capital-iron'));iron.id=safetyId;iron.name='昇降路安全格子用鍛鉄材';iron.destructible=false;iron.flammable=false;iron.physics.destructible=false;delete iron.physics.durability;iron.provenance={method:'parametric-design',verificationStatus:'unverified',referenceImages:[],measurementRef:null};addObj(iron);
const panel=[];for(let i=0;i<=13;i++)panel.push(part('bar-'+i,safetyId,[-1.95+i*.3,0,0],[.105,2.15,.105]));
for(let i=0;i<2;i++)panel.push(part('rail-'+i,safetyId,[0,i?2.02:.23,0],[4,.13,.16]));
register(panelId,'王城昇降路安全鉄格子',panel,{width:4.1,height:2.15,depth:.16},iron.material);
const stops=d.mapFeatures.filter(f=>f.type==='lift');assert.equal(stops.length,8);
const levels=[...stops.map(f=>({floor:f.floor,y:f.position[1],x:f.position[0],z:f.position[2]})),{floor:7,y:30.5,x:6,z:-25}];
for(const {floor,y,x,z} of levels){
 for(const [side,dx,dz,angle] of [['left',-2.02,0,90],['right',2.02,0,90],['back',0,-2.02,0]])d.parts.push(part('lift-safety-'+floor+'-'+side,panelId,[x+dx,y,z+dz],[1,1,1],[0,angle,0]));
 d.parts.push(part(floor===7?'lift-safety-roof-front':'lift-landing-gate-'+floor,panelId,[x,y,z+2.02]));
}
const base=bake(),existing=buildingCollision(base);
const plans={
 'room-0':['bed','bed','bench','chest','bucket'], 'room-1':['shelf','shelf','chest','chest','chest'], 'room-2':['bench','chest'],
 'room-4':['shelf','shelf','chest','chest','table'], 'room-5':['shelf','shelf','chest','bucket','shelf'], 'room-6':['kitchen-counter','stove','sink','shelf','table'],
 'room-8':['bench','bench','royal-bookcase','royal-bookcase','table'], 'room-9':['bed','bed','chest','shelf','bench'], 'room-10':['bench','bench','chest','shelf'],
 'room-12':['kitchen-counter','stove','sink','shelf','table','shelf'], 'room-13':['table','chair','chair','table','chair','chair','shelf'], 'room-14':['bathtub','washbasin','privacy-screen','shelf','bench','toilet'],
 'room-16':['table','chair','chair','royal-bookcase','royal-bookcase'], 'room-17':['table','chair','chair','chair','chair','shelf'], 'room-18':['royal-bookcase','wardrobe','chair','table','chest'],
 'room-20':['bed','wardrobe','chest','table','chair','washbasin'], 'room-21':['bed','wardrobe','chest','table','chair'], 'room-22':['bed','bed','shelf','washbasin','table','privacy-screen'],
 'room-24':['table','chair','wardrobe','chest','bench'], 'room-25':['privacy-screen','shelf','bench','toilet'], 'room-26':['wardrobe','wardrobe','chest','privacy-screen','bench'],
 'room-28':['bench','bench','bench','bench'], 'room-29':['bench','bench','table','chair','royal-bookcase'], 'room-30':['table','chair','chair','chair','chair','royal-bookcase']
};
const rooms=d.mapFeatures.filter(f=>f.type==='room');assert.equal(rooms.length,24);
const stats=[];
for(const f of rooms){
 const [cx,y,cz]=f.position, parts=[], occupied=[];
 // Keep the central longitudinal aisle and both ends of the room clear. Try side zones only.
 const candidates=[];for(const dx of [-6,6,-4.5,4.5])for(const dz of [-15,-10,-4,4,10,15])candidates.push([dx,dz]);
 for(const [i,name] of plans[f.id].entries()){
  const id=asset(name),def=compileBuilding(master,id),{min,max}=def.bounds;let chosen;
  const table=parts.filter(p=>p.objectId===asset('table')).at(-1);const chairSpots=name==='chair'&&table?[[table.position[0],table.position[2]-1.65],[table.position[0],table.position[2]+1.65],[table.position[0]-2,table.position[2]],[table.position[0]+2,table.position[2]]]:[];
  for(const [dx,dz] of [...chairSpots,...candidates]){
   const x=cx+dx,z=cz+dz,rect=[x+min[0]-.42,x+max[0]+.42,z+min[2]-.42,z+max[2]+.42];
   if(rect[0]<cx-8.7||rect[1]>cx+8.7||rect[2]<cz-19||rect[3]>cz+19||Math.abs(dx)<3.6||max[1]-min[1]>3.6)continue;
   // Avoid the lift and both mirrored stair corridors on centre rooms.
   if(cx===0&&rect[1]>3&&rect[0]<9&&rect[3]>-29&&rect[2]<-21)continue;
   if(castle.design.mapFeatures.some(g=>g.type!=='room'&&Math.abs(g.position[1]-y)<.4&&g.position[0]>rect[0]-1.3&&g.position[0]<rect[1]+1.3&&g.position[2]>rect[2]-1.3&&g.position[2]<rect[3]+1.3))continue;
   if(occupied.some(r=>rect[0]<r[1]&&rect[1]>r[0]&&rect[2]<r[3]&&rect[3]>r[2]))continue;
   let clear=true;
   for(let sx=rect[0];sx<=rect[1]+.001&&clear;sx+=Math.max(.1,(rect[1]-rect[0])/6))for(let sz=rect[2];sz<=rect[3]+.001;sz+=Math.max(.1,(rect[3]-rect[2])/6)){
    if(Math.abs(buildingGround(existing,sx,sz,-Infinity,y)-y)>.12||buildingBlocked(existing,sx,sz,y,.18,Math.max(1.75,max[1]+.15))){clear=false;break;}
   }
   if(clear){chosen={dx,dz,rect};break;}
  }
  if(!chosen)continue;occupied.push(chosen.rect);parts.push(part('furn-'+i,id,[chosen.dx,-min[1],chosen.dz]));
 }
 assert.ok(parts.length>=1,'No usable furniture positions for '+f.name);
 const id=asset('royal-room-fitout-'+f.id);
 const o=register(id,'王城 '+f.name+' 内装セット',parts,{width:f.size[0],height:3.6,depth:f.size[2]});
 const bounds=compileBuilding(master,id).bounds;o.dimensions={width:bounds.max[0]-bounds.min[0],height:bounds.max[1]-bounds.min[1],depth:bounds.max[2]-bounds.min[2]};
 d.parts.push(part('fitout-'+f.id,id,[cx,y,cz]));
 stats.push({id:f.id,name:f.name,placed:parts.length,target:plans[f.id].length});
}
const final=bake(),coll=buildingCollision(final);
for(const f of rooms){const before=buildingBlocked(existing,...[f.position[0],f.position[2],f.position[1]],.28,1.75),after=buildingBlocked(coll,...[f.position[0],f.position[2],f.position[1]],.28,1.75);assert.ok(before||!after,'room center newly blocked '+f.id)}
const summary={rooms:stats,placed:stats.reduce((s,r)=>s+r.placed,0),target:stats.reduce((s,r)=>s+r.target,0),safetyPanels:levels.length*4,compiledLeaves:final.definitions[castle.id].leaves.length};
if(process.argv.includes('--apply'))fs.writeFileSync(file,JSON.stringify(master,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));
