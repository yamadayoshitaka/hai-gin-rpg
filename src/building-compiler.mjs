// Shared construction compiler. All transforms are local metres, XYZ Euler degrees, Y-up.
const identity=()=>[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
const mul=(a,b)=>Array.from({length:16},(_,i)=>{const c=i>>2,r=i%4;return [0,1,2,3].reduce((s,k)=>s+a[k*4+r]*b[c*4+k],0)});
export function point(m,[x,y,z]){return [m[0]*x+m[4]*y+m[8]*z+m[12],m[1]*x+m[5]*y+m[9]*z+m[13],m[2]*x+m[6]*y+m[10]*z+m[14]]}
function vec(v,name,positive=false){if(!Array.isArray(v)||v.length!==3||v.some(x=>!Number.isFinite(x)||Math.abs(x)>100000||(positive&&x<=0)))throw Error('Invalid '+name);return v}
function transform(p){const [x,y,z]=vec(p.position,'position'),[sx,sy,sz]=vec(p.scale,'scale',true),[a,b,c]=vec(p.rotation,'rotation').map(x=>x*Math.PI/180);const [ca,cb,cc]=[a,b,c].map(Math.cos),[sa,sb,sc]=[a,b,c].map(Math.sin);
const rx=[1,0,0,0,0,ca,sa,0,0,-sa,ca,0,0,0,0,1],ry=[cb,0,-sb,0,0,1,0,0,sb,0,cb,0,0,0,0,1],rz=[cc,sc,0,0,-sc,cc,0,0,0,0,1,0,0,0,0,1],s=[sx,0,0,0,0,sy,0,0,0,0,sz,0,0,0,0,1];const m=mul(mul(mul(rx,ry),rz),s);m[12]=x;m[13]=y;m[14]=z;return m}
export function compileBuilding(master,id){
 const lookup=new Map(master.objects.map(o=>[o.id,o]));if(lookup.size!==master.objects.length)throw Error('Duplicate object ID');
 const leaves=[],connections=[],anchors=[];const root=lookup.get(id);if(!root)throw Error('Unknown object '+id);
 function visit(o,m,path,stack){if(stack.includes(o.id))throw Error('Assembly cycle '+o.id);if(stack.length>24||leaves.length>=10000)throw Error('Assembly budget exceeded');
 if(o.model?.type==='building-assembly'){
 const parts=o.design?.parts;if(!Array.isArray(parts)||!parts.length||parts.length>1000)throw Error('Invalid parts '+o.id);
 const ids=new Set(parts.map(p=>p.id));if(ids.size!==parts.length||parts.some(p=>typeof p.id!=='string'||!p.id||p.id.includes('/')))throw Error('Invalid part IDs '+o.id);
 for(const c of o.design.connections||[]){if(!ids.has(c.from)||!ids.has(c.to)||c.from===c.to)throw Error('Broken connection '+o.id);connections.push({...c,from:path+'/'+c.from,to:path+'/'+c.to})}
 for(const a of o.design.anchors||[])anchors.push({...a,id:path+'/'+a.id,position:point(m,vec(a.position,'anchor'))});
 for(const p of parts){const child=lookup.get(p.objectId);if(!child)throw Error('Missing object '+p.objectId);visit(child,mul(m,transform(p)),path+'/'+p.id,[...stack,o.id])}
 }else if(o.model?.type==='building-part'){
 if(!['box','cylinder','gable'].includes(o.model.shape))throw Error('Unsupported shape '+o.id);
 const mat=master.architectureMaterials?.[o.material];if(!mat)throw Error('Missing material '+o.material);
 const d=o.dimensions;const [w,h,z]=vec([d.width,d.height,d.depth],'dimensions',true);
 const matrix=mul(m,[w,0,0,0,0,h,0,0,0,0,z,0,0,0,0,1]);
 const corners=[-.5,.5].flatMap(x=>[0,1].flatMap(y=>[-.5,.5].map(z=>point(matrix,[x,y,z]))));
 leaves.push({path,objectId:o.id,shape:o.model.shape,material:o.material,matrix,corners,collision:o.collision});
 }else throw Error('Unsupported building component '+o.id)}
 visit(root,identity(),id,[]);
 const bounds={min:[0,1,2].map(i=>Math.min(...leaves.flatMap(p=>p.corners.map(v=>v[i])))),max:[0,1,2].map(i=>Math.max(...leaves.flatMap(p=>p.corners.map(v=>v[i]))))};
 const groups=new Map();for(const p of leaves){const key=p.shape+'|'+p.material;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(p)}
 return {objectId:id,leaves,connections,anchors,bounds,groups:[...groups.values()],stats:{parts:leaves.length,drawCallsBefore:leaves.length,drawCallsAfter:groups.size}};
}
export function createBuildingModel(T,master,compiled,optimized=true){
 const group=new T.Group();group.userData={objectId:compiled.objectId,stats:compiled.stats};
 const mat=new Map(),geo=new Map();
 function resources(p){if(!mat.has(p.material)){const d=master.architectureMaterials[p.material];mat.set(p.material,new T.MeshStandardMaterial({color:d.color,roughness:d.roughness??.9,metalness:d.metalness??0}))}
 if(!geo.has(p.shape)){let g;if(p.shape==='box'){g=new T.BoxGeometry(1,1,1);g.translate(0,.5,0)}
 else if(p.shape==='cylinder'){g=new T.CylinderGeometry(.5,.5,1,24);g.translate(0,.5,0)}
 else{const s=new T.Shape();s.moveTo(-.5,0);s.lineTo(.5,0);s.lineTo(0,1);s.closePath();g=new T.ExtrudeGeometry(s,{depth:1,bevelEnabled:false});g.translate(0,0,-.5)}geo.set(p.shape,g)}return [geo.get(p.shape),mat.get(p.material)]}
 if(optimized){for(const parts of compiled.groups){const [g,m]=resources(parts[0]);const mesh=new T.InstancedMesh(g,m,parts.length);parts.forEach((p,i)=>mesh.setMatrixAt(i,new T.Matrix4().fromArray(p.matrix)));mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();mesh.userData.paths=parts.map(p=>p.path);group.add(mesh)}}
 else for(const p of compiled.leaves){const [g,m]=resources(p),mesh=new T.Mesh(g,m);mesh.matrix.fromArray(p.matrix);mesh.matrixAutoUpdate=false;mesh.userData.path=p.path;group.add(mesh)}
 return group;
}
export function disposeBuildingModel(group){const seen=new Set();group.traverse(o=>{for(const r of [o.geometry,o.material])if(r&&!seen.has(r)){seen.add(r);r.dispose()}})}
