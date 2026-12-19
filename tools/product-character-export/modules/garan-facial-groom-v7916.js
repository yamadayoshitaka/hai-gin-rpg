import * as T from 'three';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const clamp=T.MathUtils.clamp,lerp=T.MathUtils.lerp;
// Local front-surface triangle projection. Use the actual deformed skin and
// barycentric interpolation of its existing expression targets, never a floating beard shell.
export function addGaranFacialHair(root,skin,animations=[],landmarks=null){
 const g=skin.geometry,p=g.attributes.position,idx=g.index,morph=g.morphAttributes.position||[],relative=g.morphTargetsRelative,grid=new Map(),names=Object.entries(skin.morphTargetDictionary||{}).sort((a,b)=>a[1]-b[1]);
 // Derive beard anchors in the actual skin mesh coordinate system. Named lip
 // surfaces take precedence; the fixture/merged-skin fallback uses eye/skin geometry.
 root.updateMatrixWorld(true);
 const inverse=skin.matrixWorld.clone().invert();
 const boundsFor=(pattern,exclude)=>{const b=new T.Box3();root.traverse(o=>{if(!o.isMesh||o===skin)return;const label=[o.name,o.geometry?.name,...[].concat(o.material||[]).map(m=>m.name)].join(' ');if(!pattern.test(label)||exclude?.test(label))return;const a=o.geometry.attributes.position;if(!a)return;const m=inverse.clone().multiply(o.matrixWorld);for(let i=0;i<a.count;i++)b.expandByPoint(V().fromBufferAttribute(a,i).applyMatrix4(m))});return b};
 g.computeBoundingBox();const sb=g.boundingBox,sz=sb.getSize(V()),center=sb.getCenter(V());
 const lips=boundsFor(/(?:upper|lower)[_ -]?lip|(?:^|[_ -])lips?(?:$|[_ -])|mouth[_ -]?rim|唇/i,/lash|brow|teeth|tongue|gum|cavity/i);
 const eyes=boundsFor(/sclera|eyeball|eye[_ -]?(?:globe|white|ball|sphere)|iris|cornea/i,/lash|lid|brow/i);
 const e=landmarks?.eyes?.getCenter(V())??(eyes.isEmpty()?null:eyes.getCenter(V())),es=landmarks?.eyes?.getSize(V())??(eyes.isEmpty()?null:eyes.getSize(V()));
 const ls=lips.isEmpty()?null:lips.getSize(V()),lc=lips.isEmpty()?null:lips.getCenter(V());
 const h=landmarks&&e?sb.max.y-e.y:null,strict=Number.isFinite(h)&&h>.035&&h<.22;
 const validLip=strict&&lc&&e.y-lc.y>h*.28&&e.y-lc.y<h*.90&&Math.abs(lc.x-e.x)<h*.15&&ls.x<h*.9;
 const sx=strict?h/.113:es&&es.x>1e-6?es.x/.105:sz.x/.185;
 const sy=strict?h/.113:lc&&e&&e.y>lc.y?(e.y-lc.y)/.068:sx;
 const scale=Math.max(1e-6,sx),mouthX=landmarks?.faceAnchors?.mouth?.x??(strict?(validLip?lc.x:e.x):(lc?.x??e?.x??center.x)),mouthY=landmarks?.faceAnchors?.mouth?.y??(strict?(validLip?lc.y:e.y-h*.60):(lc?.y??(e?e.y-.068*sy:sb.min.y+sz.y*.34)));
 if(![mouthX,mouthY,sx,sy].every(Number.isFinite)||sx<=0||sy<=0)throw Error('ガラン顔ランドマーク採寸失敗');
 const mx=(!strict||validLip)&&ls&&ls.x>.015*scale?ls.x/.058:scale;
 const p18=!!landmarks?.p18;if(p18&&!strict)throw Error('P18 beard requires crown/eye landmarks');
 const lowerLimit=p18?(landmarks?.faceAnchors?.chin?landmarks.faceAnchors.chin.y-h*.035:mouthY-h*.36):-Infinity,upperLimit=p18?e.y+h*.10:Infinity;
 const mapRegion=(name,x,y)=>[mouthX+x*(name==='GARAN_MOUSTACHE'?mx:scale),mouthY+(y-.005)*sy];
 const cell=Math.max(1e-6,.004*scale); const key=(x,y)=>Math.floor(x/cell)+':'+Math.floor(y/cell);
 for(let i=0;i<(idx?.count||p.count);i+=3){const a=idx?idx.getX(i):i,b=idx?idx.getX(i+1):i+1,c=idx?idx.getX(i+2):i+2,xx=[p.getX(a),p.getX(b),p.getX(c)],yy=[p.getY(a),p.getY(b),p.getY(c)],zz=[p.getZ(a),p.getZ(b),p.getZ(c)];if(Math.max(...yy)<mouthY-.080*sy||Math.min(...yy)>mouthY+.130*sy||Math.min(...xx)>mouthX+.12*scale||Math.max(...xx)<mouthX-.12*scale)continue;const t={a,b,c,xx,yy,zz};for(let x=Math.floor(Math.min(...xx)/cell);x<=Math.floor(Math.max(...xx)/cell);x++)for(let y=Math.floor(Math.min(...yy)/cell);y<=Math.floor(Math.max(...yy)/cell);y++){const k=x+':'+y;if(!grid.has(k))grid.set(k,[]);grid.get(k).push(t)}}
 function sample(x,y){let best=null;for(const t of grid.get(key(x,y))||[]){const [x0,x1,x2]=t.xx,[y0,y1,y2]=t.yy,den=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2);if(Math.abs(den)<1e-12)continue;const u=((y1-y2)*(x-x2)+(x2-x1)*(y-y2))/den,v=((y2-y0)*(x-x2)+(x0-x2)*(y-y2))/den,w=1-u-v;if(Math.min(u,v,w)<-1e-5)continue;const z=t.zz[0]*u+t.zz[1]*v+t.zz[2]*w;if(best&&best.z>=z)continue;best={z,ids:[t.a,t.b,t.c],weights:[u,v,w]}}return best}
 // Follow the actual lateral cheek contour at each height rather than a
 // fixed X range. If the requested point is outside the skin, project inward
 // along the same row; never create a free-floating root or discard the beard.
 const lateral=new Map();
 function sideAnchor(side,y,u){
  const row=Math.round((y-mouthY)/cell),k=side+':'+row;
  let extent=lateral.get(k);
  if(extent===undefined){
   extent=0;
   const yy=mouthY+row*cell;
   for(let i=0;i<p.count;i++){const dx=side*(p.getX(i)-mouthX);
    if(dx>extent&&Math.abs(p.getY(i)-yy)<cell*1.5&&p.getZ(i)>center.z+.004*scale)extent=dx;
   }
   lateral.set(k,extent);
  }
  return mouthX+side*(extent>cell*3?extent*(.73+.22*u):(.039+.017*u)*scale);
 }
 function anchored(name,nx,ny){
  let [x,y]=mapRegion(name,nx,ny),side=Math.sign(nx)||1;
  if(strict&&(y<(landmarks?.faceAnchors?.chin?lowerLimit:mouthY-h*.40)||y>e.y+h*.28||Math.abs(x-mouthX)>h*.75))return null;
  const sideburn=name.startsWith('GARAN_SIDEBURN');
  if(sideburn)x=sideAnchor(side,y,clamp((Math.abs(nx)-.042)/.038,0,1));
  let s=sample(x,y);if(s)return {x,y,s,adjusted:sideburn};
  // Bounded local search in the intended anatomical region, with a stronger
  // inward allowance for lateral sideburns. Keep true triangle attachment.
  const max=sideburn?12:4;
  for(let k=1;k<=max;k++){
   const xx=x+(mouthX-x)*Math.min(.45,k*.035);
   for(const dy of [0,cell*.45,-cell*.45,cell*.9,-cell*.9]){
    if(sideburn&&Math.abs(xx-mouthX)<.025*scale)continue;
    const yy=y+dy;s=sample(xx,yy);if(s)return {x:xx,y:yy,s,adjusted:true};
   }
  }return null;
 }
 let seed=17821;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 const group=new T.Group();group.name=landmarks?.p18?'GARAN_FACIAL_GROOM_P18':'GARAN_FACIAL_GROOM_P12';root.updateMatrixWorld(true);const transform=root.matrixWorld.clone().invert().multiply(skin.matrixWorld),linear=new T.Matrix3().setFromMatrix4(transform);
 const material=new T.MeshStandardMaterial({vertexColors:true,roughness:.79,metalness:0,side:T.DoubleSide});
 const parts=[];
 // Individual curved fibres grow from surface points. The root and all fibre
 // vertices get the skin triangle's interpolated displacement per morph.
 function make(name,count,region){
  const pos=[],colors=[],indices=[],deltas=morph.map(()=>[]);let accepted=0,adjusted=0;
  for(let i=0;i<count*12&&accepted<count;i++){const r=region(rnd(),rnd());if(!r)continue;const [nx,ny,dx0,dy0,len0]=r,anchor=anchored(name,nx,ny);if(!anchor)continue;const {x,y,s}=anchor,dx=dx0*scale,dy=dy0*sy,len=len0*scale;if(anchor.adjusted)adjusted++;
   const origin=V(x,y,s.z+.00065*scale),tip=origin.clone().add(V(dx,dy,len*.38)),mid=origin.clone().add(V(dx*.3,dy*.35,len*.67));if(p18){const floor=lowerLimit+.002*scale;if(origin.y<floor||origin.y>upperLimit||s.z<e.z-h*.63)continue;tip.y=Math.max(tip.y,floor);mid.y=Math.max(mid.y,floor)}const curve=new T.QuadraticBezierCurve3(origin,mid,tip),start=pos.length/3,steps=6,sides=4,width=scale*(.00035+rnd()*.00036),c=new T.Color().setRGB(.22+rnd()*.30,.21+rnd()*.29,.19+rnd()*.27);
   // Shared grey/white melanin variation, not flat pure white.
   const tone=.70+rnd()*.65;c.setRGB(.39*tone,.37*tone,.34*tone);
   const ds=morph.map(a=>{const v=V();for(let j=0;j<3;j++){const k=s.ids[j],w=s.weights[j];v.x+=(a.getX(k)-(relative?0:p.getX(k)))*w;v.y+=(a.getY(k)-(relative?0:p.getY(k)))*w;v.z+=(a.getZ(k)-(relative?0:p.getZ(k)))*w}return v.applyMatrix3(linear)});
   for(let k=0;k<=steps;k++){const t=k/steps,pt=curve.getPoint(t),tangent=curve.getTangent(t).normalize(),side=V().crossVectors(tangent,V(0,0,1)).normalize();if(side.lengthSq()<.2)side.set(1,0,0);const n=V().crossVectors(side,tangent).normalize(),radius=width*(.50+.50*Math.sin(Math.PI*t))*(1-.92*Math.pow(t,3));
    for(let j=0;j<sides;j++){const a=2*Math.PI*j/sides,point=pt.clone().addScaledVector(side,Math.cos(a)*radius).addScaledVector(n,Math.sin(a)*radius*.64).applyMatrix4(transform);pos.push(...point.toArray());colors.push(...c.toArray());for(let l=0;l<ds.length;l++)deltas[l].push(...ds[l].toArray())}
   }for(let k=0;k<steps;k++)for(let j=0;j<sides;j++){const a=start+k*sides+j,b=start+k*sides+(j+1)%sides,c=a+sides,d=b+sides;indices.push(a,b,c,b,d,c)}for(let j=1;j<sides-1;j++){indices.push(start,start+j+1,start+j);const tipStart=start+steps*sides;indices.push(tipStart,tipStart+j,tipStart+j+1)}accepted++;
  }
  if(accepted<Math.ceil(count*.8))throw Error('ガラン髭の皮膚採寸不足 '+name+' '+accepted);
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));geo.setIndex(indices);geo.computeVertexNormals();geo.morphTargetsRelative=true;geo.morphAttributes.position=deltas.map((a,i)=>{const v=new T.Float32BufferAttribute(a,3);v.name=names.find(n=>n[1]===i)?.[0]||morph[i].name||String(i);return v});geo.computeBoundingBox();geo.computeBoundingSphere();
  const mesh=new T.Mesh(geo,material);mesh.name=name;mesh.updateMorphTargets();mesh.userData={fibres:accepted,requested:count,adjusted,attachment:'barycentric-skin-morph',sourceSkin:skin.name};group.add(mesh);parts.push(mesh);
 }
 // A short, dense moustache above the lip, a contiguous chin beard, and side
 // strips running up to the temples. The neutral mouth opening is left clear.
 make('GARAN_MOUSTACHE',380,(u,v)=>{const x=(u*2-1)*.033,y=.014+v*.012-.004*Math.abs(x)/.033;if(Math.abs(x)<.003&&v>.65)return null;return [x,y,Math.sign(x)*(.003+.004*v),-.003-v*.003,.004+v*.004]});
 make('GARAN_CHIN_BEARD',landmarks?.p18?1150:760,(u,v)=>{const x=(u*2-1)*.057,y=landmarks?.faceAnchors?.chin?lerp((lowerLimit-mouthY)/sy+.009,-.008,v):-.039+v*.032;if(y>-.015&&Math.abs(x)<.024)return null;return [x,y,Math.sign(x)*.002*(1-v),-.008-v*.004,.005+v*.004]});
 for(const side of [-1,1])make('GARAN_SIDEBURN_'+(side<0?'L':'R'),260,(u,v)=>{const y=-.027+v*.088,x=side*(.042+u*.030+.008*v);return [x,y,side*.0015,-.007-.005*v,.004+v*.003]});
 // Keep original eyebrows (including morphs); overlay coarse grey brows.
 if(!p18)for(const side of [-1,1])make('GARAN_EYEBROW_'+(side<0?'L':'R'),100,(u,v)=>{const x=side*(.018+.038*u),y=.095+.005*Math.sin(Math.PI*u)+(v-.5)*.005;return [x,y,side*.005,.001*(v-.5),.0015]});
 root.add(group);
 let boundsCheck=null;
 if(p18){
  const undo=transform.clone().invert();let minY=Infinity,maxY=-Infinity,count=0,violations=0;
  for(const mesh of parts){const a=mesh.geometry.attributes.position;for(let i=0;i<a.count;i++){const q=V().fromBufferAttribute(a,i).applyMatrix4(undo);minY=Math.min(minY,q.y);maxY=Math.max(maxY,q.y);count++;if(q.y<lowerLimit-1e-5||q.y>upperLimit+.002*scale)violations++}}
  boundsCheck={vertices:count,violations,minY,maxY,lowerLimit,upperLimit};
  if(violations||count<1000)throw Error('P18 beard outside face '+violations+'/'+count);
 }
 // Forward source skin animation weights to beard meshes in the face GLB.
 // Studio runtime also addresses matching named morphs and bakes them as GLB tracks.
 for(const clip of animations){const source=clip.tracks.filter(t=>t.name.includes('morphTargetInfluences')&&(t.name.startsWith(skin.name+'.')||t.name.startsWith(skin.uuid+'.')));for(const mesh of parts)for(const t of source){const copy=t.clone();copy.name=mesh.uuid+t.name.slice(t.name.indexOf('.morphTargetInfluences'));clip.tracks.push(copy)}}
 group.userData={boundsCheck,source:'assets/story-cinema/cast/garan.webp',method:'p12-lateral-contour-and-barycentric-morph-attachment',landmarks:{mouthX,mouthY,scale,verticalScale:sy,mouthScale:mx,source:strict?(validLip?'P17 validated lip and crown-eye scale':'P17 crown-eye bounded estimate'):lc?'named-lip-surfaces':e?'eye-relative-estimate':'skin-bounds-estimate'},parts:parts.map(o=>({name:o.name,fibres:o.userData.fibres,requested:o.userData.requested,adjusted:o.userData.adjusted}))};
 return group;
}
