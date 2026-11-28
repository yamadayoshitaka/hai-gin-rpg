import * as T from 'three';
import {assetUrl,normalize,OUTFITS} from './equipment-studio-catalog.mjs?v=3.0';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
export function makeEquipmentRig(loader){let ticket=0,mounts=[],detailMounts=[],coverage=[],current={weapon:'none',outfit:'none'},sword=null,cache=new Map();
function clear(){for(const d of detailMounts){d.removeFromParent();d.geometry.dispose();d.material.dispose()}detailMounts=[];coverage=[];for(const g of mounts){g.removeFromParent();g.traverse(o=>{if(o.isMesh){if(o.userData.fittedGeometry)o.geometry.dispose();for(const m of [].concat(o.material))m.dispose()}})}mounts=[];sword=null}
async function template(id){if(!cache.has(id))cache.set(id,loader.loadAsync(assetUrl(id)).then(g=>g.scene).catch(e=>{cache.delete(id);throw e}));return cache.get(id)}
function duplicate(src,leather=false){const g=src.clone(true);g.traverse(o=>{if(o.isMesh){o.material=o.material.clone();if(leather){if(!/cloth|tabard|crest|belt|leather/i.test(o.name)){o.material.color.set(/bevel|gold|rivet/.test(o.name)?0x594331:0x68432c);o.material.metalness=.04;o.material.roughness=.83}}}});return g}
function place(g,bone,position,rotation,scale,worldScale){bone.updateWorldMatrix(true,false);g.position.copy(bone.worldToLocal(position.clone()));g.quaternion.copy(bone.getWorldQuaternion(new T.Quaternion()).invert().multiply(rotation));g.scale.copy(scale).divideScalar(worldScale);bone.add(g);mounts.push(g);g.updateMatrixWorld(true)}
function segment(id,g,bones,a,b,body,scale,leather,opts={}){const A=bones.get(a),B=bones.get(b);if(!A||!B)return;const start=A.getWorldPosition(V()),end=B.getWorldPosition(V()),axis=end.clone().sub(start),length=axis.length();if(length<1e-6)return;const dir=axis.normalize(),rot=new T.Quaternion().setFromUnitVectors(V(0,-1,0),dir),inv=rot.clone().invert();let rx=0,rz=0;const pos=body.geometry.attributes.position,tmp=V(),skin=body.geometry.attributes.skinIndex,weights=body.geometry.attributes.skinWeight;const ids=new Set([body.skeleton.bones.indexOf(A),body.skeleton.bones.indexOf(B)]);for(let i=0;i<pos.count;i++){if(skin&&weights){let wt=0;for(let k=0;k<4;k++)if(ids.has(skin.array[i*4+k]))wt+=weights.array[i*4+k];if(wt<.38)continue}body.getVertexPosition(i,tmp);body.localToWorld(tmp);tmp.sub(start).applyQuaternion(inv);if(tmp.y>length*.10||tmp.y<-length*1.05)continue;rx=Math.max(rx,Math.abs(tmp.x));rz=Math.max(rz,Math.abs(tmp.z))}const r=opts.radius||length*.20;rx=T.MathUtils.clamp(rx,r*.70,r*1.8);rz=T.MathUtils.clamp(rz,r*.70,r*1.8);const obj=duplicate(g,leather);place(obj,A,start.clone().addScaledVector(dir,length*(opts.start??.025)),rot,V(rx*1.065+.003,length*(opts.length??.82),rz*1.08+.003),scale);obj.userData.part=id}
const originalColors=new WeakMap();
function dressUnderlayer(body,bones,state){const g=body.geometry,c=g.attributes.color,si=g.attributes.skinIndex,sw=g.attributes.skinWeight;if(!c||!si||!sw)return;if(!originalColors.has(g))originalColors.set(g,c.array.slice());c.array.set(originalColors.get(g));if(state.outfit==='none'){c.needsUpdate=true;return}
const visible=OUTFITS[state.outfit].parts.filter(x=>!state.hidden.includes(x));const coverHands=visible.includes('gauntlet'),coverFeet=visible.includes('boot'),navy=new T.Color(0x18222e),leather=new T.Color(0x27211c),steel=new T.Color(0x323a43);
for(let i=0;i<c.count;i++){let hand=0,foot=0,trunk=0;for(let k=0;k<4;k++){const name=body.skeleton.bones[si.array[i*4+k]]?.name||'',w=sw.array[i*4+k];if(/wrist|finger/i.test(name))hand+=w;else if(/foot|toe/i.test(name))foot+=w;else if(!/head|neck|jaw|eye/i.test(name))trunk+=w}
const t=coverHands&&hand>.38?leather:coverFeet&&foot>.38?steel:trunk>.58&&hand<.35&&foot<.35?navy:null;if(t)c.setXYZ(i,t.r,t.g,t.b)}c.needsUpdate=true}
function bodyPoints(body,accept){const out=[],g=body.geometry,p=g.attributes.position,si=g.attributes.skinIndex,sw=g.attributes.skinWeight,tmp=V();for(let i=0;i<p.count;i++){let wt=0;for(let k=0;k<4;k++)if(accept(body.skeleton.bones[si.array[i*4+k]]?.name||''))wt+=sw.array[4*i+k];if(wt<.58)continue;body.getVertexPosition(i,tmp);body.localToWorld(tmp);out.push(tmp.clone())}return out}
function section(points,y,span){let ps=points.filter(p=>Math.abs(p.y-y)<span*.065);if(ps.length<8)ps=points.filter(p=>Math.abs(p.y-y)<span*.14);if(!ps.length)return null;let x=0,z0=Infinity,z1=-Infinity;for(const p of ps){x=Math.max(x,Math.abs(p.x));z0=Math.min(z0,p.z);z1=Math.max(z1,p.z)}const cz=(z0+z1)/2,rz=Math.max(.012,(z1-z0)/2),rx=Math.max(.012,x);let envelope=1;for(const p of ps)envelope=Math.max(envelope,Math.hypot(p.x/rx,(p.z-cz)/rz));return {rx:rx*envelope+.006,rz:rz*envelope+.007,cz}}
const chestProfile=[[0,.42,.64],[.08,.65,.78],[.19,.87,.94],[.32,.98,1.02],[.46,.96,1.06],[.60,.85,.97],[.78,.72,.81],[.91,.73,.79],[1,.80,.83]],waistProfile=[[0,.78,.78],[.18,.86,.85],[.35,.93,.94],[.54,1,1],[.73,.99,.98],[1,.94,.96]];
function profileAt(rows,u){let i=1;while(i<rows.length-1&&u>rows[i][0])i++;const a=rows[i-1],b=rows[i],f=T.MathUtils.clamp((u-a[0])/(b[0]-a[0]),0,1);return [T.MathUtils.lerp(a[1],b[1],f),T.MathUtils.lerp(a[2],b[2],f)]}
function torso(id,g,bones,body,scale,leather,upper){const anchor=bones.get(upper?'spine_01':'spine_03')||bones.get('spine_02'),neck=bones.get('neck_01'),left=bones.get('thigh_l'),right=bones.get('thigh_r');if(!anchor||!neck||!left||!right)return;const n=neck.getWorldPosition(V()),h=left.getWorldPosition(V()).lerp(right.getWorldPosition(V()),.5),span=n.y-h.y;if(span<.05)return;const top=upper?n.y+span*.035:n.y-span*.60,bottom=upper?n.y-span*.73:h.y-span*.10,len=top-bottom,points=bodyPoints(body,name=>/spine|pelvis|root|neck|upperleg01/i.test(name));const rows=upper?chestProfile:waistProfile,sections=Array.from({length:25},(_,i)=>section(points,top-i*len/24,span));for(let i=0;i<sections.length;i++)if(!sections[i])sections[i]=sections.find(x=>x)||{rx:span*.24,rz:span*.20,cz:0};
const obj=duplicate(g,leather);obj.traverse(o=>{if(!o.isMesh)return;o.geometry=o.geometry.clone();o.userData.fittedGeometry=true;const p=o.geometry.attributes.position;for(let i=0;i<p.count;i++){let x=p.getX(i),y=p.getY(i),z=p.getZ(i),u=T.MathUtils.clamp(-y,0,1),f=u*24,k=Math.min(23,Math.floor(f)),a=sections[k],b=sections[k+1],j=f-k,rx=T.MathUtils.lerp(a.rx,b.rx,j),rz=T.MathUtils.lerp(a.rz,b.rz,j),cz=T.MathUtils.lerp(a.cz,b.cz,j),[px,pz]=profileAt(rows,u);p.setXYZ(i,x/px*rx,y*len,z/pz*rz+cz)}p.needsUpdate=true;o.geometry.computeVertexNormals();o.geometry.computeBoundingSphere()});place(obj,anchor,V(0,top,0),new T.Quaternion(),V(1,1,1),scale);obj.userData.part=id;coverage.push({part:id,sections:sections.length})}
function fingerArmor(bones,side,scale,leather){for(const finger of ['thumb','index','middle','ring','pinky'])for(let j=1;j<=3;j++){const bone=bones.get(finger+'_0'+j+'_'+side);if(!bone)continue;const child=bone.children.find(x=>x.isBone),a=bone.getWorldPosition(V()),parent=bone.parent.getWorldPosition(V()),b=child?child.getWorldPosition(V()):a.clone().add(a.clone().sub(parent).multiplyScalar(.74)),d=b.clone().sub(a),l=d.length();if(l<.003)continue;const r=Math.min(.011,Math.max(.005,l*.28)),geo=new T.CapsuleGeometry(r,Math.max(.001,l*.68-r*2),2,8),mat=new T.MeshStandardMaterial({color:leather?0x654331:0x737d87,metalness:leather?.04:.68,roughness:leather?.8:.43});const part=new T.Mesh(geo,mat),worldQ=new T.Quaternion().setFromUnitVectors(V(0,1,0),d.normalize());bone.add(part);part.position.copy(bone.worldToLocal(a.lerp(b,.46)));part.quaternion.copy(bone.getWorldQuaternion(new T.Quaternion()).invert().multiply(worldQ));part.scale.setScalar(1/scale);detailMounts.push(part)}}

function armorMesh(name,bone,geo,scale,kind='steel'){
 const colors={steel:0x768493,edge:0xa5afba,leather:0x493023,cloth:0x273848,brass:0x9b8155};
 const obj=new T.Mesh(geo,new T.MeshStandardMaterial({color:colors[kind],metalness:['steel','edge','brass'].includes(kind)?.77:.03,roughness:kind==='cloth'?.92:kind==='leather'?.81:.43,side:T.DoubleSide}));
 obj.name=name;obj.userData.fittedGeometry=true;
 const g=new T.Group();g.add(obj);g.userData.part=name;place(g,bone,V(),new T.Quaternion(),V(1,1,1),scale);return obj;
}
function gridMesh(rows,n,point){
 const p=[],idx=[];for(let i=0;i<rows;i++)for(let j=0;j<=n;j++)p.push(...point(i,j/n));
 for(let i=0;i<rows-1;i++)for(let j=0;j<n;j++){const a=i*(n+1)+j,b=a+n+1;idx.push(a,b,a+1,b,b+1,a+1)}
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(p,3));geo.setIndex(idx);geo.computeVertexNormals();return geo;
}
function shellY(name,bone,rows,start,end,scale,kind='steel'){
 return armorMesh(name,bone,gridMesh(rows.length,28,(i,t)=>{const [y,rx,rz,cz]=rows[i],a=start+(end-start)*t;return [rx*Math.sin(a),y,cz+rz*Math.cos(a)]}),scale,kind);
}
function plateTorso(k,bones,body,scale){
 const neck=bones.get('neck_01'),chest=bones.get('spine_01'),hip=bones.get('spine_03'),l=bones.get('thigh_l'),r=bones.get('thigh_r');if(!neck||!chest||!hip||!l||!r)return;
 const top=neck.getWorldPosition(V()).y,low=l.getWorldPosition(V()).lerp(r.getWorldPosition(V()),.5).y,span=top-low;
 if(span<.05)return;
 const pts=bodyPoints(body,n=>/spine|pelvis|root|neck|upperleg01/i.test(n));
 const row=(u,extra=0)=>{const y=top-span*u,s=section(pts,y,span)||{rx:span*.25,rz:span*.20,cz:0};return [y,s.rx+extra,s.rz+extra,s.cz]};
 const ring=(a,b,extra=0)=>Array.from({length:9},(_,i)=>row(a+(b-a)*i/8,extra));
 if(k==='chest'){
  const chestRows=ring(.14,.68,.009);
  shellY('chest',chest,chestRows,-1.65,1.65,scale);
  shellY('backplate',chest,chestRows,1.57,4.72,scale);
  shellY('plackart',chest,ring(.47,.73,.016),-1.43,1.43,scale);
  shellY('gorget',neck,ring(-.065,.18,.009),-Math.PI,Math.PI,scale);
  shellY('gorget_edge',neck,ring(.10,.13,.012),-Math.PI,Math.PI,scale,'edge');
  coverage.push({part:k,sections:chestRows.length});
 }else{
  for(let i=0;i<4;i++)shellY(i?'fauld_'+i:'waist',hip,ring(.67+i*.075,.80+i*.075,.009+i*.002),-Math.PI,Math.PI,scale);
  shellY('belt_upper',hip,ring(.72,.79,.019),-Math.PI,Math.PI,scale,'leather');
  shellY('belt_lower',hip,ring(.82,.88,.021),-Math.PI,Math.PI,scale,'leather');
  const base=row(.92,.018);
  for(const [name,a,b,len] of [['front_cloth',-.38,.38,.78],['back_cloth',2.68,3.60,.80],['side_cloth_l',.92,1.82,.57],['side_cloth_r',-1.82,-.92,.57]]){
   const geo=gridMesh(10,12,(i,t)=>{const u=i/9,ang=a+(b-a)*t,flare=1+.15*u;return [base[1]*Math.sin(ang)*flare,base[0]-span*len*u+span*.045*u*Math.cos(t*Math.PI*2),base[3]+base[2]*Math.cos(ang)*flare+span*.012*Math.sin(t*4*Math.PI)*u]});
   armorMesh(name,hip,geo,scale,'cloth');
  }
  for(const side of ['l','r']){const bone=bones.get('thigh_'+side),sign=side==='l'?1:-1;for(let i=0;i<3;i++){const a=sign*.63-.39,b=sign*.63+.39;const rows=ring(.94+i*.095,1.08+i*.095,.021+i*.003);shellY('tasset_'+side+'_'+i,bone,rows,a,b,scale);}}
  coverage.push({part:k,sections:9});
 }
}
function plateBoot(bones,body,side,scale){
 const foot=bones.get('foot_'+side),ball=bones.get('ball_'+side),tip=bones.get('ball_leaf_'+side);if(!foot||!ball||!tip)return;
 const a=foot.getWorldPosition(V()),c=tip.getWorldPosition(V()),pts=bodyPoints(body,n=>/foot|toe/i.test(n)&&n.toUpperCase().endsWith(side.toUpperCase()));
 const box=new T.Box3().setFromPoints(pts.length?pts:[a.clone().add(V(-.035,-.07,-.04)),c.clone().add(V(.035,0,.018))]);
 const min=box.min,max=box.max,center=(min.x+max.x)/2,w=Math.max(.023,(max.x-min.x)*.5+.005),floor=min.y-.001,z0=min.z-.006,z1=max.z+.009,len=z1-z0,instep=Math.max(.045,a.y-floor);
 const shape=(name,bone,from,to,kind)=>{const geo=gridMesh(7,22,(i,t)=>{const u=from+(to-from)*i/6,ang=Math.PI*t,wide=w*(.80+.20*Math.sin(Math.PI*u))*(1-.32*Math.max(0,(u-.78)/.22)),height=instep*(.34+.66*Math.exp(-Math.pow((u-.25)/.34,2)));return [center+wide*Math.cos(ang),floor+.005+height*Math.sin(ang),z0+len*u]});armorMesh(name,bone,geo,scale,kind)};
 shape('boot',foot,0,.72,'leather');shape('boot_toe_liner',ball,.66,1,'leather');
 for(let i=0;i<5;i++){const u=.12+i*.15;shape('sabaton_'+side+'_'+i,i<3?foot:ball,u,Math.min(1,u+.21),'steel')}
 const toe=gridMesh(7,22,(i,t)=>{const u=i/6,ang=Math.PI*t,rr=w*.69*(1-.94*u);return [center+rr*Math.cos(ang),floor+.005+instep*.39*(1-.85*u)*Math.sin(ang),z1-.09*len*(1-u)]});armorMesh('sabaton_toe_'+side,ball,toe,scale);
 const ankle=gridMesh(5,24,(i,t)=>{const ang=2*Math.PI*t;return [a.x+w*.83*Math.cos(ang),a.y+instep*(.02+i*.07),a.z+w*.87*Math.sin(ang)]});armorMesh('sabaton_ankle_'+side,foot,ankle,scale,'edge');
 const soleGeo=gridMesh(2,28,(i,t)=>{const ang=2*Math.PI*t;return [center+w*Math.cos(ang)*(.9+.08*Math.sin(ang)),floor+i*.006,(z0+z1)/2+len*.5*Math.sin(ang)]});
 armorMesh('boot_sole_'+side,foot,soleGeo,scale,'leather');
 const cap=gridMesh(5,24,(i,t)=>{const u=i/4,ang=Math.PI*t;return [center+w*.80*(1-.95*u)*Math.cos(ang),floor+.004+instep*.58*(1-.85*u)*Math.sin(ang),z0+len*.035*(1-u)]});armorMesh('boot_heel_'+side,foot,cap,scale,'leather');
 for(const [name,bone,from,to] of [['heel',foot,0,.72],['toe',ball,.66,1]]){
  const geo=gridMesh(8,2,(i,t)=>{const u=from+(to-from)*i/7,wide=w*(.80+.20*Math.sin(Math.PI*u))*(1-.32*Math.max(0,(u-.78)/.22));return [center+wide*(2*t-1),floor,z0+len*u]});
  armorMesh('sole_contact_'+side+'_'+name,bone,geo,scale,'leather');
 }

}
function jointPlate(name,bone,center,width,height,depth,scale){
 const geo=new T.SphereGeometry(1,20,12,0,Math.PI*2,0,Math.PI*.5);geo.scale(width,height,depth);geo.rotateX(Math.PI*.5);geo.translate(center.x,center.y,center.z);armorMesh(name,bone,geo,scale);
}

