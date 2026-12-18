// Generic rectangular wall decomposition, metres, Y-up; opening x is centre, y is bottom.
export function splitReferenceWall({width,height,thickness,openings=[]}){
 if(![width,height,thickness].every(v=>Number.isFinite(v)&&v>0))throw Error('Invalid wall dimensions');
 const rects=openings.map(o=>{if(![o.x,o.y,o.width,o.height].every(Number.isFinite)||o.width<=0||o.height<=0)throw Error('Invalid opening');const r={l:o.x-o.width/2,r:o.x+o.width/2,b:o.y,t:o.y+o.height};if(r.l< -width/2||r.r>width/2||r.b<0||r.t>height)throw Error('Opening outside wall');return r});
 for(let i=0;i<rects.length;i++)for(let j=0;j<i;j++){const a=rects[i],b=rects[j];if(a.l<b.r&&a.r>b.l&&a.b<b.t&&a.t>b.b)throw Error('Overlapping openings')}
 const xs=[...new Set([-width/2,width/2,...rects.flatMap(r=>[r.l,r.r])])].sort((a,b)=>a-b);
 const parts=[];
 for(let i=1;i<xs.length;i++){const l=xs[i-1],r=xs[i],x=(l+r)/2;const holes=rects.filter(q=>x>q.l&&x<q.r).sort((a,b)=>a.b-b.b);let y=0;const emit=t=>{if(t-y>1e-9)parts.push({position:[x,y,0],scale:[r-l,t-y,thickness],rotation:[0,0,0]})};for(const h of holes){emit(h.b);y=h.t}emit(height)}
 return parts;
}

 // Adapter for integrated reference design JSON; only measured front openings are emitted.
 export function buildReferenceFront(design){
 if(design.units!=='m'||design.axis!=='Y-up')throw Error('Unsupported reference coordinates');
 const e=design.envelope;
 const openings=design.openings.filter(o=>o.wall==='front').map(o=>{
 if(o.anchor!=='bottom center')throw Error('Unsupported opening anchor');
 return {x:o.position[0],y:o.position[1],width:o.size[0],height:o.size[1]};
 });
 return splitReferenceWall({width:e.width,height:e.wallHeight,thickness:e.wallThickness,openings}).map((p,i)=>({...p,id:'reference-front-'+i,objectId:'arch-part-plaster',position:[p.position[0],p.position[1],e.depth/2-e.wallThickness/2]}));
 }

 // Wall-local x follows the rotation of each wall; missing observations are never silently filled.
 export function buildReferenceWalls(design){
 if(design.units!=='m'||design.axis!=='Y-up')throw Error('Unsupported reference coordinates');
 const e=design.envelope, t=e.wallThickness;
 if(![e.width,e.depth,e.wallHeight,t].every(v=>Number.isFinite(v)&&v>0)||2*t>=Math.min(e.width,e.depth))throw Error('Invalid envelope');
 const configs={front:[e.width,0,0,e.depth/2-t/2],rear:[e.width,180,0,-e.depth/2+t/2],left:[e.depth-2*t,-90,-e.width/2+t/2,0],right:[e.depth-2*t,90,e.width/2-t/2,0]};
 const parts=[],pending=[];
 for(const [wall,[width,angle,cx,cz]] of Object.entries(configs)){
 if(wall==='front'){parts.push(...buildReferenceFront(design));continue}
 const observation=design.wallObservations?.[wall];
 if(observation?.complete!==true){pending.push(wall);continue}
 const openings=observation.openings;
 if(!Array.isArray(openings))throw Error('Missing observed openings');
 const a=angle*Math.PI/180;
 parts.push(...splitReferenceWall({width,height:e.wallHeight,thickness:t,openings}).map((p,i)=>({...p,id:'reference-'+wall+'-'+i,objectId:'arch-part-plaster',position:[cx+p.position[0]*Math.cos(a),p.position[1],cz-p.position[0]*Math.sin(a)],rotation:[0,angle,0]})));
 }
 return {parts,pending};
 }

 // Frame dimensions are explicit design inputs, not inferred measurements.
 export function buildReferenceOpening({id,kind,x,y,width,height,frameWidth,frameDepth,glassDepth,mullionWidth=0}){
 if(typeof id!=='string'||!id||!['window','door'].includes(kind)||![x,y,width,height,frameWidth,frameDepth,mullionWidth].every(Number.isFinite)||frameWidth<=0||frameDepth<=0||width<=2*frameWidth||height<=2*frameWidth||mullionWidth<0||mullionWidth>=width-2*frameWidth)throw Error('Invalid opening frame');
 const parts=[],add=(suffix,objectId,px,py,w,h,d)=>parts.push({id:id+'-'+suffix,objectId,position:[px,py,0],scale:[w,h,d],rotation:[0,0,0]});
 for(const s of [-1,1])add(s<0?'left':'right','arch-part-wood-aged',x+s*(width-frameWidth)/2,y,frameWidth,height,frameDepth);
 add('head','arch-part-wood-aged',x,y+height-frameWidth,width-2*frameWidth,frameWidth,frameDepth);
 if(kind==='window'){
 if(!Number.isFinite(glassDepth)||glassDepth<=0||glassDepth>frameDepth)throw Error('Invalid glazing');
 add('sill','arch-part-wood-aged',x,y,width-2*frameWidth,frameWidth,frameDepth);
 const inner=width-2*frameWidth;
 if(mullionWidth>0){add('mullion','arch-part-wood-aged',x,y+frameWidth,mullionWidth,height-2*frameWidth,frameDepth);for(const s of [-1,1])add(s<0?'glass-left':'glass-right','arch-part-glass-old',x+s*(inner+mullionWidth)/4,y+frameWidth,(inner-mullionWidth)/2,height-2*frameWidth,glassDepth);}
 else add('glass','arch-part-glass-old',x,y+frameWidth,inner,height-2*frameWidth,glassDepth);
 }
 return parts;
 }

 // Gable roof, ridge along X; roof slabs use bottom-centred box geometry.
 export function buildReferenceRoof({width,depth,eaveHeight,ridgeHeight,pitchDeg,overhang,thickness,ridgeWidth,ridgeThickness,chimney}){
 if(![width,depth,eaveHeight,ridgeHeight,pitchDeg,overhang,thickness,ridgeWidth,ridgeThickness].every(Number.isFinite)||Math.min(width,depth,eaveHeight,thickness,ridgeWidth,ridgeThickness)<=0||overhang<0||pitchDeg<=0||pitchDeg>=80||ridgeHeight<=eaveHeight)throw Error('Invalid roof dimensions');
 const a=pitchDeg*Math.PI/180, rise=depth/2*Math.tan(a);
 if(Math.abs(ridgeHeight-eaveHeight-rise)>.02)throw Error('Roof pitch and ridge height conflict');
 const run=depth/2+overhang,len=run/Math.cos(a),parts=[];
 for(const s of [-1,1])parts.push({id:'roof-slope-'+s,objectId:'arch-part-roof-aged',position:[0,ridgeHeight-run*Math.tan(a)/2,s*run/2],scale:[width+2*overhang,thickness,len],rotation:[s*pitchDeg,0,0]});
 parts.push({id:'roof-ridge',objectId:'arch-part-roof-aged',position:[0,ridgeHeight,0],scale:[width+2*overhang,ridgeThickness,ridgeWidth],rotation:[0,0,0]});
 if(chimney){const {x,z,bottom,width:w,depth:d,height:h}=chimney;if(![x,z,bottom,w,d,h].every(Number.isFinite)||Math.min(w,d,h)<=0||Math.abs(x)+w/2>width/2||Math.abs(z)+d/2>depth/2)throw Error('Invalid chimney');parts.push({id:'roof-chimney',objectId:'arch-part-stone-rough',position:[x,bottom,z],scale:[w,h,d],rotation:[0,0,0]});}
 return parts;
 }

 // Explicit structural dimensions in metres; bottom-centred boxes, Y-up.
 export function buildReferenceStructure({width,depth,foundationThickness,floorThickness,stoneId,woodId,columns=[],beams=[]}){
 if(![width,depth,foundationThickness,floorThickness].every(v=>Number.isFinite(v)&&v>0)||!stoneId||!woodId)throw Error('Invalid structure');
 const parts=[],add=(id,objectId,position,scale,rotation=[0,0,0])=>{if(!position.every(Number.isFinite)||!scale.every(v=>Number.isFinite(v)&&v>0)||!rotation.every(Number.isFinite))throw Error('Invalid structural part');parts.push({id,objectId,position,scale,rotation})};
 add('foundation',stoneId,[0,-foundationThickness-floorThickness,0],[width,foundationThickness,depth]);
 add('floor',woodId,[0,-floorThickness,0],[width,floorThickness,depth]);
 for(const [i,c] of columns.entries())add('column-'+i,woodId,[c.x,c.y,c.z],[c.width,c.height,c.depth]);
 for(const [i,b] of beams.entries())add('beam-'+i,woodId,[b.x,b.y,b.z],[b.length,b.height,b.width],[0,b.yaw,0]);
 return parts;
 }

