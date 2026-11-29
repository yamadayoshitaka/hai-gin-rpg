import * as T from 'three';
import {PRIORITY_SIX,STAGE1_SOURCE,STAGE1_VERSION,STAGE1_MORPH_NAMES,STAGE1_REFERENCE_RULE} from './cast-priority-face-design-v780.mjs';
import {INDEPENDENT_HAIR_CATALOG} from './independent-hair-library-v1.js';
import {measureBaldHeadSurface,buildIndependentHairMesh} from './independent-hair-mesh-v1.js';
const cache=new WeakMap(),V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),bell=(x,c,w)=>Math.exp(-.5*((x-c)/w)**2),smooth=(a,b,x)=>{const u=clamp((x-a)/(b-a));return u*u*(3-2*u)};
function base(loader){if(!cache.has(loader))cache.set(loader,loader.loadAsync(STAGE1_SOURCE).then(g=>g.scene).catch(e=>{cache.delete(loader);throw e}));return cache.get(loader)}
// Same native v121 anatomical space for skin, lids, lashes, brows and mouth.
// Scalp, ears and attachment neck remain protected from the local sculpt.
function warp(x,y,z,d){
 const ax=Math.abs(x),front=smooth(.040,.119,z),neck=smooth(.105,.159,y),guard=(1-smooth(.105,.132,ax))*neck*front;
 const jaw=bell(y,.161,.052)*smooth(.025,.071,ax),cheek=bell(ax,.075,.030)*bell(y,.246,.043),nose=bell(x,0,.023)*bell(y,.267,.045),wings=bell(ax,.022,.014)*bell(y,.248,.019),lip=bell(x,0,.044)*bell(y,.232,.015),chin=bell(x,0,.042)*bell(y,.145,.023),brow=bell(ax,.043,.027)*bell(y,.332,.022),eye=bell(ax,.042,.027)*bell(y,.306,.019);
 let dx=(x*d.jaw*jaw+x*d.noseWidth*wings+x*d.mouthWidth*lip)*guard,dy=(d.chin*chin+d.eyeTilt*(ax-.04)*eye)*guard,dz=(d.cheek*cheek+d.nose*nose+d.lip*lip+d.brow*brow)*guard;
 // Age-specific hollows, jowls and forehead creases. Keep young faces smooth.
 const jowl=bell(ax,.062,.025)*bell(y,.173,.026),under=bell(ax,.044,.025)*bell(y,.285,.015),temple=bell(ax,.088,.025)*bell(y,.341,.031),fold=bell(ax,.032+(.246-y)*.45,.0045)*bell(y,.228,.027);
 const crease=[.353,.370,.386].reduce((a,c)=>a+bell(y,c+.002*Math.cos(x*35),.0018),0)*bell(ax,.04,.043);
 dy-=d.age*(.009*jowl+.004*cheek)*guard;dz+=d.age*(.0035*jowl-.0028*under-.0035*temple-.0012*fold-.0007*crease)*guard;
 return [x+dx,y+dy,z+dz];
}
// Keep the entire face source in canonical skin-local coordinates before
// transforming every base vertex and relative expression delta together.
// Target crown .186, chin around -.03, head-length ~.216 m for existing body fit.
function coords(v,d,top,scale){const q=warp(v.x,v.y,v.z,d);return V(q[0]*scale,(q[1]-top)*scale+.186,(q[2]-.025)*scale)}
function baked(node,inv,d,top,scale){
 const g=node.geometry.clone(),p=g.attributes.position,n=g.attributes.normal,trans=inv.clone().multiply(node.matrixWorld),base=p.array.slice();
 const oldMorph=g.morphAttributes.position||[],newMorph=oldMorph.map(a=>({a,values:a.array.slice()}));
 const a=V(),b=V();for(let i=0;i<p.count;i++){const k=i*3;a.set(base[k],base[k+1],base[k+2]).applyMatrix4(trans);const q=coords(a,d,top,scale);p.setXYZ(i,...q.toArray());for(const m of newMorph){b.set(m.values[k],m.values[k+1],m.values[k+2]);if(g.morphTargetsRelative)b.add(V(base[k],base[k+1],base[k+2]));b.applyMatrix4(trans);const end=coords(b,d,top,scale);if(g.morphTargetsRelative)end.sub(q);m.a.setXYZ(i,...end.toArray())}}
 g.morphTargetsRelative=true;delete g.morphAttributes.normal;g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();p.needsUpdate=true;
 const dict=node.morphTargetDictionary||{};for(const [name,i] of Object.entries(dict))if(oldMorph[i])oldMorph[i].name=STAGE1_MORPH_NAMES[name]||name;
 if(n)n.needsUpdate=true;return g;
}
// Clip only the bust below the neck attachment, carrying ALL attributes and
// native morph targets through edge interpolation. Do not cut lips or scalp.
function trim(g,cut=-.069){
 const attrs=[...Object.entries(g.attributes),...(g.morphAttributes.position||[]).map((a,i)=>['morph:'+i,a])],data=Object.fromEntries(attrs.map(([k,a])=>[k,Array.from(a.array)])),p=g.attributes.position,idx=g.index,edges=new Map(),tris=[];
 const y=i=>data.position[i*3+1];
 function edge(a,b){const key=Math.min(a,b)+':'+Math.max(a,b);if(edges.has(key))return edges.get(key);const t=(cut-y(a))/(y(b)-y(a)),i=data.position.length/3;for(const [k,v] of attrs)for(let j=0;j<v.itemSize;j++)data[k].push(data[k][a*v.itemSize+j]*(1-t)+data[k][b*v.itemSize+j]*t);edges.set(key,i);return i}
 for(let i=0;i<(idx?.count||p.count);i+=3){const old=[0,1,2].map(j=>idx?idx.getX(i+j):i+j),poly=[];for(let j=0;j<3;j++){const a=old[j],b=old[(j+1)%3],A=y(a)>=cut,B=y(b)>=cut;if(A)poly.push(a);if(A!==B)poly.push(edge(a,b))}for(let j=1;j<poly.length-1;j++)tris.push(poly[0],poly[j],poly[j+1])}
 const used=[...new Set(tris)],map=new Map(used.map((v,i)=>[v,i]));for(const [k,v] of attrs){const a=new Float32Array(used.length*v.itemSize);for(let i=0;i<used.length;i++)for(let j=0;j<v.itemSize;j++)a[i*v.itemSize+j]=data[k][used[i]*v.itemSize+j];const at=new T.BufferAttribute(a,v.itemSize,v.normalized);at.name=v.name;if(k.startsWith('morph:'))g.morphAttributes.position[Number(k.slice(6))]=at;else g.setAttribute(k,at)}
 g.setIndex(tris.map(i=>map.get(i)));g.clearGroups();g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();return g;
}
const irisPalette={'blue-gray':[81,106,133],'steel-blue':[78,101,119],'gray-blue':[91,109,125],'hazel-green':[93,108,66],'gray-brown':[83,79,72]};
// Retain v121 UV eye's pupil and limbal ring. Replace only the annular iris
// pigment, using the original UV map and radial texture detail.
function eyeMap(map,kind){
 if(!map?.image)throw Error('v121 UV eye texture missing');const c=document.createElement('canvas'),n=512;c.width=c.height=n;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(map.image,0,0,n,n);const im=x.getImageData(0,0,n,n),a=im.data,p=irisPalette[kind]||irisPalette['blue-gray'];
 for(let j=0;j<n;j++)for(let i=0;i<n;i++){const k=(j*n+i)*4,r=Math.hypot(i+.5-n/2,j+.5-n/2)/(n/2);if(r<.193||r>.493)continue;const f=smooth(.193,.218,r)*(1-smooth(.45,.493,r)),l=(a[k]*.299+a[k+1]*.587+a[k+2]*.114)/110;for(let z=0;z<3;z++)a[k+z]=Math.round(clamp(a[k+z]*(1-f)+p[z]*l*f,0,255))}
 x.putImageData(im,0,0);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.flipY=map.flipY;t.wrapS=map.wrapS;t.wrapT=map.wrapT;t.needsUpdate=true;return t
}
function dispose(root){root.traverse(o=>{if(o.isMesh){o.geometry.dispose();for(const m of [].concat(o.material))m.dispose()}})}
function pigmentSkin(g,d){
 const a=g.attributes.color,p=g.attributes.position;if(!a)return;
 const ref=new T.Color(0xeac8b7),tone=new T.Color(d.skin);
 for(let i=0;i<a.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),front=smooth(.028,.083,z),beard=(d.label==='ガラン'?1:0)*bell(y,-.017,.029)*smooth(.018,.048,Math.abs(x))*front;
  const c=new T.Color(a.getX(i),a.getY(i),a.getZ(i));c.r*=tone.r/ref.r;c.g*=tone.g/ref.g;c.b*=tone.b/ref.b;
  // Pigment weathering follows skin vertices rather than floating overlays.
  if(d.age>.4){const grain=.5+.5*Math.sin(x*1109+y*2039+z*1543);c.multiplyScalar(1-d.age*.045*grain);c.lerp(new T.Color(0x8b8177),beard*.20)}
  a.setXYZ(i,clamp(c.r),clamp(c.g),clamp(c.b))
 }a.needsUpdate=true;
}
export async function createPriorityHead(loader,id){
 const d=PRIORITY_SIX[id];if(!d)throw Error('not a priority-six identity');
 const donor=await base(loader);donor.updateMatrixWorld(true);const nodes=[];donor.traverse(o=>{if(o.isMesh&&o.geometry?.attributes.position)nodes.push(o)});const src=nodes.find(o=>o.geometry.attributes.position.count>=13455&&o.geometry.morphAttributes.position?.length>=11);
 if(!src)throw Error('v121 v28 high-density face not generated');
 src.geometry.computeBoundingBox();const top=src.geometry.boundingBox.max.y,scale=.216/(top-.143),inv=src.matrixWorld.clone().invert();
 const root=new T.Group();root.name=id+'_P1_V121_V28';const skinGroup=new T.Group();skinGroup.name='R8_SKIN';root.add(skinGroup);
 let skin=null,eyes=0,oral=0,lash=0,brows=0;let eyeTexture=null;
 for(const node of nodes){
  const name=node.name+' '+node.geometry.name+' '+[].concat(node.material).map(m=>m.name).join(' '),isSkin=node===src,isEye=/GLOBE|sclera/i.test(name),isOral=/ORAL/i.test(name),isBrow=/EYEBROW/i.test(name),isLash=/EYELASH/i.test(name);
  if(isEye)eyes++;if(isOral)oral++;if(isBrow)brows++;if(isLash)lash++;
  const g=baked(node,inv,d,top,scale);const mats=[].concat(node.material).map(m=>{const c=m.clone();if(isEye){eyeTexture??=eyeMap(m.map,d.iris);c.map=eyeTexture;c.color.setHex(0xffffff);c.metalness=0;c.roughness=.29;c.clearcoat=.22;c.envMapIntensity=.35}else if(isSkin){c.color.setScalar(.82);c.metalness=0;c.envMapIntensity=.50;c.roughness=1;c.normalScale?.set(.15,.15)}else if(isBrow){c.color.setHex(d.browColor);c.roughness=.85}else if(isLash){c.color.setHex(d.sex==='male'?0x514037:0x3d2c26);c.roughness=.73}return c});
  if(isSkin){pigmentSkin(g,d);trim(g)}
  const mesh=new T.Mesh(g,Array.isArray(node.material)?mats:mats[0]);mesh.name=isSkin?'R8_SKIN_v121_priority':node.name;mesh.frustumCulled=false;mesh.updateMorphTargets();if(isSkin){skin=mesh;skinGroup.add(mesh)}else root.add(mesh)
 }
 if(!skin||eyes!==2||oral<3||lash<2||brows<1)throw Error('v121 anatomy incomplete '+JSON.stringify({eyes,oral,lash,brows}));
 const h=INDEPENDENT_HAIR_CATALOG[d.sex][d.hairStyle-1],hairSource=await loader.loadAsync(h.path);
 const scalp=measureBaldHeadSurface(T,root),fitted=buildIndependentHairMesh(T,hairSource.scene,{headSize:{width:scalp.width,height:scalp.height,depth:scalp.depth},headScalp:{...scalp,frontZ:scalp.front},color:'#'+d.hair.toString(16).padStart(6,'0')});
 fitted.root.updateMatrixWorld(true);const hair=new T.Group();hair.name='CAST_HAIR_'+id;
 fitted.root.getObjectByName('intact-original-glb').traverse(o=>{if(!o.isMesh)return;const geo=o.geometry.clone();geo.applyMatrix4(o.matrixWorld);const ms=[].concat(o.material).map(m=>{const c=m.clone();c.color.setHex(d.hair);c.roughness=.74;c.metalness=0;c.envMapIntensity=.30;c.vertexColors=false;return c});const m=new T.Mesh(geo,Array.isArray(o.material)?ms:ms[0]);m.name='HAIR_'+o.name;hair.add(m)});
 if(!hair.children.length)throw Error('priority hair fitting empty');fitted.dispose();dispose(hairSource.scene);root.add(hair);
 root.userData={castId:id,source:STAGE1_SOURCE,version:STAGE1_VERSION,review:STAGE1_REFERENCE_RULE,anatomy:{sourceSkinVertices:src.geometry.attributes.position.count,retainedSkinVertices:skin.geometry.attributes.position.count,eyes,oral,lash,brows},hairSource:h.path,hairLicense:'Vincent Freelance CC BY 4.0'};return {root,skin,hair,dispose:()=>{dispose(root);eyeTexture?.dispose()}};
}