async function equip(state,bones,body,actor,prepare){const id=++ticket;clear();current=normalize(state);if(!body||!bones.size)return;const keys=[...(current.weapon==='none'?[]:[current.weapon]),...OUTFITS[current.outfit].parts.filter(k=>!current.hidden.includes(k))];const entries=await Promise.all(keys.map(async k=>[k,await template(k)]));if(id!==ticket)return;prepare?.();actor.updateMatrixWorld(true);dressUnderlayer(body,bones,current);const scale=actor.getWorldScale(V()).y,leather=current.outfit==='leather';for(const [k,g] of entries){if(k===current.weapon){const hand=bones.get('hand_'+current.hand),middle=bones.get('middle_01_'+current.hand),index=bones.get('index_01_'+current.hand),pinky=bones.get('pinky_01_'+current.hand);if(!hand||!middle||!index||!pinky)continue;const h=hand.getWorldPosition(V()),m=middle.getWorldPosition(V()),i=index.getWorldPosition(V()),p=pinky.getWorldPosition(V()),across=i.clone().sub(p).normalize(),along=m.clone().sub(h),normal=along.clone().normalize().cross(across).normalize().multiplyScalar(current.hand==='l'?1:-1);const grip=h.clone().lerp(m,.68).addScaledVector(normal,Math.min(.018,along.length()*.24));const rot=new T.Quaternion().setFromUnitVectors(V(0,1,0),across);sword=duplicate(g);place(sword,hand,grip,rot,V(1,1,1).multiplyScalar(T.MathUtils.clamp(along.length()/.075,.55,1.12)),scale);sword.userData.part='weapon';continue}
if(k==='scabbard'){const hip=bones.get('spine_03'),leg=bones.get('thigh_'+(current.hand==='r'?'l':'r'));if(hip&&leg){const sign=current.hand==='r'?1:-1,at=leg.getWorldPosition(V()).add(V(sign*.055,.055,-.035)),obj=duplicate(g);const rot=new T.Quaternion().setFromEuler(new T.Euler(.36,0,sign*.24));place(obj,hip,at,rot,V(.84,.84,.84),scale);obj.userData.part=k}continue}if(k==='chest'||k==='waist'){if(leather)torso(k,g,bones,body,scale,leather,k==='chest');else plateTorso(k,bones,body,scale);continue}for(const side of ['l','r']){if(k==='boot'&&!leather){plateBoot(bones,body,side,scale);continue}if(k==='gauntlet'){segment(k,g,bones,'hand_'+side,'middle_01_'+side,body,scale,leather,{length:1.02,radius:.036,start:-.04});fingerArmor(bones,side,scale,leather);continue}if(!leather&&k==='shoulder'){segment('upperarm_'+side,g,bones,'upperarm_'+side,'lowerarm_'+side,body,scale,leather,{length:.72,radius:.035,start:.25})}if(!leather&&k==='greave'){const knee=bones.get('calf_'+side),thigh=bones.get('thigh_'+side);if(knee&&thigh){const at=knee.getWorldPosition(V()),len=at.distanceTo(thigh.getWorldPosition(V()));jointPlate('poleyn_'+side,knee,at.clone().add(V(0,0,len*.09)),len*.15,len*.17,len*.10,scale)}}const spec={shoulder:['upperarm','lowerarm',.50,.25],bracer:['lowerarm','hand',.89,.18],thigh:['thigh','calf',.89,.23],greave:['calf','foot',.90,.19],boot:['foot','ball_leaf',1.02,.36]}[k];if(!spec)continue;const A=bones.get(spec[0]+'_'+side),B=bones.get(spec[1]+'_'+side);if(!A||!B)continue;segment(k,g,bones,spec[0]+'_'+side,spec[1]+'_'+side,body,scale,leather,{length:spec[2],radius:A.getWorldPosition(V()).distanceTo(B.getWorldPosition(V()))*spec[3]})}}
}
function soleHeight(side){let floor=Infinity;const p=V();for(const g of mounts){if(!g.userData.part?.startsWith('sole_contact_'+side+'_'))continue;g.updateWorldMatrix(true,true);g.traverse(o=>{if(!o.isMesh)return;const a=o.geometry.attributes.position;for(let i=0;i<a.count;i++){p.fromBufferAttribute(a,i).applyMatrix4(o.matrixWorld);floor=Math.min(floor,p.y)}})}return Number.isFinite(floor)?floor:null}
return {equip,soleHeight,orientBlade(direction){if(!sword?.parent||direction.lengthSq()<.001)return;const hand=sword.parent;hand.updateWorldMatrix(true,true);const from=V(0,1,0).applyQuaternion(sword.getWorldQuaternion(new T.Quaternion())).normalize(),to=direction.normalize(),delta=new T.Quaternion().setFromUnitVectors(from,to),angle=2*Math.acos(T.MathUtils.clamp(delta.w,-1,1));if(angle>1.50)delta.slerpQuaternions(new T.Quaternion(),delta,1.50/angle);const parent=hand.parent.getWorldQuaternion(new T.Quaternion());hand.quaternion.premultiply(parent.clone().invert().multiply(delta).multiply(parent));hand.updateMatrixWorld(true)},clear(){ticket++;clear()},audit:()=>({weapon:current.weapon,outfit:current.outfit,hand:current.hand,parts:mounts.map(g=>g.userData.part),fittedSections:coverage.slice(),fingerPlates:detailMounts.length,weaponAttached:!!sword?.parent,weaponParent:sword?.parent?.name||'',weaponPosition:sword?.getWorldPosition(V()).toArray()||null}),weaponHand:()=>sword?current.hand:null};
}
