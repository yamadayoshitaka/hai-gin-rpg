import {mkdirSync,writeFileSync,readFileSync} from 'node:fs';
import {ROYAL_TOWN_PLAN as plan} from '../../src/royal-town-expansion.mjs';
import {royalTownTerrain,sampleRoyalTown} from '../../src/royal-town-terrain.mjs';
import assert from 'node:assert/strict';
const source=readFileSync('silver-reign-field.html','utf8');
const m=source.match(/const half=worldMode\?(\d+):\d+,rows=worldMode\?(\d+):\d+/);
assert(m,'Existing town dimensions not found');
const width=(2*Number(m[1])+1)*6,depth=Number(m[2])*6;
const t=royalTownTerrain(width,depth),terrain=sampleRoyalTown(width,depth,257);
const out='capital-output';mkdirSync(out,{recursive:true});
const save=(n,v)=>writeFileSync(out+'/'+n+'.json',JSON.stringify(v));
const roads=t.roads.flatMap((r,k)=>r.slice(1).map((b,i)=>({id:k+'-'+i,a:r[i],b,width:k===0?10:6})));
function roadDistance(x,z,r){const dx=r.b.x-r.a.x,dz=r.b.z-r.a.z,l=dx*dx+dz*dz,u=l?Math.max(0,Math.min(1,((x-r.a.x)*dx+(z-r.a.z)*dz)/l)):0;return Math.hypot(x-r.a.x-u*dx,z-r.a.z-u*dz)}
const types={noble:['manor-review'],garden:['church-review','tree-review'],garrison:['house-review'],commerce:['weapon_shop-review','item_shop-review','house-review'],craft:['house-review','weapon_shop-review'],inn:['inn-review','house-review'],residential:['house-review']};
const plots=[],chunks={};
for(const d of plan.districts){
 const choices=types[d.id];if(!choices)continue;
 const cx=d.x*t.size.width/2,cz=d.z*t.size.depth/2,rx=d.radius[0]*t.size.width/2,rz=d.radius[1]*t.size.depth/2;
 for(let z=cz-rz+10;z<=cz+rz-10;z+=20)for(let x=cx-rx+10;x<=cx+rx-10;x+=20){
 if(roads.some(r=>roadDistance(x,z,r)<r.width/2+9)||plots.some(p=>Math.hypot(p.x-x,p.z-z)<19))continue;
 const y=t.height(x,z),id=choices[plots.length%choices.length],chunk=Math.floor(x/48)+','+Math.floor(z/48);
 const p={id,x,y,z,district:d.id,chunk,rotation:x<cx?Math.PI/2:-Math.PI/2,interior:'on-demand'};
 plots.push(p);(chunks[chunk]??=[]).push(p);
 }}
const grades=roads.map(r=>({id:r.id,grade:Math.abs(r.b.y-r.a.y)/Math.hypot(r.b.x-r.a.x,r.b.z-r.a.z)}));
assert(plots.length>0);assert(Math.abs(t.size.width*t.size.depth/(width*depth)-10)<1e-8);
save('terrain',terrain);save('roads',roads);save('plots',plots);save('chunks',chunks);
save('generation-audit',{sourceDimensions:[width,depth],expandedDimensions:t.size,areaRatio:10,plots:plots.length,chunks:Object.keys(chunks).length,steepRoads:grades.filter(g=>g.grade>.12),previewOnly:true,blockers:['Road grading and retaining walls require geometry generation','Plot footprints require actual GLB bounds validation','Runtime integration and collision not verified']});
