import {mobileTextureLimit} from './optimization-legacy-settings.mjs';
// Shared construction compiler. All transforms are local metres, XYZ Euler degrees, Y-up.
const identity=()=>[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
const mul=(a,b)=>Array.from({length:16},(_,i)=>{const c=i>>2,r=i%4;return [0,1,2,3].reduce((s,k)=>s+a[k*4+r]*b[c*4+k],0)});
export function point(m,[x,y,z]){return [m[0]*x+m[4]*y+m[8]*z+m[12],m[1]*x+m[5]*y+m[9]*z+m[13],m[2]*x+m[6]*y+m[10]*z+m[14]]}
function vec(v,name,positive=false){if(!Array.isArray(v)||v.length!==3||v.some(x=>!Number.isFinite(x)||Math.abs(x)>100000||(positive&&x<=0)))throw Error('Invalid '+name);return v}
function transform(p){const [x,y,z]=vec(p.position,'position'),[sx,sy,sz]=vec(p.scale,'scale',true),[a,b,c]=vec(p.rotation,'rotation').map(x=>x*Math.PI/180);const [ca,cb,cc]=[a,b,c].map(Math.cos),[sa,sb,sc]=[a,b,c].map(Math.sin);
const rx=[1,0,0,0,0,ca,sa,0,0,-sa,ca,0,0,0,0,1],ry=[cb,0,-sb,0,0,1,0,0,sb,0,cb,0,0,0,0,1],rz=[cc,sc,0,0,-sc,cc,0,0,0,0,1,0,0,0,0,1],s=[sx,0,0,0,0,sy,0,0,0,0,sz,0,0,0,0,1];const m=mul(mul(mul(rx,ry),rz),s);m[12]=x;m[13]=y;m[14]=z;return m}
// Sparse XYZ grid: integer cell origins and rectangular spans, no dense voxel allocation.
export function gridParts(master,grid){
 const unit=grid?.unit??.25;if(!Number.isFinite(unit)||unit<=0||unit>1||!Array.isArray(grid.cells)||grid.cells.length>1000)throw Error('Invalid building grid');
 const lookup=new Map(master.objects.map(o=>[o.id,o]));
 return grid.cells.map(cell=>{const o=lookup.get(cell.objectId);if(o?.model?.type!=='building-part')throw Error('Invalid grid part '+cell.objectId);
 if(cell.span!=null&&cell.size!=null&&JSON.stringify(cell.span)!==JSON.stringify(cell.size))throw Error('Conflicting grid span/size '+cell.id);
 const a=vec(cell.origin,'grid origin'),b=vec(cell.span??cell.size,'grid span',true);if(!a.every(Number.isInteger)||!b.every(Number.isInteger))throw Error('Grid coordinates must be integers');
 const d=o.dimensions;return {id:cell.id,objectId:cell.objectId,position:[(a[0]+b[0]/2)*unit,a[1]*unit,(a[2]+b[2]/2)*unit],scale:[b[0]*unit/d.width,b[1]*unit/d.height,b[2]*unit/d.depth],rotation:cell.rotation??[0,0,0]};});
}
export function gridBuildingParts(grid){if(!grid||grid.version!==1||!Number.isFinite(grid.unit)||grid.unit<=0||grid.unit>1||!Array.isArray(grid.cells)||grid.cells.length>1000)throw Error('Invalid building grid');const u=grid.unit;return grid.cells.map((cell,i)=>{const p=vec(cell.origin,'grid origin'),s=vec(cell.size,'grid size',true);if([...p,...s].some(n=>!Number.isInteger(n)))throw Error('Grid coordinates must be integers');return {id:cell.id||'grid-'+i,objectId:cell.objectId,position:[(p[0]+s[0]/2)*u,p[1]*u,(p[2]+s[2]/2)*u],scale:s.map(n=>n*u),rotation:cell.rotation||[0,0,0]}})}
// Volume in cubic metres, including nested transforms and nonuniform scaling.
export function buildingPartVolume(shape,m){
 const det=m[0]*(m[5]*m[10]-m[9]*m[6])-m[4]*(m[1]*m[10]-m[9]*m[2])+m[8]*(m[1]*m[6]-m[5]*m[2]);
 const factor={box:1,cylinder:Math.PI/4,gable:.5,cone:Math.PI/12}[shape];
 const volume=Math.abs(det)*factor;
 if(!Number.isFinite(volume)||volume<=0)throw Error('Invalid part volume');
 return volume;
}
export function compileBuilding(master,id){
 const lookup=new Map(master.objects.map(o=>[o.id,o]));if(lookup.size!==master.objects.length)throw Error('Duplicate object ID');
 const leaves=[],connections=[],anchors=[],mapFeatures=[],lights=[],doorBindings=[];const root=lookup.get(id);if(!root)throw Error('Unknown object '+id);
 function visit(o,m,path,stack,inheritedBodyType='static',overrideBodyType,inheritedGravityScale,overrideGravityScale){
 const bodyType=overrideBodyType??o.physics?.bodyType??inheritedBodyType;
 if(!['static','dynamic','kinematic'].includes(bodyType))throw Error('Invalid body type '+o.id);
 const gravityScale=overrideGravityScale??o.physics?.gravityScale??inheritedGravityScale??1;
 if(!Number.isFinite(gravityScale)||gravityScale<0)throw Error('Invalid gravity scale '+o.id);
 const gravityEnabled=bodyType==='dynamic'&&gravityScale>0;
 const gravityAccelerationMps2=[0,gravityEnabled?-9.81*gravityScale:0,0];if(stack.includes(o.id))throw Error('Assembly cycle '+o.id);if(stack.length>24||leaves.length>=10000)throw Error('Assembly budget exceeded');
 if(o.model?.type==='building-assembly'){
 if(o.design.dimensionScale){const [x,y,z]=vec(o.design.dimensionScale,'dimensionScale',true);m=mul(m,[x,0,0,0,0,y,0,0,0,0,z,0,0,0,0,1]);}
 for(const l of o.design.lights||[]){if(!l.id||l.type!=='point'||!/^#[0-9a-f]{6}$/i.test(l.color)||![l.intensity,l.range].every(n=>Number.isFinite(n)&&n>0))throw Error('Invalid building light '+o.id);lights.push({...l,id:path+'/'+l.id,position:point(m,vec(l.position,'light position')),range:l.range*Math.max(...[0,4,8].map(i=>Math.hypot(m[i],m[i+1],m[i+2])))});}
 const parts=o.design?.grid?gridParts(master,o.design.grid):o.design?.parts;if(!Array.isArray(parts)||!parts.length||parts.length>4096)throw Error('Invalid parts '+o.id);
 const ids=new Set(parts.map(p=>p.id));if(ids.size!==parts.length||parts.some(p=>typeof p.id!=='string'||!p.id||p.id.includes('/')))throw Error('Invalid part IDs '+o.id);
 for(const c of o.design.connections||[]){if(!ids.has(c.from)||!ids.has(c.to)||c.from===c.to)throw Error('Broken connection '+o.id);connections.push({...c,from:path+'/'+c.from,to:path+'/'+c.to})}
 for(const f of o.design.mapFeatures||[]){if(!f.id||!['room','stairs','lift','door','entrance','exit','floor'].includes(f.type)||typeof f.name!=='string')throw Error('Invalid map feature '+o.id);const position=point(m,vec(f.position,'map feature'));const corners=f.size?[-.5,.5].flatMap(x=>[-.5,.5].map(z=>point(m,[f.position[0]+x*vec(f.size,'map feature size',true)[0],f.position[1],f.position[2]+z*f.size[2]]))):null;mapFeatures.push({id:path+'/'+f.id,type:f.type,name:f.name,position,corners,floor:Number.isInteger(f.floor)?f.floor:null,destinationId:f.destinationId??null})}
 for(const d of o.design.doorBindings??[]){
 if(typeof d.id!=='string'||!d.id||d.id.includes('/')||!Array.isArray(d.leafPaths)||!d.leafPaths.length||d.leafPaths.some(p=>typeof p!=='string'||!p||!ids.has(p.split('/')[0])))throw Error('Invalid door binding '+o.id);
 doorBindings.push({id:path+'/'+d.id,leafPaths:d.leafPaths.map(p=>path+'/'+p),hinge:point(m,vec(d.hinge,'door hinge')),anchor:point(m,vec(d.anchor??d.hinge,'door anchor')),openAngle:d.openAngle===undefined?undefined:d.openAngle*Math.PI/180,speed:d.speed});
 }
 for(const a of o.design.anchors||[])anchors.push({...a,id:path+'/'+a.id,position:point(m,vec(a.position,'anchor'))});
 for(const p of parts){const child=lookup.get(p.objectId);if(!child)throw Error('Missing object '+p.objectId);visit(child,mul(m,transform(p)),path+'/'+p.id,[...stack,o.id],bodyType,p.physics?.bodyType,gravityScale,p.physics?.gravityScale)}
 }else if(o.model?.type==='building-part'){
 if(!['box','cylinder','gable','cone'].includes(o.model.shape))throw Error('Unsupported shape '+o.id);
 const mat=master.architectureMaterials?.[o.material];if(!mat)throw Error('Missing material '+o.material);
 const d=o.dimensions;const [w,h,z]=vec([d.width,d.height,d.depth],'dimensions',true);
 const matrix=mul(m,[w,0,0,0,0,h,0,0,0,0,z,0,0,0,0,1]);
 const corners=[-.5,.5].flatMap(x=>[0,1].flatMap(y=>[-.5,.5].map(z=>point(matrix,[x,y,z]))));
 const volumeM3=buildingPartVolume(o.model.shape,matrix);
 const densityKgM3=mat.densityKgM3??null;
 if(densityKgM3!==null&&(!Number.isFinite(densityKgM3)||densityKgM3<=0))throw Error('Invalid material density '+o.material);
 const massKg=densityKgM3===null?null:volumeM3*densityKgM3;
 if(massKg!==null&&!Number.isFinite(massKg))throw Error('Invalid mass '+o.id);
 const collider=o.collision?.type==='box'?{type:'box',matrix:[...matrix],localMin:[-.5,0,-.5],localMax:[.5,1,.5],walkable:o.collision.walkable===true,bounds:{min:[0,1,2].map(i=>Math.min(...corners.map(v=>v[i]))),max:[0,1,2].map(i=>Math.max(...corners.map(v=>v[i])))}}:null;
 const destructible=o.physics?.destructible??false;
 const durability=o.physics?.durability??mat.durability??null;
 if(typeof destructible!=='boolean'||(durability!==null&&(!Number.isFinite(durability)||durability<=0)))throw Error('Invalid destruction settings '+o.id);
 const destruction={enabled:destructible&&durability!==null,durability,fragmentBodyType:'dynamic',explicit:o.physics?.destructible!==undefined};
 leaves.push({path,objectId:o.id,shape:o.model.shape,material:o.material,matrix,corners,collision:o.collision,collider,destruction,volumeM3,densityKgM3,massKg,bodyType,gravityScale,gravityEnabled,gravityAccelerationMps2});
 }else throw Error('Unsupported building component '+o.id)}
 visit(root,identity(),id,[]);
 const bounds={min:[0,1,2].map(i=>Math.min(...leaves.flatMap(p=>p.corners.map(v=>v[i])))),max:[0,1,2].map(i=>Math.max(...leaves.flatMap(p=>p.corners.map(v=>v[i]))))};
 const groups=new Map();for(const p of leaves){const key=p.shape+'|'+p.material;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(p)}
 const volumeM3=leaves.reduce((sum,p)=>sum+p.volumeM3,0);
 const knownMassKg=leaves.reduce((sum,p)=>sum+(p.massKg??0),0);
 const unknownMassParts=leaves.filter(p=>p.massKg===null).length;
 const massKg=unknownMassParts===0?knownMassKg:null;
 const paths=new Set(leaves.map(p=>p.path));const supportGroups=(root.physics?.supportGroups??[]).map(g=>{const faces=Array.isArray(g.faces)?g.faces.map(f=>Array.isArray(f)?f:[f]):[];const members=faces.flat();if(!g.id||faces.length!==4||faces.some(f=>!f.length)||new Set(members).size!==members.length||!Array.isArray(g.dependents)||![...members,...g.dependents].every(p=>paths.has(p)))throw Error('Invalid support group '+id);return {id:g.id,faces,dependents:[...g.dependents]};});
 for(const d of doorBindings){if(d.leafPaths.some(p=>!paths.has(p)))throw Error('Unknown door leaf '+d.id);}
 const attachments=(root.physics?.attachments??[]).map(a=>{if(!paths.has(a.support)||!Array.isArray(a.dependents)||!a.dependents.every(p=>paths.has(p)))throw Error('Invalid attachment '+id);return {support:a.support,dependents:[...a.dependents]};});
 return {objectId:id,leaves,connections,anchors,mapFeatures,lights,doorBindings,supportGroups,attachments,bounds,groups:[...groups.values()],stats:{parts:leaves.length,drawCallsBefore:leaves.length,drawCallsAfter:groups.size,volumeM3,massKg,knownMassKg,unknownMassParts}};
}
// Seamless procedural PBR surfaces; shared by all parts of a material in each batch.
export function generateArchitecturePixels(T,d){
 const N=Math.min(256,mobileTextureLimit('building')),base=new T.Color(d.color),h=new Float32Array(N*N),albedo=new Uint8Array(N*N*4),normal=new Uint8Array(N*N*4),rough=new Uint8Array(N*N*4);
 const fract=x=>x-Math.floor(x),hash=(x,y)=>fract(Math.sin(x*127.1+y*311.7)*43758.5453),wave=(x,y)=>Math.sin(x*Math.PI*2)*Math.cos(y*Math.PI*2);
 const noise=(u,v,f)=>{const x=u*f,y=v*f,a=Math.floor(x),b=Math.floor(y),wrap=n=>((n%f)+f)%f,sm=t=>t*t*(3-2*t),p=sm(fract(x)),q=sm(fract(y)),at=(i,j)=>hash(wrap(i),wrap(j));return (at(a,b)*(1-p)+at(a+1,b)*p)*(1-q)+(at(a,b+1)*(1-p)+at(a+1,b+1)*p)*q;};
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){const u=i/N,v=j/N,k=j*N+i,n=hash(i,j),s=d.surface;let relief=.5,shade=1;
 if(s==='stone'||s==='roof'){const rows=s==='stone'?4:8,cols=s==='stone'?4:6,row=Math.floor(v*rows),x=fract(u*cols+(row%2)*.5),y=fract(v*rows),edge=Math.min(x,1-x,y,1-y),joint=Math.min(1,edge*24);relief=.15+.65*joint+.12*n;shade=(.56+.44*joint)*(.85+.25*hash(Math.floor(u*cols+(row%2)*.5)%cols,row));}
 else if(s==='wood'){const grain=Math.sin(2*Math.PI*(u*24+.18*wave(u*3,v*2)));relief=.5+.15*grain+.09*n;shade=.9+.15*grain;}
 else if(s==='fabric'){const a=Math.sin(u*Math.PI*128),b=Math.sin(v*Math.PI*128);relief=.5+.14*a*b+.04*n;shade=.92+.08*a*b+.04*n;}
 else if(s==='earth'){const grain=hash(Math.floor(i/3),Math.floor(j/3));relief=.35+.35*grain+.18*n;shade=.7+.3*grain+.15*n;}
 else if(s==='vegetation'){const patch=.5+.5*wave(u*9,v*11);relief=.3+.4*patch+.15*n;shade=.65+.35*patch+.12*n;}
 else if(s==='glass'){relief=.5+.025*wave(u*4,v*3);shade=.95+.05*wave(u*3,v*2);}
 else if(s==='ceramic'){relief=.5+.025*wave(u*8,v*9)+.025*n;shade=.92+.08*wave(u*4,v*3);}
 else if(s==='metal'){relief=.5+.025*n+.03*wave(u*32,v*2);shade=.88+.12*n;}
 else {relief=.45+.1*wave(u*5,v*7)+.15*n;shade=.9+.17*n;}
 // Multi-scale weathering, damp stains, moss and surface abrasion.
 const broad=noise(u,v,4),fine=.6*noise(u,v,16)+.4*noise(u,v,64),stain=Math.max(0,broad*.7+fine*.3-.58)*2;
 const moss=s==='stone'?Math.max(0,broad*.6+fine*.4-.69)*1.7:0;
 const scratch=s==='metal'?Math.pow(Math.max(0,Math.sin(2*Math.PI*(u*47+v*3))),18)*.13:0;
 const cracks=s==='plaster'?Math.pow(Math.max(0,Math.cos(2*Math.PI*(u*5+v*3+.18*wave(u*3,v*4)))),42)*.13:0;
 if(d.pattern==='carpet'){const edge=Math.min(u,1-u,v,1-v),border=edge<.12&&edge>.035,ornament=Math.abs(Math.sin(u*6*Math.PI)*Math.sin(v*10*Math.PI));shade*=border?.62:.83+.25*ornament;relief+=.08*ornament;}
 if(d.pattern==='planks'){const seam=Math.min(fract(u*7),1-fract(u*7));shade*=.6+.4*Math.min(1,seam*35);relief-=.18*Math.max(0,1-seam*35);}
 if(d.pattern==='glaze'){shade*=.95+.05*wave(u*3,v*4);relief+=.015*wave(u*7,v*5);}
 const porous=['stone','roof','plaster'].includes(s),detail=noise(u,v,32)-.5;shade*=.94+.14*(broad-.5)-stain*(s==='glass'?.04:.22)-scratch-cracks;shade+=detail*(porous?.16:s==='wood'?.09:.035);relief+=detail*(porous?.16:.035);relief+=fine*.06-cracks*.6-scratch*.4;h[k]=relief;const rgb=base.clone().convertLinearToSRGB();if(moss>0)rgb.lerp(new T.Color(0x53613a).convertLinearToSRGB(),Math.min(.6,moss));albedo.set([rgb.r,rgb.g,rgb.b].map(a=>Math.round(255*Math.max(0,Math.min(1,a*shade)))).concat(255),k*4);const q=Math.round(255*Math.max(.05,Math.min(1,(d.roughness??.9)+.10*(n-.5)+(fine-.5)*(porous?.24:.08)+stain*(s==='glass'?.02:.08))));rough.set([255,q,255,255],k*4);}
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){const dx=(h[j*N+(i+1)%N]-h[j*N+(i+N-1)%N])*2,dy=(h[((j+1)%N)*N+i]-h[((j+N-1)%N)*N+i])*2,l=Math.hypot(dx,dy,1);normal.set([Math.round(127.5*(1-dx/l)),Math.round(127.5*(1-dy/l)),Math.round(127.5*(1+1/l)),255],(j*N+i)*4);}
 return {N,albedo,normal,rough};
}
export const ARCHITECTURE_PIXEL_REVISION='1';
export function architecturePixelKey(d){return JSON.stringify([ARCHITECTURE_PIXEL_REVISION,Math.min(256,mobileTextureLimit('building')),Object.entries(d).sort(([a],[b])=>a.localeCompare(b))]);}
export function createArchitectureTextures(T,{N,albedo,normal,rough}){
 const tex=(a,srgb=false)=>{const t=new T.DataTexture(a,N,N);t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;if(srgb)t.colorSpace=T.SRGBColorSpace;t.needsUpdate=true;return t};
 // glTF packed metallic-roughness: G = roughness, B = 1 (scalar metalness preserved).
 const metallicRoughness=tex(rough);
 return {map:tex(albedo,true),normalMap:tex(normal),roughnessMap:metallicRoughness,metalnessMap:metallicRoughness};
}
const bakedArchitecturePixels=new Map();
export function registerArchitecturePixels(d,N,buffer){
 const expected=Math.min(256,mobileTextureLimit('building'));
 if(N!==expected||!(buffer instanceof ArrayBuffer)||buffer.byteLength!==N*N*12)throw Error('Invalid baked architecture pixels');
 const size=N*N*4;
 bakedArchitecturePixels.set(architecturePixelKey(d),{N,albedo:new Uint8Array(buffer,0,size),normal:new Uint8Array(buffer,size,size),rough:new Uint8Array(buffer,size*2,size)});
}
function architectureTexture(T,d){return createArchitectureTextures(T,bakedArchitecturePixels.get(architecturePixelKey(d))??generateArchitecturePixels(T,d));}
// Share immutable material textures across live building models, with reference counting.
const architectureCache=new WeakMap();
const architectureTiming=new WeakMap();
export function getArchitectureTiming(T){return {...(architectureTiming.get(T)||{hits:0,misses:0,totalTextureMs:0,maxTextureMs:0})};}
function acquireArchitectureMaterial(T,d){let cache=architectureCache.get(T);if(!cache){cache=new Map();architectureCache.set(T,cache)}const key=JSON.stringify(d);let entry=cache.get(key);if(!entry){const at=performance.now(),textures=architectureTexture(T,d),elapsed=performance.now()-at;const timing=architectureTiming.get(T)||{hits:0,misses:0,totalTextureMs:0,maxTextureMs:0};timing.misses++;timing.totalTextureMs+=elapsed;timing.maxTextureMs=Math.max(timing.maxTextureMs,elapsed);architectureTiming.set(T,timing);entry={refs:0,material:new T.MeshStandardMaterial({color:0xffffff,roughness:1,metalness:d.metalness??0,...textures})};cache.set(key,entry);entry.material.userData.architectureRelease=()=>{if(--entry.refs===0){for(const t of [entry.material.map,entry.material.normalMap,entry.material.roughnessMap])t?.dispose();entry.material.dispose();cache.delete(key)}}}else{const timing=architectureTiming.get(T);if(timing)timing.hits++;}entry.refs++;return entry.material}
const buildingGeometryPools=new WeakMap();
const sharedBuildingGeometries=new WeakSet();
export function createBuildingModel(T,master,compiled,optimized=true,lodLevel=0){
 if(![0,1,2].includes(lodLevel))throw Error('Invalid LOD level');
 const group=new T.Group();group.userData={objectId:compiled.objectId,stats:compiled.stats};
 const mat=new Map();if(!buildingGeometryPools.has(T))buildingGeometryPools.set(T,new Map());const geo=buildingGeometryPools.get(T);
 function resources(p){if(!mat.has(p.material)){const d=master.architectureMaterials[p.material];mat.set(p.material,acquireArchitectureMaterial(T,d))}
 const geometryKey=p.shape+'|'+(['cylinder','cone'].includes(p.shape)?lodLevel:0);if(!geo.has(geometryKey)){let g;if(p.shape==='box'){g=new T.BoxGeometry(1,1,1);g.translate(0,.5,0)}
 else if(['cylinder','cone'].includes(p.shape)){g=new T.CylinderGeometry(p.shape==='cone'?0:.5,.5,1,[24,12,6][lodLevel]);g.translate(0,.5,0)}
 else{const s=new T.Shape();s.moveTo(-.5,0);s.lineTo(.5,0);s.lineTo(0,1);s.closePath();g=new T.ExtrudeGeometry(s,{depth:1,bevelEnabled:false});g.translate(0,0,-.5)}geo.set(geometryKey,g);sharedBuildingGeometries.add(g)}return [geo.get(geometryKey),mat.get(p.material)]}
 if(optimized){for(const parts of compiled.groups){const [g,m]=resources(parts[0]);const mesh=new T.InstancedMesh(g,m,parts.length);parts.forEach((p,i)=>mesh.setMatrixAt(i,new T.Matrix4().fromArray(p.matrix)));mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();mesh.userData.paths=parts.map(p=>p.path);group.add(mesh)}}
 else for(const p of compiled.leaves){const [g,m]=resources(p),mesh=new T.Mesh(g,m);mesh.matrix.fromArray(p.matrix);mesh.matrixAutoUpdate=false;mesh.userData.path=p.path;group.add(mesh)}
 return group;
}
// Distance thresholds in metres; caller may apply hysteresis and swap models.
export function buildingLodLevel(distance,previous=0){
 if(!Number.isFinite(distance)||distance<0)throw Error('Invalid LOD distance');
 if(previous===2&&distance>=108)return 2;
 if(distance>=120)return 2;
 if(previous>=1&&distance>=36)return 1;
 return distance>=40?1:0;
}
// Conservative visibility: only hide after repeated confirmed occlusion.
export function buildingVisibility({inFrustum=true,occluded=false,previousHits=0,near=false}={}){
 const hits=near||!occluded?0:Math.min(3,previousHits+1);
 return {visible:inFrustum&&(near||hits<3),occlusionHits:hits};
}
// Caller supplies camera/frustum and optional occlusion evidence at a throttled cadence.
export function updateBuildingVisibility(group,frustum,occluded=false,near=false){
 group.updateWorldMatrix(true,true);
 const inFrustum=group.children.some(mesh=>frustum.intersectsObject(mesh));
 const result=buildingVisibility({inFrustum,occluded,near,previousHits:group.userData.occlusionHits??0});
 group.userData.occlusionHits=result.occlusionHits;
 group.visible=result.visible;
 return result;
}
// Pure preview integration; collision response is supplied by the caller.
export function stepBuildingGravity(part,state,dt){
 if(!Number.isFinite(dt)||dt<0||dt>.1)throw Error('Invalid physics timestep');
 const position=[...state.position],velocity=[...state.velocity];
 if(part.bodyType==='dynamic'&&part.gravityEnabled){
 for(let i=0;i<3;i++){const a=part.gravityAccelerationMps2[i];position[i]+=velocity[i]*dt+.5*a*dt*dt;velocity[i]+=a*dt;}
 }
 return {position,velocity};
}
// Vertical swept AABB contact against static supports; preview only.
export function resolveBuildingFall(part,previous,next,supports){
 if(!part.collider||part.bodyType!=='dynamic'||next.position[1]>previous.position[1])return next;
 const b=part.collider.bounds,delta=next.position.map((v,i)=>v-previous.position[i]);
 const bottom=b.min[1]+previous.position[1],target=b.min[1]+next.position[1];
 let floor=-Infinity;
 for(const support of supports){
 if(support.bodyType!=='static'||!support.collider)continue;
 const q=support.collider.bounds;
 if([0,2].every(i=>b.max[i]+next.position[i]>q.min[i]&&b.min[i]+next.position[i]<q.max[i])&&bottom>=q.max[1]-1e-8&&target<=q.max[1])floor=Math.max(floor,q.max[1]);
 }
 if(!Number.isFinite(floor))return next;
 return {position:[next.position[0],floor-b.min[1],next.position[2]],velocity:[next.velocity[0],0,next.velocity[2]]};
}
// Damage uses game durability points, not physical energy units.
export function applyBuildingDamage(part,state,damage){
 if(!Number.isFinite(damage)||damage<0)throw Error('Invalid damage');
 const max=part.destruction?.durability;
 if(!part.destruction?.enabled||!Number.isFinite(max)||max<=0)return {...state};
 const hp=state.hp??max;
 if(!Number.isFinite(hp)||hp<0||hp>max)throw Error('Invalid durability state');
 const remaining=Math.max(0,hp-damage);
 return {...state,hp:remaining,destroyed:remaining===0,justDestroyed:hp>0&&remaining===0};
}
// Bounded deterministic debris descriptors; no mutation of the source master.
export function createBuildingDebris(part,state,count=4){
 if(!state.justDestroyed||!part.destruction?.enabled||!part.collider)return [];
 if(!Number.isInteger(count)||count<2||count>8)throw Error('Invalid debris count');
 const {min,max}=part.collider.bounds;
 const axis=[0,1,2].reduce((a,b)=>max[b]-min[b]>max[a]-min[a]?b:a,0);
 const step=(max[axis]-min[axis])/count;
 if(!(step>0))return [];
 return Array.from({length:count},(_,i)=>{
 const lo=[...min],hi=[...max];lo[axis]=min[axis]+i*step;hi[axis]=i===count-1?max[axis]:lo[axis]+step;
 return {path:part.path+'/debris-'+i,shape:'box',material:part.material,bodyType:'dynamic',gravityEnabled:true,gravityAccelerationMps2:[0,-9.81,0],massKg:part.massKg==null?null:part.massKg/count,volumeM3:part.volumeM3==null?null:part.volumeM3/count,collider:{type:'box',bounds:{min:lo,max:hi}},state:{position:[0,0,0],velocity:[0,0,0]}};
 });
}
export function disposeBuildingModel(group){const seen=new Set();group.traverse(o=>{if(o.isInstancedMesh)o.dispose?.();for(const r of [o.geometry,o.material])if(r&&!seen.has(r)){seen.add(r);if(sharedBuildingGeometries.has(r))continue;if(r.isMaterial&&r.userData.architectureRelease){r.userData.architectureRelease();continue}if(r.isMaterial)for(const t of [r.map,r.normalMap,r.roughnessMap])if(t&&!seen.has(t)){seen.add(t);t.dispose()}r.dispose()}})}