export function buildReferenceInterior({width,depth,wallHeight,partitions=[],rooms=[]}){
 if(![width,depth,wallHeight].every(v=>Number.isFinite(v)&&v>0))throw Error('Invalid interior envelope');
 const parts=[],features=[],ids=new Set();
 for(const p of partitions){
 if(!p.id||ids.has(p.id)||![p.x,p.z,p.length,p.thickness].every(Number.isFinite)||!['x','z'].includes(p.axis))throw Error('Invalid partition');
 ids.add(p.id);
 const angle=p.axis==='x'?0:90, hx=(p.axis==='x'?p.length:p.thickness)/2,hz=(p.axis==='z'?p.length:p.thickness)/2;
 if(Math.abs(p.x)+hx>width/2||Math.abs(p.z)+hz>depth/2)throw Error('Partition outside envelope');
 for(const [i,q] of splitReferenceWall({width:p.length,height:wallHeight,thickness:p.thickness,openings:p.openings??[]}).entries())parts.push({...q,id:p.id+'-'+i,objectId:p.objectId??'arch-part-plaster',position:[p.x+(angle?0:q.position[0]),q.position[1],p.z-(angle?q.position[0]:0)],rotation:[0,angle,0]});
 }
 for(const room of rooms){
 const {id,name,x,z,width:w,depth:d}=room;
 if(!id||ids.has(id)||!name||![x,z,w,d].every(Number.isFinite)||w<=0||d<=0||Math.abs(x)+w/2>width/2||Math.abs(z)+d/2>depth/2)throw Error('Invalid room');
 ids.add(id);features.push({id,name,type:'room',bounds:{min:[x-w/2,0,z-d/2],max:[x+w/2,wallHeight,z+d/2]}});
 }
 return {parts,features};
}

