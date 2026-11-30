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
