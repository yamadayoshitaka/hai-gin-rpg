// Deterministic reusable map-chip recipes. Reuse authored GLB materials, not new texture allocations.
const fract=x=>x-Math.floor(x),hash=(x,z,k=0)=>fract(Math.sin(x*127.1+z*311.7+k*74.7)*43758.5453123);
const mix=(a,b,t)=>a+(b-a)*t;
function noise(x,z,k=0){const i=Math.floor(x),j=Math.floor(z),u=x-i,v=z-j,s=u*u*(3-2*u),t=v*v*(3-2*v);return mix(mix(hash(i,j,k),hash(i+1,j,k),s),mix(hash(i,j+1,k),hash(i+1,j+1,k),s),t);}
const townGroups={
 residential:['lawn-path','cottage-garden','kitchen-garden','orchard-edge','gravel-court','grass-court','flower-border','stone-entry','mixed-yard','dry-yard'],
 commercial:['shop-forecourt','market-apron','inn-courtyard','delivery-yard','gravel-loading','stone-square'],
 noble:['formal-lawn','symmetrical-garden','stone-terrace','garden-cross','green-courtyard','tree-court'],
 civic:['chapel-garden','plaza-edge','rest-garden','procession-court','public-green','stone-walk'],
 riverside:['river-green','bank-path','reed-edge','river-rest','gravel-bank','meadow-bank'],
 outskirts:['rough-grass','farm-strip','pasture','town-woodland-edge','dry-field','garden-plot']
};
export const TOWN_VARIANTS=Object.freeze(Object.entries(townGroups).flatMap(([zone,names])=>names.map((id,i)=>Object.freeze({id,zone,base:i%5===4?'soil':'grass',style:i%6,props:i%3===0?'bush-review':i%3===1?'rock-review':null,orientation:(i+names.length)%4,scale:.78+(i%4)*.065}))));
const fieldGroups={
 meadow:['fresh-meadow','dry-meadow','flower-meadow','open-pasture','mixed-meadow','meadow-clearing'],
 forest:['forest-floor','moss-floor','leaf-litter','forest-clearing','woodland-grass','woodland-edge'],
 highlands:['alpine-grass','heath','rocky-heath','scree-edge','wind-swept-grass','highland-clearing'],
 wasteland:['red-earth','iron-gravel','dry-clay','weathered-earth','rocky-waste','sparse-dry-grass'],
 lowland:['damp-meadow','sandy-grass','marsh-edge','river-meadow','dry-bank','mixed-lowland'],
 upland:['hill-grass','rough-pasture','stone-speckled-grass','dry-hill','open-slope','mixed-upland']
};
export const FIELD_VARIANTS=Object.freeze(Object.entries(fieldGroups).flatMap(([zone,names])=>names.map((id,i)=>Object.freeze({id,zone,index:i}))));
export function townVariant(col,row,facility='',edge=false){const zone=row===9||row===11?'riverside':facility==='manor-review'?'noble':facility==='church-review'?'civic':/inn|shop/.test(facility)?'commercial':edge?'outskirts':'residential';const pool=TOWN_VARIANTS.filter(q=>q.zone===zone);return pool[Math.floor(hash(col,row,31)*pool.length)];}
export function townRoad(tile){return /^tile-(straight|cross|corner|junction|river)$/.test(tile.id);}
export function townRectClear(x,z,w,d,placements,pad=.3){return !placements.some(p=>p.bounds&&x+w/2+pad>p.bounds[0]&&x-w/2-pad<p.bounds[1]&&z+d/2+pad>p.bounds[2]&&z-d/2-pad<p.bounds[3]);}
export function townSurfacePieces(v){const a=[{x:0,z:0,w:5.65,d:5.65,material:v.base}];switch(v.style){case 0:a.push({x:0,z:0,w:1.3,d:5.65,material:'road'});break;case 1:a.push({x:-1.65,z:0,w:1.35,d:4.9,material:'soil'},{x:1.65,z:0,w:1.35,d:4.9,material:'soil'});break;case 2:a.push({x:0,z:0,w:3.7,d:3.7,material:'road'});break;case 3:a.push({x:0,z:0,w:1.25,d:5.65,material:'road'},{x:0,z:0,w:5.65,d:1.25,material:'road'});break;case 4:a.push({x:0,z:-1.7,w:4.8,d:1.35,material:'road'},{x:0,z:1.7,w:4.8,d:1.35,material:'grass'});break;case 5:a.push({x:-1.55,z:0,w:1.4,d:4.8,material:'road'},{x:1.45,z:0,w:1.6,d:4.8,material:'soil'});break;}const angle=v.orientation*Math.PI/2,c=Math.round(Math.cos(angle)),d=Math.round(Math.sin(angle));return a.map((p,i)=>i===0?p:{...p,x:p.x*c-p.z*d,z:p.x*d+p.z*c,w:(c?p.w:p.d)*v.scale,d:(c?p.d:p.w)*v.scale});}
export function fieldVariant(layout,x,z,h=10){const region=layout.regions?.find(b=>Math.hypot(x-b.center[0],z-b.center[1])<b.radius);const zone=fieldGroups[region?.type]?region.type:h<7?'lowland':h>24?'upland':'meadow';const broad=noise(x/72,z/72,8),detail=noise(x/22,z/22,17),v=.76*broad+.24*detail;const index=Math.min(5,Math.floor(v*6));return FIELD_VARIANTS.find(q=>q.zone===zone&&q.index===index);}
export function fieldSurface(layout,x,z,h,base){if(base!=='tile-grass'&&base!=='tile-soil')return base;const v=fieldVariant(layout,x,z,h);const n=noise(x/48,z/48,6);if(v.zone==='wasteland')return n>.76?'tile-grass':'tile-soil';if(v.zone==='forest')return n<.25?'tile-soil':'tile-grass';if(base==='tile-grass'&&n<.22)return 'tile-soil';return base;}
export function fieldTint(layout,x,z,h,base){const v=fieldVariant(layout,x,z,h),n=noise(x/38,z/38,4),m=noise(x/9,z/9,5),shade=.81+.18*n+.06*m;const palette={meadow:[1.01,1.06,.91],forest:[.86,.96,.82],highlands:[.99,1.02,1.04],wasteland:[1.12,.87,.73],lowland:[.88,1.02,.97],upland:[1.04,.98,.87]};const p=palette[v.zone],k=base==='tile-grass'||base==='tile-soil'?1:.25;const accents=[[.96,1.06,.92],[1.05,.96,.84],[.95,1.02,1.06],[1.08,1.01,.92],[.92,.94,1.02],[1.02,1.05,1.01]],a=accents[v.index];return p.map((c,i)=>Math.min(1.12,mix(1,c,k)*mix(1,shade,k)*mix(1,a[i],k*.35)));}