export function buildReferenceFurnishings({rooms,items,objectIds}){
 const roomMap=new Map(rooms.map(r=>[r.id,r])),known=new Set(objectIds),ids=new Set();
 return items.map(i=>{
 const room=roomMap.get(i.roomId),p=i.position,s=i.scale,rot=i.rotation??[0,0,0];
 if(!room||!i.id||ids.has(i.id)||!known.has(i.objectId)||!Array.isArray(p)||p.length!==3||!p.every(Number.isFinite)||!Array.isArray(s)||s.length!==3||!s.every(v=>Number.isFinite(v)&&v>0)||!Array.isArray(rot)||rot.length!==3||!rot.every(Number.isFinite))throw Error('Invalid furnishing');
 if(Math.abs(p[0]-room.x)>room.width/2||Math.abs(p[2]-room.z)>room.depth/2||p[1]<0)throw Error('Furnishing anchor outside room');
 ids.add(i.id);return {id:i.id,objectId:i.objectId,roomId:i.roomId,position:[...p],scale:[...s],rotation:[...rot]};
 });
}

export function assembleReferenceBuilding(design,objectIds){
 const e=design.envelope, walls=buildReferenceWalls(design), parts=[...walls.parts],pending=[...walls.pending];
 const append=(prefix,items)=>parts.push(...items.map(p=>({...p,id:prefix+p.id})));
 if(design.structure)append('structure-',buildReferenceStructure({...design.structure,width:e.width,depth:e.depth}));else pending.push('structure');
 if(design.roof)append('roof-',buildReferenceRoof({...design.roof,width:e.width,depth:e.depth,eaveHeight:e.wallHeight}));else pending.push('roof');
 const t=e.wallThickness,configs={front:[0,0,e.depth/2-t/2],rear:[180,0,-e.depth/2+t/2],left:[-90,-e.width/2+t/2,0],right:[90,e.width/2-t/2,0]};
 for(const o of design.openingFrames??[]){
 const c=configs[o.wall];if(!c)throw Error('Unknown opening wall');
 const [angle,cx,cz]=c,a=angle*Math.PI/180;
 append('frame-',buildReferenceOpening(o).map(p=>({...p,position:[cx+p.position[0]*Math.cos(a),p.position[1],cz-p.position[0]*Math.sin(a)],rotation:[0,angle,0]})));
 }
 if(!design.openingFrames)pending.push('openingFrames');
 let features=[];
 if(design.interior){const i=buildReferenceInterior({...design.interior,width:e.width,depth:e.depth,wallHeight:e.wallHeight});append('interior-',i.parts);features=i.features;}else pending.push('interior');
 if(design.furnishings)append('furnishing-',buildReferenceFurnishings({rooms:design.interior?.rooms??[],items:design.furnishings,objectIds}));else pending.push('furnishings');
 const known=new Set(objectIds),ids=new Set();
 for(const p of parts){if(!known.has(p.objectId))throw Error('Unknown master object: '+p.objectId);if(ids.has(p.id))throw Error('Duplicate part ID: '+p.id);ids.add(p.id);}
 return {parts,features,pending,complete:pending.length===0};
}

 // Produce a candidate in the existing master schema without mutating the master.
 export function referenceMasterCandidate(master,design,{id,name,categoryId='building'}){
 if(!id||!name||master.objects.some(o=>o.id===id))throw Error('Invalid or existing candidate ID');
 const lookup=new Map(master.objects.map(o=>[o.id,o]));
 const generated=assembleReferenceBuilding(design,[...lookup.keys()]);
 const parts=generated.parts.map(p=>{
 const o=lookup.get(p.objectId);
 if(!['building-part','building-assembly'].includes(o.model?.type))throw Error('Unsupported master component '+p.objectId);
 if(p.id.startsWith('furnishing-'))return p;
 if(o.model.type!=='building-part')throw Error('Structural component must be a part');
 const d=o.dimensions,base=[d.width,d.height,d.depth];
 if(!base.every(v=>Number.isFinite(v)&&v>0))throw Error('Invalid master dimensions');
 return {...p,scale:p.scale.map((v,i)=>v/base[i])};
 });
 const mapFeatures=generated.features.map(f=>({id:f.id,name:f.name,type:f.type,position:[(f.bounds.min[0]+f.bounds.max[0])/2,f.bounds.min[1],(f.bounds.min[2]+f.bounds.max[2])/2],size:f.bounds.max.map((v,i)=>v-f.bounds.min[i]),floor:0}));
 const candidate={id,name,categoryId,dimensions:{width:design.envelope.width,height:design.roof?.ridgeHeight??design.envelope.wallHeight,depth:design.envelope.depth},model:{type:'building-assembly',status:'procedural-preview'},design:{parts,mapFeatures},provenance:{method:'unknown',verificationStatus:'unverified',referenceImages:[],measurementRef:null},referencePending:generated.pending};
 return {candidate,master:{...master,objects:[...master.objects,candidate]},pending:generated.pending};
 }
