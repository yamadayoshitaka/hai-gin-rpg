import * as T from 'three';
import {CAST_FACE_DESIGNS,CAST_FACE_SOURCE,CAST_FACE_MORPHS} from './cast-face-design-v779.mjs';
import {CAST_WARDROBES} from './equipment-studio-design.mjs';
import {INDEPENDENT_HAIR_CATALOG} from './independent-hair-library-v1.js';
import {buildIndependentHairMesh,measureBaldHeadSurface} from './independent-hair-mesh-v1.js';
import {sculptIndependentMaleHair} from './male-layered-hair-v7913.js?v=7922';
import {addGaranFacialHair} from './garan-facial-groom-v7916.js?v=7920';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),bell=(v,c,w)=>Math.exp(-.5*((v-c)/w)**2);
const smooth=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)};
const sourceCache=new WeakMap();
function source(loader){if(!sourceCache.has(loader))sourceCache.set(loader,loader.loadAsync(CAST_FACE_SOURCE).then(g=>g.scene).catch(e=>{sourceCache.delete(loader);throw e}));return sourceCache.get(loader)}
const metal=(color,roughness=.65)=>new T.MeshStandardMaterial({color,roughness,metalness:0});
function disposal(root){root.traverse(o=>{if(o.isMesh){o.geometry.dispose();for(const m of [].concat(o.material))m.dispose()}})}
// Preserve the indexed anatomical skin and eye meshes. Identity morphs are baked
// into a private geometry clone, not exported as editable sliders.
// Trim donor shoulders physically, not only with a runtime clipping plane.
// Keep 3 mm of neck below the existing attachment cross-section.
function trimNeck(g,cut=-.065){
 const attrs=Object.entries(g.attributes),data=Object.fromEntries(attrs.map(([k,a])=>[k,Array.from(a.array)])),p=g.attributes.position,index=g.index,edges=new Map(),tri=[];
 const y=i=>data.position[i*3+1];
 function edge(a,b){const key=Math.min(a,b)+':'+Math.max(a,b);if(edges.has(key))return edges.get(key);const t=(cut-y(a))/(y(b)-y(a)),i=data.position.length/3;
 for(const [k,v] of attrs)for(let j=0;j<v.itemSize;j++)data[k].push(data[k][a*v.itemSize+j]*(1-t)+data[k][b*v.itemSize+j]*t);edges.set(key,i);return i}
 for(let i=0;i<(index?.count||p.count);i+=3){const old=[0,1,2].map(j=>index?index.getX(i+j):i+j),poly=[];for(let j=0;j<3;j++){const a=old[j],b=old[(j+1)%3],A=y(a)>=cut,B=y(b)>=cut;if(A)poly.push(a);if(A!==B)poly.push(edge(a,b))}for(let j=1;j<poly.length-1;j++)tri.push(poly[0],poly[j],poly[j+1])}
 const used=[...new Set(tri)],map=new Map(used.map((v,i)=>[v,i]));for(const [k,v] of attrs){const a=new Float32Array(used.length*v.itemSize);for(let i=0;i<used.length;i++)for(let j=0;j<v.itemSize;j++)a[i*v.itemSize+j]=data[k][used[i]*v.itemSize+j];g.setAttribute(k,new T.BufferAttribute(a,v.itemSize,v.normalized))}
 g.setIndex(tri.map(i=>map.get(i)));g.clearGroups();g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();return g
}
function bakedSkin(node,d,sex,independent=false){
 const g=node.geometry.clone(),p=g.attributes.position,targets=g.morphAttributes.position||[],dict=node.morphTargetDictionary||{};
 for(let i=0;i<p.count;i++){let x=p.getX(i),y=p.getY(i),z=p.getZ(i);for(const [name,amount] of Object.entries(d.shape)){const a=targets[dict[name]];if(!a)throw Error('donor lacks '+name);x+=amount*(a.getX(i)-(g.morphTargetsRelative?0:p.getX(i)));y+=amount*(a.getY(i)-(g.morphTargetsRelative?0:p.getY(i)));z+=amount*(a.getZ(i)-(g.morphTargetsRelative?0:p.getZ(i)))}p.setXYZ(i,x,y,z)}
 g.morphAttributes={};g.applyMatrix4(node.matrixWorld);g.computeBoundingBox();
 const box=g.boundingBox.clone(),top=box.max.y,center=(box.min.x+box.max.x)/2;
 // CC0 donor has a bust, not only a skull. Align crown to existing R20 contract.
 const dy=.186-top;g.translate(-center,dy,0);const a=g.attributes.position;
 for(let i=0;i<a.count;i++){let x=a.getX(i),y=a.getY(i),z=a.getZ(i);const front=smooth(.022,.080,z),j=bell(y,-.016,.041)*smooth(.018,.062,Math.abs(x))*front,chin=bell(y,-.027,.026)*bell(x,0,.041)*front;const jaw=sex==='female'?-.05:.035;
  x*=1+j*(jaw+d.shape.JawWidth*.10);y+=chin*d.shape.ChinLength*.009;z+=chin*d.shape.ChinLength*.005;
  const eye=bell(Math.abs(x),.035,.021)*bell(y,.073,.017)*front;y+=eye*d.eyeTilt*(Math.abs(x)-.033)*.28;
  if(independent){const j=bell(y,-.012,.035)*smooth(.024,.055,Math.abs(x)),c=bell(y,.032,.030)*bell(Math.abs(x),.051,.022)*front,old=d.id==='garan',ninja=d.id==='shion',nose=bell(x,0,.018)*bell(y,.034,.025)*front,brow=bell(Math.abs(x),.035,.025)*bell(y,.095,.016)*front;
   x*=1+(old?.12:ninja?.03:.08)*j;z+=(old?.0048:.0032)*brow+(old?.005:.002)*nose+(old?.002:.003)*c;z-=.0025*bell(y,.004,.010)*bell(x,0,.031)*front;}
  a.setXYZ(i,x,y,z);
 }
 const tone=new T.Color(d.skin),lip=new T.Color(sex==='female'?0xa86c65:independent?0xa17d6b:0x99655d),brow=new T.Color(d.hairColor),out=new Float32Array(a.count*3);
 for(let i=0;i<a.count;i++){const x=a.getX(i),y=a.getY(i),z=a.getZ(i),front=smooth(.048,.090,z),lipMask=bell(y,.004,.008)*bell(x,0,.025)*front,under=bell(Math.abs(x),.034,.024)*bell(y,.058,.009)*front,blush=bell(Math.abs(x),.053,.025)*bell(y,.035,.024)*front,c=tone.clone().lerp(lip,lipMask*(independent?.36:.61)).lerp(new T.Color(0xb98578),under*.15+blush*.11);if(sex==='male'&&['garan','vald','vess','leon','grad'].includes(d.id)){const beard=bell(y,-.013,.025)*smooth(.028,.065,Math.abs(x))*front;c.lerp(brow,beard*.18)}out.set(c.toArray(),i*3)}
 g.setAttribute('color',new T.BufferAttribute(out,3));a.needsUpdate=true;g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();
 return {geometry:trimNeck(g),offset:V(-center,dy,0)};
}
// Localized displacement of original continuous facial skin, with zero movement
// at neck and scalp. These are draft expression targets; mouth cavity/teeth are
// not fabricated as part of a closed donor surface.
function morphSkin(mesh,d){
 const g=mesh.geometry,p=g.attributes.position;g.morphTargetsRelative=true;g.morphAttributes.position=[];
 for(const name of CAST_FACE_MORPHS){const delta=new Float32Array(p.count*3);
  for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),front=smooth(.035,.093,z),mouth=bell(y,.005,.020)*bell(x,0,.033)*front,corner=bell(Math.abs(x),.023,.011)*bell(y,.005,.015)*front,brow=bell(Math.abs(x),.036,.024)*bell(y,.096,.019)*front,eye=bell(Math.abs(x),.034,.022)*bell(y,.072,.012)*front,lower=bell(y,-.012,.026)*bell(x,0,.045)*front* smooth(-.059,-.028,y);
   let dx=0,dy=0,dz=0;
   if(name==='emotionJoy'||name==='emotionFun'){const k=name==='emotionFun'?1:.66;dx+=x*mouth*.10*k;dy+=.007*corner*k-.003*lower*k;dz+=.002*corner*k}
   if(name==='emotionAnger'){dy-=.007*brow*(1-smooth(.025,.054,Math.abs(x)));dy-=.003*corner;dz+=.002*mouth}
   if(name==='emotionSad'){dy-=.005*corner;dy+=.007*brow*(1-smooth(.025,.054,Math.abs(x)))}
   if(name==='surprised'){dy+=.008*brow-.006*lower;dx-=x*mouth*.09}
   if(name.startsWith('blink_')){const left=name.endsWith('_L');if((x>0)===left){dy+=(.072-y)*eye*.88;dz+=.001*eye}}
   if(name.startsWith('viseme_')||name==='jawOpen'){const v=name.at(-1),k=name==='jawOpen'?1:({A:.8,I:.26,U:.35,E:.46,O:.68}[v]||.4);dy-=.009*lower*k;dy+=.0015*mouth*k;dx+=x*mouth*({I:.16,E:.10,U:-.23,O:-.17,A:.01}[v]||0);dz+=mouth*({U:.004,O:.003}[v]||.001)}
   delta.set([dx,dy,dz],i*3);
  }
  const at=new T.BufferAttribute(delta,3);at.name=name;g.morphAttributes.position.push(at)
 }mesh.updateMorphTargets();
}
function browMeshes(root,skin,d){const p=skin.geometry.attributes.position;
 for(const side of [-1,1]){const pts=[];for(let i=0;i<=14;i++){const t=i/14,x=side*(.016+.047*t),y=.094+.004*Math.sin(Math.PI*t)+d.eyeTilt*.012*(t-.5),best=[];for(let j=0;j<p.count;j++){const z=p.getZ(j);if(z<.035)continue;const dist=Math.hypot(p.getX(j)-x,p.getY(j)-y);if(dist<.009)best.push([dist,z])}best.sort((a,b)=>a[0]-b[0]);let z=.083;if(best.length){const s=best.slice(0,6),w=s.map(a=>1/(.0005+a[0]));z=s.reduce((n,a,i)=>n+a[1]*w[i],0)/w.reduce((a,b)=>a+b,0)}pts.push(V(x,y,z+.0017))}
 const geo=new T.TubeGeometry(new T.CatmullRomCurve3(pts),24,.0014,6,false),m=new T.Mesh(geo,metal(d.hairColor,.9));m.name='BROW_'+(side>0?'L':'R');root.add(m);
 }
}
export async function createCastHead(loader,id,{independentMale=false}={}){
 const d=CAST_FACE_DESIGNS[id],p=CAST_WARDROBES[id];if(!d||!p)throw Error('unknown cast '+id);
 const donor=await source(loader);donor.updateMatrixWorld(true);const nodes=[];donor.traverse(o=>{if(o.isMesh)nodes.push(o)});const sourceSkin=nodes.find(o=>o.morphTargetDictionary?.JawWidth!==undefined);if(!sourceSkin)throw Error('anatomical face donor not available');
 const root=new T.Group();root.name=id+'_FACE_CANDIDATE_V779';const faceGroup=new T.Group();faceGroup.name='R8_SKIN';root.add(faceGroup);
 const baked=bakedSkin(sourceSkin,d,p.sex,independentMale),skin=new T.Mesh(baked.geometry,new T.MeshStandardMaterial({vertexColors:true,color:0xffffff,roughness:.73,side:T.DoubleSide}));skin.name='R8_SKIN_surface';faceGroup.add(skin);morphSkin(skin,d);
 for(const node of nodes.filter(o=>/iris|sclera/i.test(o.name))){const g=node.geometry.clone();g.applyMatrix4(node.matrixWorld);g.translate(...baked.offset.toArray());const isIris=/iris/i.test(node.name),m=new T.Mesh(g,metal(isIris?d.iris:0xe2ded9,isIris?.32:.4));m.name=(isIris?'IRIS_':'SCLERA_')+(/\.L$|L$/.test(node.name)?'L':'R');root.add(m)}
 browMeshes(root,skin,d);
 if(independentMale){
  if(!['commander-male','garan','shion'].includes(id))throw Error('P14 male cast only');
  const eyes=new T.Box3();root.updateMatrixWorld(true);root.traverse(o=>{if(o.isMesh&&/^(IRIS|SCLERA)_/.test(o.name))eyes.union(new T.Box3().setFromObject(o))});
  if(eyes.isEmpty())throw Error('P14 eye landmarks missing');
  const hair=sculptIndependentMaleHair(skin,root,eyes,id,d.hairColor);root.add(hair);
  if(id==='garan')addGaranFacialHair(root,skin);
  root.name=id+'_P14_INDEPENDENT_CANDIDATE';root.userData={castId:id,source:CAST_FACE_SOURCE,faceShape:d.shape,faceStatus:'independent donor candidate; not E106 or orthographic reconstruction',hairMethod:'P14 bespoke geometry',visualApproval:false};
  return {root,skin,hair,dispose:()=>disposal(root)};
 }
 const h=INDEPENDENT_HAIR_CATALOG[p.sex][d.hair-1];if(!h)throw Error('invalid same-sex hairstyle');
 const hairSource=await loader.loadAsync(h.path),scalp=measureBaldHeadSurface(T,root),fitted=buildIndependentHairMesh(T,hairSource.scene,{headSize:{width:scalp.width,height:scalp.height,depth:scalp.depth},headScalp:{...scalp,frontZ:scalp.front},color:'#'+d.hairColor.toString(16).padStart(6,'0')});
 fitted.root.updateMatrixWorld(true);
 const hair=new T.Group();hair.name='CAST_HAIR_'+id;const normal=fitted.root.getObjectByName('intact-original-glb');normal.traverse(o=>{if(!o.isMesh)return;const geo=o.geometry.clone();geo.applyMatrix4(o.matrixWorld);const m=new T.Mesh(geo,Array.isArray(o.material)?o.material.map(x=>x.clone()):o.material.clone());m.name='HAIR_'+o.name;hair.add(m)});if(!hair.children.length)throw Error('empty fitted hair');fitted.dispose();disposal(hairSource.scene);
 root.add(hair);root.userData={castId:id,faceStatus:d.review,source:CAST_FACE_SOURCE,hairSource:h.path,hairLicense:'Vincent Freelance CC BY 4.0',faceShape:d.shape};return {root,skin,hair,dispose:()=>disposal(root)};
}
