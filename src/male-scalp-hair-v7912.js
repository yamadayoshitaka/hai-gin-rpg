import * as T from 'three';
// Closed, sculpted short-hair surface from the actual cranial vertex envelope.
// Front boundary above eyes; no alpha cards, detached triangles or donor wig.
const TAU=Math.PI*2,clamp=T.MathUtils.clamp;
export function makeMaleScalpHair(skin,root,scalp,{style='commander-male',color=0x302820}={}){
 const cx=scalp.centerX,cy=scalp.centerY,cz=scalp.centerZ,rx=scalp.width/2,ry=scalp.top-cy,rz=scalp.depth/2;
 if(![rx,ry,rz].every(x=>Number.isFinite(x)&&x>.025))throw Error('男性髪採寸失敗');
 const N=96,M=56,grid=new Float32Array(N*(M+1)),p=skin.geometry.attributes.position,v=new T.Vector3();
 for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).applyMatrix4(skin.matrixWorld);const x=(v.x-cx)/rx,y=(v.y-cy)/ry,z=(v.z-cz)/rz,r=Math.hypot(x,y,z);if(r<.1||r>3)continue;const a=(Math.atan2(x,z)+TAU)%TAU,j=Math.round(a/TAU*N)%N,k=Math.round(Math.acos(clamp(y/r,-1,1))/Math.PI*M);if(k<=M)grid[k*N+j]=Math.max(grid[k*N+j],r)}
 const radius=(a,t)=>{const j=Math.round(a/TAU*N),k=Math.round(t/Math.PI*M);let max=0;for(let di=-2;di<=2;di++)for(let dk=-2;dk<=2;dk++){const y=k+dk;if(y<0||y>M)continue;max=Math.max(max,grid[y*N+(j+di+N)%N])}return Math.max(.86,max)};
 const rows=36,cols=120,positions=[],colors=[],indices=[],inv=root.matrixWorld.clone().invert(),base=new T.Color(color);
 const edge=a=>{const f=Math.cos(a),side=Math.abs(Math.sin(a));return f>0?.94+.40*side+.09*Math.sin(a):1.34+.28*(-f)};
 // Use a single vertex at the crown; circular rings have no seam duplicates.
 const add=(a,u)=>{const t=edge(a)*u,r=radius(a,t),dir=new T.Vector3(Math.sin(t)*Math.sin(a)*rx,Math.cos(t)*ry,Math.sin(t)*Math.cos(a)*rz),sweep=a+(style==='shion'?-.65:.52)*u,grain=Math.sin(sweep*23+u*7),grain2=Math.sin(sweep*61+u*13),bulge=(style==='garan'?.003:.006)*Math.sin(Math.PI*u)**2,margin=.003+bulge+.0015*grain*Math.sin(Math.PI*u)+.0005*grain2*Math.sin(Math.PI*u);
  const pt=dir.clone().multiplyScalar(r).add(new T.Vector3(cx,cy,cz)).addScaledVector(dir.normalize(),margin);
  // Hard eye clearance on the frontal side. Keep the fringe above the orbital region.
  if(Math.cos(a)>.5)pt.y=Math.max(pt.y,cy+.003);
  pt.applyMatrix4(inv);positions.push(...pt.toArray());const tone=base.clone().multiplyScalar(.88+.09*grain+.035*grain2+.12*(1-u));colors.push(...tone.toArray());
 };
 add(0,0);for(let k=1;k<=rows;k++)for(let j=0;j<cols;j++)add(TAU*j/cols,k/rows);
 for(let j=0;j<cols;j++)indices.push(0,1+(j+1)%cols,1+j);
 for(let k=1;k<rows;k++)for(let j=0;j<cols;j++){const a=1+(k-1)*cols+j,bb=1+(k-1)*cols+(j+1)%cols,c=1+k*cols+j,d=1+k*cols+(j+1)%cols;indices.push(a,bb,c,bb,d,c)}
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));geo.setIndex(indices);geo.computeVertexNormals();geo.computeBoundingBox();geo.computeBoundingSphere();
 const mesh=new T.Mesh(geo,new T.MeshStandardMaterial({vertexColors:true,roughness:.66,metalness:0,side:T.DoubleSide}));mesh.name='HAIR_MALE_SCALP_'+style;mesh.userData={method:'measured-scalp-cap-v1',frontEyeClearance:true,sourceVertices:p.count};return mesh;
}
