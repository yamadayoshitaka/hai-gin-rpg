import * as T from 'three';
import {MALE_GROOM_PROFILES} from './male-groom-profiles-v7914.mjs?v=7919';
const TAU=Math.PI*2,clamp=T.MathUtils.clamp,lerp=T.MathUtils.lerp;
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const smooth=x=>{x=clamp(x,0,1);return x*x*(3-2*x)};
export function makeMaleScalpHair(skin,root,scalp,{style='commander-male',color=0x29262a}={}){
 root.updateMatrixWorld(true);
 const cx=scalp.centerX,cy=scalp.centerY,cz=scalp.centerZ,rx=scalp.width/2,ry=scalp.top-cy,rz=scalp.depth/2,origin=V(cx,cy,cz);
 if(![rx,ry,rz].every(x=>Number.isFinite(x)&&x>.025))throw Error('P11 scalp measurement invalid');
 const old=style==='garan',ninja=style==='shion',profile=MALE_GROOM_PROFILES[style]||MALE_GROOM_PROFILES['commander-male'];
 const inv=root.matrixWorld.clone().invert(),p=skin.geometry.attributes.position,v=V(),N=144,M=72,grid=new Float32Array(N*(M+1));
 // Sample actual cranial envelope, exclude neck, ears and nose; smooth the
 // measured envelope across adjacent angular cells rather than stacking locks.
 for(let i=0;i<p.count;i++){
  v.fromBufferAttribute(p,i).applyMatrix4(skin.matrixWorld);
  const x=(v.x-cx)/rx,y=(v.y-cy)/ry,z=(v.z-cz)/rz,r=Math.hypot(x,y,z);
  if(r<.1||r>2.4||v.y<cy-.055)continue;
  const a=(Math.atan2(x,z)+TAU)%TAU,t=Math.acos(clamp(y/r,-1,1));
  if(Math.cos(a)>.55&&v.y<cy+.015)continue;
  const j=Math.round(a/TAU*N)%N,k=Math.round(t/Math.PI*M);
  grid[k*N+j]=Math.max(grid[k*N+j],r);
 }
 let env=new Float32Array(grid.length);
 for(let k=0;k<=M;k++)for(let j=0;j<N;j++){
  let hi=.90;for(let di=-3;di<=3;di++)for(let dk=-3;dk<=3;dk++){
   const y=k+dk;if(y<0||y>M)continue;
   hi=Math.max(hi,grid[y*N+(j+di+N)%N]);
  }env[k*N+j]=hi;
 }
 for(let pass=0;pass<3;pass++){
  const next=new Float32Array(env.length);
  for(let k=0;k<=M;k++)for(let j=0;j<N;j++){
   let sum=0,n=0;for(let di=-2;di<=2;di++)for(let dk=-2;dk<=2;dk++){const y=k+dk;if(y<0||y>M)continue;sum+=env[y*N+(j+di+N)%N];n++}
   next[k*N+j]=Math.max(grid[k*N+j],sum/n);
  }env=next;
 }
 const radius=(a,t)=>{const x=((a/TAU*N)%N+N)%N,y=clamp(t/Math.PI*M,0,M),j=Math.floor(x),k=Math.floor(y),k1=Math.min(k+1,M);return lerp(lerp(env[k*N+j],env[k*N+(j+1)%N],x-j),lerp(env[k1*N+j],env[k1*N+(j+1)%N],x-j),y-k)};
 let eyeTop=-Infinity;root.traverse(o=>{if(!o.isMesh||!/sclera|eye_globe|eyeball|iris|cornea/i.test(o.name)||/lash|lid|brow/i.test(o.name))return;const a=o.geometry.attributes.position;for(let i=0;i<a.count;i++){v.fromBufferAttribute(a,i).applyMatrix4(o.matrixWorld);eyeTop=Math.max(eyeTop,v.y)}});
 if(!Number.isFinite(eyeTop)||eyeTop>scalp.top-.025)eyeTop=cy+.004;
 const base=new T.Color(color),group=new T.Group();group.name='HAIR_MALE_FLOW_P11_'+style;
 const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:old?.58:.52,metalness:0,side:T.DoubleSide});
 const part=old?-.5:ninja?.45:-.65;
 // Single continuous directional groom shell. Hairline is irregular in a
 // controlled way; avoid a perfectly straight helmet boundary.
 function edge(a){const f=Math.cos(a),s=Math.abs(Math.sin(a)),notch=Math.exp(-(((Math.abs(f)-.10)/.30)**2));
  const front=old?.72:ninja?.99:1.03+.10*Math.sin(a+.6);
  const back=old?1.96:ninja?1.55:1.76;
  return lerp(back,front,smooth((f+.42)/1.05))-.17*notch+.035*Math.sin(a*13+part)+.018*Math.sin(a*29);
 }
 function surface(a,t,lift=0){const d=V(rx*Math.sin(t)*Math.sin(a),ry*Math.cos(t),rz*Math.sin(t)*Math.cos(a)),n=d.clone().normalize();
  const f=Math.cos(a),volume=(old?.009:.010)+.007*Math.max(0,Math.cos(t))+.003*Math.sin(a+part)**2;
  return d.multiplyScalar(radius(a,t)).add(origin).addScaledVector(n,volume+lift);
 }
 // Longitudinal texture follows one comb direction. Texture is vertex color
 // (fully GLB portable), not elevated ridges or individual needle tubes.
 function tone(a,t,u){const phase=a+(old?-1.2:ninja?1.0:.85)*Math.sin(t*.9)+.08*Math.sin(a*3+t);
  const stripe=.5+.5*Math.sin(phase*61+2.1*Math.sin(phase*7));
  return (.76+.30*stripe+.07*Math.sin(phase*13+t*4))*(.90+.10*Math.sin(Math.PI*u));
 }
 function builder(name){const pos=[],col=[],ind=[];return {pos,col,ind,add(pt,k){pos.push(...pt.clone().applyMatrix4(inv).toArray());col.push(...base.clone().multiplyScalar(k).toArray());return pos.length/3-1},mesh(){if(!ind.length)return;const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('color',new T.Float32BufferAttribute(col,3));g.setIndex(ind);g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();const m=new T.Mesh(g,mat);m.name='HAIR_'+name;group.add(m);return m}}}
 const cap=builder('P11_COMBED_SCALP'),cols=240,rows=65;
 cap.add(surface(0,0),.90);
 for(let k=1;k<=rows;k++)for(let j=0;j<cols;j++){
  const a=TAU*j/cols,u=k/rows,t=edge(a)*u;
  const pt=surface(a,t,-.004*smooth((u-.88)/.12));
  cap.add(pt,tone(a,t,u));
 }
 for(let j=0;j<cols;j++)cap.ind.push(0,1+(j+1)%cols,1+j);
 for(let k=1;k<rows;k++)for(let j=0;j<cols;j++){const a=1+(k-1)*cols+j,b=1+(k-1)*cols+(j+1)%cols,c=a+cols,d=b+cols;cap.ind.push(a,b,c,b,d,c)}
 cap.mesh();
 // Low relief, overlapping surface-following fringe/side/nape patches. Roots
 // embedded in the cap; tips retain nonzero width and follow the skull, with
 // no independent cylindrical fine strands and no radial crown rings.
 let locks=0;
 const zones={front:builder('P11_SWEPT_FRINGE'),side:builder('P11_TEMPLE_LAYERS'),back:builder('P11_NAPE_LAYERS')};
 for(let j=0;j<64;j++){
  const a=TAU*(j+.24*Math.sin(j*2.1))/64,f=Math.cos(a);
  if(old&&f>.62)continue;
  const z=f>.45?zones.front:f<-.45?zones.back:zones.side;
  const w=(f>.45?.105:.085)*(1+.20*Math.sin(j*1.8)),end=edge(a)+(f>.45?(ninja?.15:.095):f<-.45?(old?.16:.09):.06)*(1+.25*Math.sin(j*1.4));
  const start=edge(a)*(.50+.14*Math.sin(j*2.4)),sweep=(old?-.36:ninja?.36:.42),offset=z.pos.length/3,U=20,W=10;
  for(let i=0;i<=U;i++){const u=i/U,t=lerp(start,end,u),aMid=a-sweep*(1-u),width=w*(.30+.70*smooth(u/.25))*(1-.70*smooth((u-.68)/.32));
   for(let k=0;k<=W;k++){const q=k/W*2-1,aa=aMid+width*q;
    const lift=.002+.003*Math.sin(Math.PI*u)*Math.cos(q*Math.PI/2)-.002*smooth((u-.90)/.10);
    const pt=surface(aa,t,lift);
    if(f>.45)pt.y=Math.max(pt.y,eyeTop+(ninja?.001:.008));
    z.add(pt,tone(aa,t,u)*(1+.035*Math.cos(q*10)));
   }
  }
  for(let i=0;i<U;i++)for(let k=0;k<W;k++){const a=offset+i*(W+1)+k,b=a+W+1;z.ind.push(a,a+1,b,a+1,b+1,b)}locks++;
 }
 for(const z of Object.values(zones))z.mesh();
 if(ninja){const knot=new T.SphereGeometry(1,40,24),a=knot.attributes.position,c=[];const center=V(cx-.004,scalp.top+.017,cz-rz*.48);
  for(let i=0;i<a.count;i++){const q=V().fromBufferAttribute(a,i),phase=Math.atan2(q.z,q.x),pt=V(q.x*.028,q.y*.023,q.z*.031).add(center).applyMatrix4(inv);a.setXYZ(i,...pt.toArray());c.push(...base.clone().multiplyScalar(.78+.24*(.5+.5*Math.sin(phase*22+q.y*9))).toArray())}
  knot.setAttribute('color',new T.Float32BufferAttribute(c,3));knot.computeVertexNormals();const mesh=new T.Mesh(knot,mat);mesh.name='HAIR_P11_TIED_KNOT';group.add(mesh);
 }
 group.userData={method:'p11-continuous-combed-shell',style,locks,fibers:0,sourceVertices:p.count,reference:'P5-P10 approximate landmarks; Garan/Shion oblique original artwork; visual validation pending'};
 return group;
}

