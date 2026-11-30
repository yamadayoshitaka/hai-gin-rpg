import * as T from 'three';
import {P19_REFERENCES} from './face-reference-p19.mjs';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),clamp=T.MathUtils.clamp;
const names=o=>[o.name,o.parent?.name,o.geometry?.name,...[].concat(o.material||[]).map(m=>m.name)].join(' ');
const beard=o=>/^GARAN_(FACIAL_GROOM|MOUSTACHE|CHIN_BEARD|SIDEBURN|EYEBROW)/i.test(o.name);
const cameras={front:[1,0,1],side:[0,1,.85],back:[-1,0,.45],oblique:[Math.SQRT1_2,Math.SQRT1_2,.35]};
function worldBounds(o,inv){const b=new T.Box3(),a=o.geometry.attributes.position,m=inv.clone().multiply(o.matrixWorld);for(let i=0;i<a.count;i++)b.expandByPoint(V().fromBufferAttribute(a,i).applyMatrix4(m));return b}
function boundsBy(nodes,inv,pattern){const b=new T.Box3();for(const o of nodes)if(pattern.test(names(o)))b.union(worldBounds(o,inv));return b}
function solve(A,B){
 const a=A.map((r,i)=>[...r,B[i]]),n=a.length;
 for(let i=0;i<n;i++){let best=i;for(let j=i+1;j<n;j++)if(Math.abs(a[j][i])>Math.abs(a[best][i]))best=j;[a[i],a[best]]=[a[best],a[i]];const d=a[i][i];if(Math.abs(d)<1e-9)throw Error('P19 singular landmark field');for(let k=i;k<=n;k++)a[i][k]/=d;for(let j=0;j<n;j++){if(j===i)continue;const f=a[j][i];for(let k=i;k<=n;k++)a[j][k]-=f*a[i][k]}}
 return a.map(r=>r[n]);
}
// Similarity registration from eye midpoint and provisional skull crown-eye
// distance. Each visible landmark is triangulated by weighted least squares.
// Occluded/illustrated features are estimates, not anatomical scans.
function targetFor(key,source,ec,h,ref){
 let aa=.12,bb=0,cc=.12,dx=.12*(source.x-ec.x),dz=.12*(source.z-ec.z),dy=0,wy=0,observations=0;
 for(const [name,[a,b,w]] of Object.entries(cameras)){const v=ref.views[name],p=v.points[key];if(!p)continue;
  const x=(p[0]-v.center[0])*h/ref.h,y=(v.center[1]-p[1])*h/ref.h;
  aa+=w*a*a;bb+=w*a*b;cc+=w*b*b;dx+=w*a*x;dz+=w*b*x;dy+=w*y;wy+=w;observations++;
 }
 if(!observations)return null;
 const det=aa*cc-bb*bb;
 return {p:V(ec.x+(dx*cc-dz*bb)/det,ec.y+dy/wy,ec.z+(dz*aa-dx*bb)/det),observations};
}
export function regressP19Face(root,skin,id,{isEyeGlobe,isHair}){
 const ref=P19_REFERENCES[id];if(!ref)throw Error('P19 reference not found');
 root.updateMatrixWorld(true);skin.geometry.computeBoundingBox();
 const inv=skin.matrixWorld.clone().invert(),nodes=[];root.traverse(o=>{if(o.isMesh&&o.geometry.attributes.position&&!isHair(o)&&!beard(o))nodes.push(o)});
 const eyeNodes=nodes.filter(isEyeGlobe),allEyes=new T.Box3();for(const o of eyeNodes)allEyes.union(worldBounds(o,inv));
 if(eyeNodes.length<2||allEyes.isEmpty())throw Error('P19 eye anatomy missing');
 const ec=allEyes.getCenter(V()),h=skin.geometry.boundingBox.max.y-ec.y;
 if(!Number.isFinite(h)||h<.035||h>.22)throw Error('P19 invalid skull-eye scale');
 const eyes=[new T.Box3(),new T.Box3()];
 for(const o of eyeNodes){const a=o.geometry.attributes.position,m=inv.clone().multiply(o.matrixWorld);for(let i=0;i<a.count;i++){const v=V().fromBufferAttribute(a,i).applyMatrix4(m);eyes[v.x<ec.x?0:1].expandByPoint(v)}}
 if(eyes.some(b=>b.isEmpty()))throw Error('P19 left/right eyes missing');
 const eg=eyes.map(b=>b.getCenter(V())),lip=boundsBy(nodes,inv,/upper[_ -]?lip|lower[_ -]?lip|(?:^|[_ -])lips?(?:$|[_ -])|mouth[_ -]?rim|唇/i);
 const lp=lip.getCenter(V()),lipValid=!lip.isEmpty()&&lp.y<ec.y-h*.25&&lp.y>ec.y-h*.95&&Math.abs(lp.x-ec.x)<h*.2;
 const p=skin.geometry.attributes.position,proxyMat=new T.MeshBasicMaterial({side:T.DoubleSide}),proxy=new T.Mesh(skin.geometry,proxyMat),ray=new T.Raycaster();proxy.updateMatrixWorld(true);
 const surface=(x,y)=>{ray.set(V(x,y,ec.z+h*4),V(0,0,-1));return ray.intersectObject(proxy,false)[0]?.point||null};
 const mouth=lipValid?lp:surface(ec.x,ec.y-h*.58);if(!mouth){proxyMat.dispose();throw Error('P19 mouth anchor missing')}
 const lipSize=lipValid?lip.getSize(V()):V(h*.47,h*.08,0);
 let chin=null,chinFront=-Infinity;const rows=[];
 for(let i=0;i<=30;i++){const y=mouth.y-h*(.18+.52*i/30),v=surface(ec.x,y);if(v){rows.push(v);chinFront=Math.max(chinFront,v.z)}}
 for(const v of rows)if(v.z>=chinFront-h*.13)chin=v;
 if(!chin){proxyMat.dispose();throw Error('P19 chin profile missing')}
 function lateral(y,side,frontOnly=true){let best=null,score=-Infinity;for(let i=0;i<p.count;i++){const v=V().fromBufferAttribute(p,i);if(Math.abs(v.y-y)>h*.038||(frontOnly&&v.z<ec.z-h*.20))continue;const s=side*(v.x-ec.x);if(s>score){best=v;score=s}}return best}
 function centralNose(){let best=null;for(let i=0;i<=18;i++){const v=surface(ec.x,ec.y-h*(.10+.43*i/18));if(v&&(!best||v.z>best.z))best=v}return best}
 const source={eyeL:eg[0],eyeR:eg[1],nose:centralNose(),mouth,chin,upperLip:surface(mouth.x,mouth.y+Math.max(h*.025,lipSize.y*.27)),lowerLip:surface(mouth.x,mouth.y-Math.max(h*.025,lipSize.y*.27)),cornerL:surface(mouth.x-lipSize.x*.43,mouth.y),cornerR:surface(mouth.x+lipSize.x*.43,mouth.y),forehead:surface(ec.x,ec.y+h*.31)};
 for(const [j,s,L] of [[0,-1,'L'],[1,1,'R']]){
  const e=eg[j],b=eyes[j],r=b.getSize(V()).x*.45;
  source['brow'+L]=surface(e.x,e.y+h*.16);
  source['outer'+L]=surface(e.x+s*r,e.y);source['inner'+L]=surface(e.x-s*r,e.y);
  source['cheek'+L]=lateral(ec.y-h*.30,s);source['jaw'+L]=lateral(mouth.y+(chin.y-mouth.y)*.58,s);
  source['ear'+L]=lateral(ec.y-h*.10,s,false);
 }
 proxyMat.dispose();
 const controls=[];
 for(const [key,point] of Object.entries(source)){if(!point)continue;const t=targetFor(key,point,ec,h,ref);if(!t)continue;const d=t.p.clone().sub(point);
  // Inferred occluded landmarks and small illustration inconsistencies must
  // not tear the source topology. Limit each displacement, not eye UVs.
  const limit=/^eye/.test(key)?h*.13:/ear/.test(key)?h*.16:h*.23;
  if(d.length()>limit)d.setLength(limit);
  controls.push({key,point:point.clone(),target:t.p,delta:d,observations:t.observations});
 }
 if(controls.length<15)throw Error('P19 insufficient facial control landmarks '+controls.length);
 // Fixed posterior skull and neck anchors, so the bust attachment is stable.
 for(const y of [chin.y-h*.34,chin.y-h*.60])for(const x of [-.5,0,.5])controls.push({key:'fixed-neck',point:V(ec.x+x*h,y,ec.z-h*.15),delta:V(),target:null,observations:0});
 const sigma=h*.24,gauss=(a,b)=>Math.exp(-a.distanceToSquared(b)/(2*sigma*sigma));
 const A=controls.map((a,i)=>controls.map((b,j)=>gauss(a.point,b.point)+(i===j?.035:0)));
 const coeff=[0,1,2].map(k=>solve(A,controls.map(c=>c.delta.getComponent(k))));
 const fade=y=>T.MathUtils.smoothstep(y,chin.y-h*.46,chin.y-h*.12);
 let gain=1;
 function warp(q){const d=V(),f=fade(q.y)*gain;if(f<1e-5)return q.clone();for(let i=0;i<controls.length;i++){const a=gauss(q,controls[i].point)*f;d.x+=coeff[0][i]*a;d.y+=coeff[1][i]*a;d.z+=coeff[2][i]*a}if(d.length()>h*.28)d.setLength(h*.28);return q.clone().add(d)}
 const eps=h*.001,jac=new T.Matrix3();
 function derivative(q,fn){const v=fn(q),x=fn(q.clone().add(V(eps,0,0))).sub(v).multiplyScalar(1/eps),y=fn(q.clone().add(V(0,eps,0))).sub(v).multiplyScalar(1/eps),z=fn(q.clone().add(V(0,0,eps))).sub(v).multiplyScalar(1/eps);return jac.set(x.x,y.x,z.x,x.y,y.y,z.y,x.z,y.z,z.z)}
 let minJac=Infinity;
 for(let i=0;i<9;i++){minJac=Infinity;for(const c of controls)minJac=Math.min(minJac,derivative(c.point,warp).determinant());if(minJac>.30)break;gain*=.72}
 if(minJac<=.30)throw Error('P19 facial field Jacobian invalid');
 const eyeDeltas=eg.map(e=>warp(e).sub(e));
 const landmarks=controls.filter(c=>c.target).map(c=>{const q=warp(c.point);return {name:c.key,source:c.point.toArray(),target:c.target.toArray(),result:q.toArray(),before:c.point.distanceTo(c.target)/h,after:q.distanceTo(c.target)/h,observations:c.observations}});
 const rms=key=>Math.sqrt(landmarks.reduce((n,r)=>n+r[key]**2,0)/landmarks.length);
 const beforeRms=rms('before'),afterRms=rms('after');if(afterRms>beforeRms+1e-6)throw Error('P19 landmark regression worsened');
 // Apply a common field to skin, lashes, eyelids, lips, teeth and mouth cavity.
 // Move the eye components rigidly per side; retain all UVs/iris textures.
 let changed=0;const eyeSet=new Set(eyeNodes);
 for(const o of nodes){const old=o.geometry,g=old.clone(),a=g.attributes.position,local=inv.clone().multiply(o.matrixWorld),back=local.clone().invert(),morph=g.morphAttributes.position||[],relative=g.morphTargetsRelative,norm=g.attributes.normal,mn=g.morphAttributes.normal||[],eye=eyeSet.has(o),normalMatrix=new T.Matrix3();
  for(let i=0;i<a.count;i++){
   const v=V().fromBufferAttribute(a,i),q=v.clone().applyMatrix4(local),ed=eyeDeltas[q.x<ec.x?0:1],fn=eye?(p=>p.clone().add(ed)):warp,w=fn(q).applyMatrix4(back);
   a.setXYZ(i,w.x,w.y,w.z);
   for(const m of morph){const v1=V().fromBufferAttribute(m,i);if(relative)v1.add(v);const dst=fn(v1.applyMatrix4(local)).applyMatrix4(back);if(relative)dst.sub(w);m.setXYZ(i,dst.x,dst.y,dst.z)}
   if(norm&&!eye){const f=p=>warp(p.clone().applyMatrix4(local)).applyMatrix4(back),mat=derivative(v,f);if(mat.determinant()>.05){
    normalMatrix.copy(mat).invert().transpose();const n=V().fromBufferAttribute(norm,i),nn=n.clone().applyMatrix3(normalMatrix).normalize();norm.setXYZ(i,nn.x,nn.y,nn.z);
    for(const m of mn){const z=V().fromBufferAttribute(m,i);if(relative)z.add(n);z.applyMatrix3(normalMatrix).normalize();if(relative)z.sub(nn);m.setXYZ(i,z.x,z.y,z.z)}
   }}
  }
  a.needsUpdate=true;for(const m of [...morph,...mn])m.needsUpdate=true;if(norm)norm.needsUpdate=true;
  if(g.attributes.tangent&&g.index&&g.attributes.uv&&norm&&!eye)g.computeTangents();
  g.computeBoundingBox();g.computeBoundingSphere();o.geometry=g;changed++;
 }
 root.updateMatrixWorld(true);
 // Report all visible four-view landmark residuals separately.
 const views={};for(const [name,[a,b]] of Object.entries(cameras)){const v=ref.views[name],rows=[];for(const r of landmarks){const p=v.points[r.name];if(!p)continue;const measure=q=>Math.hypot(v.center[0]+(a*(q[0]-ec.x)+b*(q[2]-ec.z))*ref.h/h-p[0],v.center[1]-(q[1]-ec.y)*ref.h/h-p[1]);rows.push({name:r.name,before:measure(r.source),after:measure(r.result)})}views[name]={count:rows.length,beforeRms:Math.sqrt(rows.reduce((s,r)=>s+r.before**2,0)/Math.max(1,rows.length)),afterRms:Math.sqrt(rows.reduce((s,r)=>s+r.after**2,0)/Math.max(1,rows.length)),rows}}
 const newEyes=new T.Box3();for(const o of eyeNodes)newEyes.union(worldBounds(o,inv));
 return {eyes:newEyes,faceAnchors:{mouth:warp(mouth),chin:warp(chin)},report:{sourceHash:ref.sha256,sourceFile:ref.file,landmarks,views,beforeRms,afterRms,gain,minJac,meshes:changed,eyeTranslations:eyeDeltas.map(d=>d.toArray()),eyeUVPreserved:true,sourceLip:lipValid?'named lip mesh':'skin surface estimate',visualApproval:false}};
}
