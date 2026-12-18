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