export function sculptIndependentMaleHair(skin,root,eyes,id,color,{p15=false,p16=false,p17=false}={}){
 root.updateMatrixWorld(true);skin.geometry.computeBoundingBox();
 const p=skin.geometry.attributes.position,top=skin.geometry.boundingBox.max.y,ey=eyes.getCenter(V()).y,h=top-ey;
 if(!Number.isFinite(h)||h<.035||h>.22)throw Error('P14 invalid crown/eye landmarks');
 const upper=new T.Box3();for(let i=0;i<p.count;i++){const q=V().fromBufferAttribute(p,i);if(q.y>ey+h*.33)upper.expandByPoint(q)}
 const center=upper.getCenter(V());center.y=ey+h*.24;
 const dim=upper.getSize(V()),rx=dim.x*.5,rz=dim.z*.5,ry=top-center.y,old=id==='garan',ninja=id==='shion',base=new T.Color(color),group=new T.Group();
 if(p17)p16=true;
 const prefix=p17?'HAIR_P17_':p16?'HAIR_P16_':p15?'HAIR_P15_':'HAIR_P14_';group.name=prefix+id;
 const ray=new T.Raycaster(),N=p16?96:72,M=p16?56:36,tMax=p16?2.63:2.15,table=new Float32Array(N*(M+1));
 const dir=(a,t)=>V(Math.sin(t)*Math.sin(a),Math.cos(t),Math.sin(t)*Math.cos(a));
 for(let k=0;k<=M;k++)for(let j=0;j<N;j++){
  const d=dir(j*TAU/N,k*tMax/M);ray.set(p16?center:center.clone().addScaledVector(d,1),p16?d:d.clone().negate());
  const hit=ray.intersectObject(skin,false)[0],r=hit?hit.point.clone().sub(center).dot(d):0;
  const fallback=1/Math.sqrt((d.x/Math.max(rx,.025))**2+(d.y/Math.max(ry,.025))**2+(d.z/Math.max(rz,.025))**2);
  table[k*N+j]=r>.015&&r<.35?r:fallback;
 }
 const radius=(a,t)=>{const x=((a/TAU*N)%N+N)%N,y=clamp(t/tMax*M,0,M),j=Math.floor(x),k=Math.floor(y),n=Math.min(M,k+1);
  return lerp(lerp(table[k*N+j],table[k*N+(j+1)%N],x-j),lerp(table[n*N+j],table[n*N+(j+1)%N],x-j),y-k)};
 let rearAdjustment=0,frontAdjustment=0,volumeX=0,volumeZ=0,volumeY=0;
 const edge=a=>{const f=Math.cos(a);if(p16){const front=old?.92:ninja?1.15:1.23+.13*Math.sin(a+.65),rear=old?2.51:ninja?2.25:2.45;const temple=.17*Math.exp(-((f/.22)**2));return clamp(lerp(rear+rearAdjustment,front+frontAdjustment,smooth((f+.76)/1.76))-temple+.018*Math.sin(a*13),.75,tMax-.04)}if(p15){const front=old?.87:ninja?1.08:1.10+.12*Math.sin(a+.7);return lerp(old?2.04:ninja?1.82:1.87,front,smooth((f+.48)/1.48))-.15*Math.exp(-((f/.34)**2))+.026*Math.sin(a*11)}return lerp(old?1.94:ninja?1.72:1.85,old?.76:ninja?.99:1.04,smooth((f+.45)/1.45))-.12*Math.exp(-((f/.34)**2))+.025*Math.sin(a*9)};
 const point=(a,t,lift)=>{
  const d=dir(a,t),extra=p17?Math.max(0,volumeX*d.x*d.x+volumeZ*d.z*d.z+volumeY*Math.max(0,d.y)**2):0;
  return center.clone().addScaledVector(d,radius(a,t)+lift+extra);
 };
 // Fit the scalp guide before constructing the detailed mesh. Compare actual
 // projected extrema in front/side/back to recorded normalized landmarks.
 // Garan and Shion do not have orthographic reference sets: their targets
 // are explicitly authored estimates, not source measurements.
 let fit=null;
 if(p17){
  let earMin=Infinity,earMax=-Infinity;
  for(let i=0;i<p.count;i++){const y=p.getY(i);if(y<ey-h*.28||y>ey+h*.10)continue;earMin=Math.min(earMin,p.getX(i));earMax=Math.max(earMax,p.getX(i))}
  const earWidth=earMax-earMin;
  if(!Number.isFinite(earWidth)||earWidth<.05)throw Error('P17 ear landmarks invalid');
  const earBottom=ey-h*.30;
  const target=old?{frontWidth:earWidth*1.12,backWidth:earWidth*1.12,sideDepth:earWidth*1.18,crown:ey+h*1.14,nape:earBottom-h*.34}:ninja?{frontWidth:earWidth*1.10,backWidth:earWidth*1.10,sideDepth:earWidth*1.13,crown:ey+h*1.12,nape:earBottom-h*.17}:{frontWidth:earWidth*375/319,backWidth:earWidth*348/294,sideDepth:earWidth*425/319,crown:ey+earWidth*252/319,nape:earBottom-earWidth*72/294};
  // P17 targets are based on the existing manually recorded pixel ratios.
  // Crown/side depth use an inferred common scale, not a calibrated camera.
  function measure(){
   const b=new T.Box3();let nape=Infinity,fringe=Infinity;
   for(let j=0;j<72;j++){const a=TAU*j/72;for(let k=0;k<=24;k++){const q=point(a,edge(a)*k/24,.008);b.expandByPoint(q);if(Math.cos(a)<-.80)nape=Math.min(nape,q.y);if(Math.cos(a)>.85)fringe=Math.min(fringe,q.y)}}
   const sz=b.getSize(V());return {frontWidth:sz.x,backWidth:sz.x,sideDepth:sz.z,crown:b.max.y,nape,fringe};
  }
  const score=m=>Object.keys(target).reduce((n,k)=>n+((m[k]-target[k])/earWidth)**2,0);
  let best=measure(),bestScore=score(best),history=[{iteration:0,error:bestScore,...best}];
  for(let iteration=1;iteration<=32;iteration++){
   const step=h*.028*Math.pow(.89,iteration-1),angular=.12*Math.pow(.90,iteration-1);
   let bestParams=[volumeX,volumeZ,volumeY,rearAdjustment,frontAdjustment];
   const oldParams=bestParams.slice();
   for(let k=0;k<5;k++)for(const sign of [-1,1]){
    const a=oldParams.slice();a[k]=clamp(a[k]+sign*(k<3?step:angular),k<3?0:-.25,k<3?h*.45:.35);
    [volumeX,volumeZ,volumeY,rearAdjustment,frontAdjustment]=a;
    const m=measure(),s=score(m);if(s<bestScore){best=m;bestScore=s;bestParams=a}
   }
   [volumeX,volumeZ,volumeY,rearAdjustment,frontAdjustment]=bestParams;
   history.push({iteration,error:bestScore,...best});
   if(bestScore<.003)break;
  }
  fit={source:id==='commander-male'?'docs/male-reference-measurements-v7914.json; approximate three-view landmark ratios':'authored estimates from oblique artwork only',target,actual:best,normalizedRms:Math.sqrt(bestScore/Object.keys(target).length),iterations:history.length-1,history,fullSilhouetteMatched:false};
 }
 const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:.62,metalness:0,side:T.DoubleSide});
 function build(name){const pos=[],col=[],idx=[],uv=[];return {pos,idx,add(v,s,u=0,w=0){pos.push(...v.toArray());col.push(...base.clone().multiplyScalar(s).toArray());uv.push(u,w)},finish(){const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('color',new T.Float32BufferAttribute(col,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();g.computeBoundingSphere();const m=new T.Mesh(g,mat);m.name=prefix+name;group.add(m)}}}
 function grid(mesh,start,U,W){for(let i=0;i<U;i++)for(let j=0;j<W;j++){const a=start+i*(W+1)+j,b=a+W+1;mesh.idx.push(a,a+1,b,a+1,b+1,b)}}
 const under=build('SCALP_UNDERLAYER'),C=144,R=48;
 if(p16){
  // A single crown pole eliminates the coincident-vertex normal seam.
  under.add(point(0,0,.005+h*.034),.76,.5,0);
  for(let i=1;i<=R;i++)for(let j=0;j<C;j++){const a=TAU*j/C,t=edge(a)*i/R;under.add(point(a,t,.005+h*.034),.72+.06*Math.sin(a*53+t*12),j/C,i/R)}
  for(let j=0;j<C;j++)under.idx.push(0,1+j,1+(j+1)%C);
  for(let i=1;i<R;i++)for(let j=0;j<C;j++){const a=1+(i-1)*C+j,b=1+(i-1)*C+(j+1)%C,c=a+C,d=b+C;under.idx.push(a,c,b,b,c,d)}
 }else{for(let i=0;i<=R;i++)for(let j=0;j<=C;j++){const a=TAU*j/C,t=edge(a)*i/R;under.add(point(a,t,.004+h*.025),.69+.10*Math.sin(a*53+t*12),j/C,i/R)}grid(under,0,R,C)}
 under.finish();
 const locks=build('CURVED_LOCKS');
 for(let layer=0;layer<3;layer++)for(let j=0;j<62;j++){
  const a=TAU*(j+.34*layer+.15*Math.sin(j*2.3))/62,f=Math.cos(a),front=f>.53,side=Math.abs(f)<.53;
  const end=Math.min(tMax,edge(a)+(front?(old?.06:ninja?.19:.12):side?.08:.10)+.027*Math.sin(j*2.1+layer)+((p15||p16)&&front&&!old?.12+.15*Math.sin(a*4+layer*.9):0)),startT=(.10+.20*layer)*end;
  const sweep=(p15||p16)?(old?-.72:ninja?(Math.sin(a)>0?-.55:.55):.76):old?-.48:ninja?.28:.42,w0=(front?.12:.10)*(1+.16*Math.sin(j*1.9)),U=25,W=10,start=locks.pos.length/3;
  for(let i=0;i<=U;i++){const u=i/U,mid=a-sweep*(1-u)*(1-.25*layer),t=lerp(startT,end,u),w=w0*(.27+.73*smooth(u/.24))*(1-.95*smooth((u-.76)/.24));
   for(let k=0;k<=W;k++){const q=k/W*2-1,aa=mid+w*q,lift=.006+h*(.026+.028*layer)*Math.sin(Math.PI*u)+h*.022*Math.cos(q*Math.PI/2)*Math.sin(Math.PI*u),v=point(aa,t,lift);
    if(front&&Math.abs(v.x-center.x)<dim.x*.34)v.y=Math.max(v.y,(p15||p16)?eyes.max.y+h*.035:ey+h*(old?.37:.11));
    locks.add(v,.76+.14*Math.cos(q*10+j*.8)+.11*Math.cos(q*Math.PI/2)+.07*Math.sin(u*9+j),k/W,u);
   }
  }grid(locks,start,U,W);
 }locks.finish();
 if(p16){
  // Separate temple/nape locks and deliberately unequal swept fringe tips.
  const sectionSets=p17?{front:build('FRINGE'),left:build('LEFT_TEMPLE'),right:build('RIGHT_TEMPLE'),rear:build('NAPE')}:null,shared=sectionSets?null:build('TEMPLE_NAPE_FRINGE'),U=24,W=12;
  for(let j=0;j<44;j++){
   const a=TAU*(j+.19*Math.sin(j*2.1))/44,f=Math.cos(a),front=f>.58,side=Math.abs(f)<.58;
   if(old&&front)continue;
   const sections=sectionSets?(front?sectionSets.front:f<-.58?sectionSets.rear:Math.sin(a)<0?sectionSets.left:sectionSets.right):shared;
   const end=Math.min(tMax-.015,edge(a)+(front?.16+.12*Math.sin(j*1.9):side?.12:.12)+.035*Math.cos(j*2.7)),startT=edge(a)*(front?.48:.61),start=sections.pos.length/3;
   for(let i=0;i<=U;i++){const u=i/U,mid=a-(old?-.43:ninja?(Math.sin(a)>0?-.44:.44):.55)*(1-u),t=lerp(startT,end,u),width=(front?.15:.105)*(1-.94*smooth((u-.64)/.36));
    for(let k=0;k<=W;k++){const q=2*k/W-1,v=point(mid+q*width,t,.006+h*.055*Math.sin(Math.PI*u)*Math.cos(q*Math.PI/2));
     if(front&&Math.abs(v.x-center.x)<dim.x*.36)v.y=Math.max(v.y,eyes.max.y+h*.022);
     sections.add(v,.77+.14*Math.cos(q*13+j)+.10*Math.cos(q*Math.PI/2),k/W,u);
    }
   }grid(sections,start,U,W);
  }if(sectionSets){for(const s of Object.values(sectionSets))if(s.pos.length)s.finish()}else shared.finish();
 }
 if(ninja){const tied=build('TIED_BUNDLES'),anchor=point(Math.PI,p17?.58:.38,p17?.002:.012),U=30,W=12;
  for(let j=0;j<28;j++){const a=TAU*j/28,start=anchor.clone().add(V(Math.cos(a)*h*.11,Math.sin(a)*h*.06-(p17?h*.055:0),Math.sin(a)*h*.10)),bend=anchor.clone().add(V(Math.cos(a)*h*.21,h*.34,-h*.27)),end=anchor.clone().add(V(Math.cos(a)*h*.20,h*(.02+.13*Math.sin(a)),-h*(.52+.11*Math.cos(a)))),curve=new T.QuadraticBezierCurve3(start,bend,end),index=tied.pos.length/3;
   for(let i=0;i<=U;i++){const t=i/U,c=curve.getPoint(t),tan=curve.getTangent(t),s=V().crossVectors(tan,V(0,0,1)).normalize(),n=V().crossVectors(s,tan).normalize(),w=h*.048*(.72+.28*Math.sin(Math.PI*t))*(1-.92*t*t*t);
    for(let k=0;k<=W;k++){const q=TAU*k/W;tied.add(c.clone().addScaledVector(s,w*Math.cos(q)).addScaledVector(n,w*.72*Math.sin(q)),.77+.20*Math.cos(q*2+j),k/W,t)}
   }grid(tied,index,U,W);
  }tied.finish();
 }
 let coverage=null;
 if(p16){
  group.updateMatrixWorld(true);
  // Geometric occlusion checks inside the intended scalp boundary. Deliberately
  // exclude the exposed forehead, ears, and the lower neck.
  const misses=[],zones={crown:0,temple:0,nape:0};let tested=0;
  for(let j=0;j<36;j++){const a=TAU*j/36;for(const fraction of [.18,.48,.72,.88]){
   const t=edge(a)*fraction,d=dir(a,t);
   ray.set(center,d);const skinHit=ray.intersectObject(skin,false)[0];if(!skinHit)continue;
   const hairHits=ray.intersectObject(group,true);const outer=hairHits.reduce((m,v)=>Math.max(m,v.distance),0);
   const zone=fraction<.3?'crown':Math.cos(a)<-.4?'nape':'temple';zones[zone]++;tested++;
   if(outer<skinHit.distance+.0002)misses.push({zone,a,t,skin:skinHit.distance,hair:outer});
  }}
  coverage={tested,misses:misses.length,zones,scalpLimit:tMax,frontAngle:edge(0),rearAngle:edge(Math.PI),sideAngle:edge(Math.PI/2)};
  if(tested<100||misses.length>Math.max(1,Math.floor(tested*.02)))throw Error('P16頭皮被覆不足 '+misses.length+'/'+tested);
 }
 group.userData={fit,method:p17?'P17 projected landmark regression and separate hair regions':p16?'P16 extended temple/nape and layered fringe':p15?'P15 asymmetric swept locks on sampled scalp':'P14 independent scalp ray samples and curved locks',reference:id,eyeY:ey,crownY:top,sampledRays:N*(M+1),coverage,visualApproval:false};return group;
}
