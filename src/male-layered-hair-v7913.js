import * as T from 'three';
import {MALE_GROOM_PROFILES} from './male-groom-profiles-v7914.mjs?v=7917';
// P5: three-view reference, measured scalp underlayer + swept tapered locks +
// fine strand ribbons. All mesh geometry is portable GLB, not a shader illusion.
const TAU=2*Math.PI,clamp=T.MathUtils.clamp,lerp=T.MathUtils.lerp;
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const smooth=(x)=>{x=clamp(x,0,1);return x*x*(3-2*x)};
export function makeMaleScalpHair(skin,root,scalp,{style='commander-male',color=0x29262a}={}){
 const cx=scalp.centerX,cy=scalp.centerY,cz=scalp.centerZ,rx=scalp.width/2,ry=scalp.top-cy,rz=scalp.depth/2,origin=V(cx,cy,cz);
 if(![rx,ry,rz].every(x=>Number.isFinite(x)&&x>.025))throw Error('男性髪採寸失敗');
 const N=144,M=72,grid=new Float32Array(N*(M+1)),p=skin.geometry.attributes.position,v=V();
 // Ignore lower neck and front nose: only the cranial envelope is used.
 for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).applyMatrix4(skin.matrixWorld);const x=(v.x-cx)/rx,y=(v.y-cy)/ry,z=(v.z-cz)/rz,r=Math.hypot(x,y,z);if(r<.1||r>2.4||v.y<cy-.060)continue;const a=(Math.atan2(x,z)+TAU)%TAU,t=Math.acos(clamp(y/r,-1,1));if(Math.cos(a)>.55&&v.y<cy+.002)continue;const j=Math.round(a/TAU*N)%N,k=Math.round(t/Math.PI*M);if(k<=M)grid[k*N+j]=Math.max(grid[k*N+j],r)}
 const envelope=new Float32Array(grid.length);
 for(let k=0;k<=M;k++)for(let j=0;j<N;j++){let hi=0;for(let di=-3;di<=3;di++)for(let dk=-3;dk<=3;dk++){const y=k+dk;if(y<0||y>M)continue;hi=Math.max(hi,grid[y*N+(j+di+N)%N])}envelope[k*N+j]=Math.max(.90,hi)}
 const radius=(a,t)=>{const x=((a/TAU*N)%N+N)%N,y=clamp(t/Math.PI*M,0,M),j=Math.floor(x),k=Math.floor(y),k1=Math.min(k+1,M);return lerp(lerp(envelope[k*N+j],envelope[k*N+(j+1)%N],x-j),lerp(envelope[k1*N+j],envelope[k1*N+(j+1)%N],x-j),y-k)};
 let eyeTop=-Infinity,eyeLeft=Infinity,eyeRight=-Infinity;
 root.traverse(o=>{if(!o.isMesh||!/sclera|eye_globe|eyeball|iris|cornea/i.test(o.name)||/lash|lid|brow/i.test(o.name))return;const a=o.geometry.attributes.position;if(!a)return;for(let i=0;i<a.count;i++){v.fromBufferAttribute(a,i).applyMatrix4(o.matrixWorld);eyeTop=Math.max(eyeTop,v.y);eyeLeft=Math.min(eyeLeft,v.x);eyeRight=Math.max(eyeRight,v.x)}});
 if(!Number.isFinite(eyeTop)||eyeTop>scalp.top-.025){eyeTop=cy+.004;eyeLeft=cx-rx*.78;eyeRight=cx+rx*.78}
 const inv=root.matrixWorld.clone().invert(),base=new T.Color(color),old=style==='garan',ninja=style==='shion',profile=MALE_GROOM_PROFILES[style]||MALE_GROOM_PROFILES['commander-male'],sweep=profile.sweep;
 // Measure actual ear extent in the deformed skin; use the eyes as vertical anchor.
 let earMin=Infinity,earMax=-Infinity,earBottom=Infinity;for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).applyMatrix4(skin.matrixWorld);if(v.y<eyeTop+.015&&v.y>eyeTop-.085&&Math.abs(v.x-cx)>rx*.76){earMin=Math.min(earMin,v.x);earMax=Math.max(earMax,v.x);if(Math.abs(v.x-cx)>rx*.93)earBottom=Math.min(earBottom,v.y)}}
 const earWidth=Number.isFinite(earMax-earMin)&&earMax-earMin>rx*1.5?earMax-earMin:rx*2.25;earBottom=Number.isFinite(earBottom)?earBottom:eyeTop-.050;
 const targetTop=Math.max(scalp.top+.012,eyeTop+profile.crownAboveEye*earWidth),targetHalf=profile.hairWidth*earWidth/2,fringeY=eyeTop+profile.frontGap*earWidth,napeY=earBottom-profile.napeBelowEar*earWidth;
 const topLift=clamp(targetTop-scalp.top,.012,.045),sideLift=clamp(targetHalf-rx,.010,.038);
 let seed=style==='garan'?29017:style==='shion'?34019:17231;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 // Hairline: high center forehead, open ear notches, tapered nape.
 const edge=a=>{const f=Math.cos(a),s=Math.abs(Math.sin(a));const front=profile.capFront+.06*Math.sin(a+.4)+.30*s;const back=1.28+.48*smooth(-f);const ear=.12*Math.exp(-Math.pow((Math.abs(f)-.07)/.29,2));return lerp(back,front,smooth((f+.25)/.65))-ear};
 const eyeClear=(pt,a,extra=0)=>{if(Math.cos(a)>.44&&pt.x>eyeLeft-.006&&pt.x<eyeRight+.006)pt.y=Math.max(pt.y,eyeTop+.005+extra);return pt};
 function point(a,t,lift=0){const d=V(Math.sin(t)*Math.sin(a)*rx,Math.cos(t)*ry,Math.sin(t)*Math.cos(a)*rz),n=d.clone().normalize(),pt=d.multiplyScalar(radius(a,t)).add(origin).addScaledVector(n,lift);return eyeClear(pt,a)}
 // Underlayer remains above scalp, while tip targets extend independently of
 // the scalp polar boundary. This removes the P5 bowl-shaped perimeter.
 function tip(a,phase){const f=Math.cos(a),s=Math.sin(a),pt=point(a,edge(a),.005),jitter=(rnd()-.5)*.025;
 if(f>.42){pt.y=fringeY+.004+jitter*.65+earWidth*.055*Math.sin(a*2+.8)+(old?.014:0);pt.x+=earWidth*(old?-.10:.10)*Math.cos(a*.65)+earWidth*.055*Math.sin(phase);pt.z+=.009+.005*rnd()}
 else if(f<-.42){pt.y=napeY+.014+jitter*.70+earWidth*.13*(1-Math.abs(f))+.008*Math.sin(phase);pt.x=cx+(pt.x-cx)*.84+earWidth*.035*Math.sin(a*3+phase);pt.z-=.002}
 else{pt.y=earBottom+earWidth*(.12+profile.sideLength*.30)+jitter*.65;pt.x=cx+Math.sign(s)*(Math.max(Math.abs(pt.x-cx),targetHalf*.86));pt.z+=.004+earWidth*.045*Math.max(0,f)}return eyeClear(pt,a)}
 const group=new T.Group();group.name='HAIR_MALE_REFERENCE_P9_'+style;
 const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:.65,metalness:0,side:T.DoubleSide});
 function builder(name){const pos=[],col=[],ind=[];return {pos,col,ind,add(pt,tone){pos.push(...pt.clone().applyMatrix4(inv).toArray());col.push(...base.clone().multiplyScalar(tone).toArray());return pos.length/3-1},mesh(){const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('color',new T.Float32BufferAttribute(col,3));g.setIndex(ind);g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();const mesh=new T.Mesh(g,mat);mesh.name='HAIR_'+name;group.add(mesh);return mesh}}}
 // Continuous underlayer keeps scalp covered. Fine grooves are subordinate to
 // overlapping actual locks, never the entire hairstyle.
 const cap=builder('SCALP_UNDERLAYER'),cols=120,rows=40;
 cap.add(point(0,0,.005),.72);
 for(let k=1;k<=rows;k++)for(let j=0;j<cols;j++){const a=TAU*j/cols,u=k/rows,t=edge(a)*u;cap.add(point(a,t,.0038+.0012*Math.sin(a*39+u*9)*Math.sin(Math.PI*u)),.66+.08*Math.sin(a*45+u*10))}
 for(let j=0;j<cols;j++)cap.ind.push(0,1+(j+1)%cols,1+j);
 for(let k=1;k<rows;k++)for(let j=0;j<cols;j++){const a=1+(k-1)*cols+j,b=1+(k-1)*cols+(j+1)%cols,c=1+k*cols+j,d=1+k*cols+(j+1)%cols;cap.ind.push(a,b,c,b,d,c)}cap.mesh();
 const zones={crown:builder('CROWN_SWIRL'),fringe:builder('FRINGE_TAPERED'),left:builder('TEMPLE_LEFT'),right:builder('TEMPLE_RIGHT'),back:builder('NAPE_BACK'),fiber:builder('FINE_STRANDS'),knot:builder('TOP_KNOT')};
 // Each lock has a curved centerline, an elliptical cross-section, independent
 // tapered tips and ridge shading along its length. Fibers are small ribbons.
 let locks=0,fibers=0;
 function lock(a0,t0,a1,t1,width,height,zone,steps=24,sections=8,fine=false){
  const mesh=zones[zone],offset=mesh.pos.length/3,phase=rnd()*TAU,tone=.84+rnd()*.36;
  const terminal=tip(a1,phase),start=point(a0,t0,.002),front=Math.cos(a1),middle=point(lerp(a0,a1,.43),lerp(t0,t1,.42),height+topLift*.70+sideLift*.55),shoulder=point(lerp(a0,a1,.78),lerp(t0,t1,.76),height*.50+sideLift*.55);if(zone==='crown'||zone==='fiber'){terminal.lerp(point(a1,t1,.005),.72)}else{terminal.lerp(point(a1,t1,.005),.12+.35*rnd())}if(old&&front>.42){terminal.lerp(point(a1,t1,.008),.72)}
  // Maintain a curved outer envelope rather than cutting straight across the skull.
  // Smooth surface-following curves with independent staggered lengths.
  // Only the end portion leaves the fitted envelope; no abrupt projection gate.
  const endSurface=point(a1,t1,.004),offsetTip=terminal.clone().sub(endSurface),center=u=>{const a=lerp(a0,a1,u)+.20*Math.sin(Math.PI*u)*Math.sin(phase),t=lerp(t0,t1,u),lift=.003+height*Math.pow(Math.sin(Math.PI*u),1.15)+topLift*.40*Math.sin(Math.PI*u)*Math.max(0,Math.cos(t));const pt=point(a,t,lift);pt.addScaledVector(offsetTip,smooth((u-.48)/.52));return eyeClear(pt,a)};
  for(let k=0;k<=steps;k++){const u=k/steps,pt=center(u),tangent=center(Math.min(1,u+.006)).sub(center(Math.max(0,u-.006))).normalize();let n=pt.clone().sub(origin).normalize(),side=new T.Vector3().crossVectors(tangent,n).normalize();if(side.lengthSq()<.5)side=V(1,0,0);n.crossVectors(side,tangent).normalize();if(n.dot(pt.clone().sub(origin))<0)n.negate();
   const taper=(.20+.80*smooth(u/.24))*(1-.96*smooth((u-.51)/.49)),ww=width*taper,hh=Math.max(.000065,width*.15*taper);
   for(let j=0;j<sections;j++){const a=TAU*j/sections,pt2=pt.clone().addScaledVector(side,Math.cos(a)*ww).addScaledVector(n,Math.sin(a)*hh);eyeClear(pt2,lerp(a0,a1,u));mesh.add(pt2,tone*(.78+.19*Math.max(0,Math.sin(a))+.055*Math.sin(j*3.1+phase)+.025*Math.sin(u*25+phase)))}
  }
  for(let k=0;k<steps;k++)for(let j=0;j<sections;j++){const a=offset+k*sections+j,b=offset+k*sections+(j+1)%sections,c=a+sections,d=b+sections;mesh.ind.push(a,b,c,b,d,c)}
  if(fine)fibers++;else locks++;
 }
 // Layered rings around crown: varied origins and a consistent swirl, rather
 // than radial spikes. The frontal locks end near the eyebrows, not over eyes.
 for(let ring=0;ring<4;ring++){const count=[28,40,48,52][ring];for(let j=0;j<count;j++){const a=TAU*(j+(rnd()-.5)*.66)/count,front=Math.cos(a),t0=.08+ring*.19+rnd()*.12,tEnd=edge(a)*(.52+.47*rnd()),a0=a-sweep*(1-ring*.13),zone=ring<2?'crown':front>.48?'fringe':front<-.42?'back':Math.sin(a)>0?'right':'left';
  lock(a0,t0,a,tEnd,(old?.0065:.0070)*(.52+rnd()*.92),profile.volume*(.55+rnd()*.65),zone,24,12);
 }}
 // Explicit wispy temple and nape perimeter, with unequal lengths.
 for(let j=0;j<64;j++){const a=TAU*(j+rnd()*.7)/64,front=Math.cos(a);const zone=front>.48?'fringe':front<-.42?'back':Math.sin(a)>0?'right':'left';lock(a-sweep*.31,edge(a)*(.53+rnd()*.12),a,edge(a)*(.88+rnd()*.17),.0028+rnd()*.0035,.007+rnd()*.007,zone,18,8)}
 // Real fine-strand meshes along the same grooming flow, not alpha cards.
 for(let j=0;j<340;j++){const a=TAU*rnd(),t0=.13+rnd()*.70,t1=Math.max(t0+.14,edge(a)*(.68+.32*rnd()));lock(a-sweep*(.35+rnd()*.55),t0,a,t1,.00016+rnd()*.00023,.009+rnd()*.005,'fiber',15,3,true)}
 if(ninja){const z=zones.knot,center=V(cx,scalp.top+.020,cz-rz*.37),rings=12,segments=48;for(let i=0;i<=rings;i++)for(let j=0;j<=segments;j++){const t=TAU*j/segments,a=TAU*i/rings,rad=.025+.009*Math.cos(a);const pt=center.clone().add(V(Math.sin(t)*rad,.013*Math.sin(a)+.006*Math.sin(t*2),Math.cos(t)*rad*.78));z.add(pt,.77+.20*Math.sin(t*9+a*2)**2)}for(let i=0;i<rings;i++)for(let j=0;j<segments;j++){const a=i*(segments+1)+j,b=a+segments+1;z.ind.push(a,b,a+1,a+1,b,b+1)}}
 for(const z of Object.values(zones))if(z.ind.length)z.mesh();
 group.userData={method:'three-view-measured-groom-p9',locks,fibers,eyeClearance:eyeTop+.005,sourceVertices:p.count,measured:{earWidth,targetHalf,targetTop,fringeY,napeY,earBottom},reference:'manual image-space landmarks; no calibrated orthographic reconstruction'};
 return group;
}
