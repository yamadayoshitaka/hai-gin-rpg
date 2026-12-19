import fs from 'node:fs';
import {reconstructFacade} from '../src/architecture-reconstruction.mjs';
const file='data/map-studio/objects.json',master=JSON.parse(fs.readFileSync(file)),spec=JSON.parse(fs.readFileSync('data/map-studio/architecture-references.json'));
const lookup=new Map(master.objects.map(o=>[o.id,o])),root=lookup.get('arch-assembly-royal-castle');
if(!root)throw Error('Existing royal castle missing');
const insert=o=>{const i=master.objects.findIndex(p=>p.id===o.id);if(i<0)master.objects.push(o);else master.objects[i]=o;};
const spire=structuredClone(lookup.get('arch-part-roof-slate'));spire.id='arch-part-reference-spire';spire.name='尖塔スレート屋根';spire.model={...spire.model,shape:'cone'};spire.collision=null;
const rgb=spec.visibleMeasurements.slate.medianRgb;const slate='reference-royal-slate';master.architectureMaterials[slate]={...master.architectureMaterials['roof-slate'],color:'#'+rgb.map(x=>x.toString(16).padStart(2,'0')).join('')};spire.material=slate;insert(spire);
const tower=structuredClone(lookup.get('arch-part-column'));tower.id='arch-part-reference-tower';tower.name='原画風石造円塔';tower.material='stone-limestone';insert(tower);
const gable=structuredClone(lookup.get('arch-part-roof'));gable.id='arch-part-reference-gable';gable.name='原画風スレート切妻屋根';gable.material=slate;insert(gable);
const banner=structuredClone(lookup.get('arch-part-royal-tapestry'));banner.id='arch-part-reference-banner';banner.name='赤い王城旗';const bannerColor='reference-royal-banner';master.architectureMaterials[bannerColor]={...master.architectureMaterials[banner.material],color:'#8c2527'};banner.material=bannerColor;banner.collision=null;insert(banner);

// Clone approved primitive materials: individual fence panels can be removed without changing roofs/interiors.
const iron=structuredClone(lookup.get('arch-part-iron'));iron.id='arch-part-capital-iron';iron.name='外周鉄柵部品';iron.physics={...iron.physics,destructible:true,durability:180};insert(iron);
const stone=structuredClone(lookup.get('arch-part-stone-rough'));stone.id='arch-part-capital-stone';stone.name='破壊可能な石壁部品';stone.physics={...stone.physics,destructible:true,durability:320};insert(stone);
const make=(id,name,materials,dimensions,parts)=>{const o=structuredClone(lookup.get('arch-assembly-fence'));o.id=id;o.name=name;o.dimensions=dimensions;o.material=materials;o.design={version:1,units:'m',axis:'Y-up',parts,connections:[],anchors:[],mapFeatures:[]};o.provenance={method:'parametric-design',verificationStatus:'unverified',referenceImages:[],measurementRef:null};o.destructible=true;o.flammable=false;insert(o);};
const p=(id,objectId,position,scale)=>({id,objectId,position,scale,rotation:[0,0,0]});
make('arch-assembly-capital-iron-fence','王都外周鉄柵','iron-dark',{width:10,height:3.3,depth:.7},[
 ...Array.from({length:19},(_,i)=>p('bar-'+i,iron.id,[-4.5+i*.5,.25,0],[.1,2.8,.1])),
 ...[-4.85,4.85].map((x,i)=>p('post-'+i,stone.id,[x,0,0],[.3,3.3,.6])),
 ...[.45,2.65].map((y,i)=>p('rail-'+i,iron.id,[0,y,0],[9.6,.13,.13]))
]);
make('arch-assembly-capital-wall','王都石壁（分割可能）','stone-rough',{width:10,height:8,depth:2},[
 ...Array.from({length:5},(_,i)=>p('panel-'+i,stone.id,[-4+i*2,0,0],[2,7,2])),
 ...Array.from({length:4},(_,i)=>p('merlon-'+i,stone.id,[-3.75+i*2.5,7,0],[1.3,1,2]))
]);
for(const id of ['wood','stone']){
 const objectId=id==='wood'?'arch-part-fence-post':stone.id,railId=id==='wood'?'arch-part-fence-rail':stone.id;
 make('arch-assembly-guardrail-'+id,(id==='wood'?'木製':'石製')+'ガードレール ASSY',id==='wood'?'wood-aged':'stone-rough',{width:5,height:1.2,depth:.55},[
  ...[-2,0,2].flatMap((x,i)=>[p('foot-'+i,stone.id,[x,0,0],[.45,.15,.55]),p('post-'+i,objectId,[x,.15,0],[.16,1.05,.18])]),
  p('beam-low',railId,[0,.44,0],[5,.13,.18]),p('beam-high',railId,[0,.9,0],[5,.13,.18])
 ]);
}
for(const o of master.objects){
 if(o.model?.type!=='building-assembly'||o.id===root.id||!o.design?.mapFeatures?.some(f=>f.type==='room'))continue;
 if(o.design.lights?.length)continue;
 o.design.lights=o.design.mapFeatures.filter(f=>f.type==='room').map(f=>({id:'room-light-'+f.id,type:'point',position:[f.position[0],f.position[1]+2.2,f.position[2]],color:'#ffd6a0',intensity:18,range:8,flicker:false}));
}
root.design.parts=root.design.parts.filter(p=>!p.id.startsWith('ref-'));root.design.parts.push(...reconstructFacade(spec));
// Split each upper deck around the incoming stair flight. Stagger successive
// stair shafts, leaving a walkable landing instead of a solid ceiling.
const removed=new Set([63,73,83,93,103,113].map(n=>'castle-'+n));
root.design.parts=root.design.parts.filter(p=>!removed.has(p.id));
root.design.mapFeatures=root.design.mapFeatures.filter(f=>!f.id.startsWith('ref-stair-'));
for(let i=0;i<6;i++){
 const x=i%2?-6:6,y=(i+1)*5,l=x-1.5,r=x+1.5,z0=-8.45,z1=3.0;
 const rects=[[-30,l,-40,10],[r,30,-40,10],[l,r,-40,z0],[l,r,z1,10]];
 rects.forEach(([a,b,c,d],j)=>root.design.parts.push(p('ref-stair-deck-'+i+'-'+j,'arch-part-stone-deck',[(a+b)/2,y,(c+d)/2],[b-a,.5,d-c])));
 root.design.parts.push(p('ref-stair-flight-'+i,'arch-assembly-royal-stair',[x,y-4.5,-8],[1,1,2]));
 root.design.mapFeatures.push({id:'ref-stair-'+i,type:'stairs',name:'階段 '+(i+1)+'F→'+(i+2)+'F',position:[x,y-4.5,-8],floor:i+1,destinationId:'floor-'+(i+2)});
}

root.provenance={...root.provenance,method:'reference-annotated-parametric',verificationStatus:'unverified',referenceImages:['data/map-studio/architecture-references/royal-castle.jpg'],measurementRef:'data/map-studio/architecture-references.json',generatorVersion:'architecture-reconstruction-v1',qualityReportRef:'qa-reports/dev-architecture/report.json'};
fs.writeFileSync(file,JSON.stringify(master,null,2)+'\n');
console.log('reference-driven façade parts',root.design.parts.filter(p=>p.id.startsWith('ref-')).length,'root parts',root.design.parts.length,'registered',master.objects.length);
