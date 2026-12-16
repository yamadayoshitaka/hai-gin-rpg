// P615: independent source-driven part geometry and reproducible quality measurement.
// Model coordinates: x right, y up, z toward the reference camera.
export const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const mix=(a,b,t)=>a+(b-a)*t, PI=Math.PI,TAU=2*PI;
const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,s)=>a.map(v=>v*s);
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>mul(a,1/Math.max(1e-8,Math.hypot(...a)));
const median=a=>{a.sort((x,y)=>x-y);return a[Math.floor(a.length/2)]||0};
const px=(u,v)=>[2*u-1,1-2*v];
const uv=(x,y)=>[(x+1)/2,(1-y)/2];
const sample=(a,w,h,x,y)=>a[clamp(Math.floor(y),0,h-1)*w+clamp(Math.floor(x),0,w-1)];
const sum=a=>a.reduce((s,x)=>s+x,0);
export const DEFAULTS={grid:176,threshold:15,depth:.17,arch:.13,width:1,turns:4.5,phase:0,spread:1,grain:.045,segments:84,sides:12,snap:.035,repair:0,plait:0};
export const PARTS=[
 {id:'fringe',name:'アルテア・前髪',file:'11026.webp',kind:'fringe',scope:'前髪単体・正面',modes:['locks','relief']},
 {id:'braid',name:'アルテア・三つ編み',file:'11023.webp',kind:'braid',scope:'三つ編み単体・斜め正面',modes:['braid','relief']},
 {id:'bun',name:'アルテア・後頭部結髪',file:'11024.webp',kind:'bun',scope:'後頭部・背面',modes:['locks','relief']},
 {id:'altea-front',name:'アルテア・王冠付き正面',file:'11028.webp',kind:'reference',scope:'組み立て用参照・正面'},
 {id:'altea-left',name:'アルテア・左側面',file:'11035.webp',kind:'reference',scope:'組み立て用参照・左'},
 {id:'altea-right',name:'アルテア・右側面',file:'11027.webp',kind:'reference',scope:'組み立て用参照・右'},
 {id:'lucia-front',name:'リュシア・正面',file:'11129.webp',kind:'reference',scope:'顔付き参照・正面'},
 {id:'lucia-back',name:'リュシア・背面',file:'11126.webp',kind:'reference',scope:'顔付き参照・背面'},
 {id:'lucia-left',name:'リュシア・左側面',file:'11132.webp',kind:'reference',scope:'顔付き参照・左'},
 {id:'lucia-right',name:'リュシア・右側面',file:'11133.webp',kind:'reference',scope:'顔付き参照・右'}
];
export function analyze(image,threshold=15){
 const {width:w,height:h,data:a}=image,n=w*h,lum=new Float32Array(n),distColor=new Float32Array(n),mask=new Uint8Array(n),border=[[],[],[]];
 for(let y=0;y<h;y+=4)for(let x=0;x<w;x+=4)if(x<Math.max(2,w*.035)||x>w*.965||y<h*.035||y>h*.965){const k=(y*w+x)*4;if(Math.max(a[k],a[k+1],a[k+2])-Math.min(a[k],a[k+1],a[k+2])<18)for(let j=0;j<3;j++)border[j].push(a[k+j])}
 const bg=border.map(v=>v.length?median(v):150),fg=[[],[],[]];
 for(let i=0;i<n;i++){const k=4*i,r=a[k],g=a[k+1],b=a[k+2],d=Math.hypot(r-bg[0],g-bg[1],b-bg[2]),ch=Math.max(r,g,b)-Math.min(r,g,b);lum[i]=.2126*r+.7152*g+.0722*b;distColor[i]=d;
  if(a[k+3]>30&&(d>threshold*1.5&&ch>6||ch>threshold*.86||d>threshold*2.5))mask[i]=1;
 }
 // Close one-pixel holes; remove tiny disconnected compression artifacts.
 const closed=mask.slice();for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){const i=y*w+x;if(!mask[i]&&mask[i-1]+mask[i+1]+mask[i-w]+mask[i+w]>=3)closed[i]=1}
 const comp=components(closed,w,h);const largest=comp.reduce((m,p)=>Math.max(m,p.length),0),keep=new Uint8Array(n);for(const c of comp)if(c.length>=Math.max(5,largest*.00008))for(const i of c)keep[i]=1;
 for(let i=0;i<n;i++)if(keep[i]&&i%11===0){for(let j=0;j<3;j++)fg[j].push(a[i*4+j])}
 const distance=distanceField(keep,w,h),flow=flowField(lum,keep,w,h);
 return {width:w,height:h,data:a,mask:keep,lum,distance,flow,bg,color:fg.map(median),components:comp.filter(c=>c.length>=Math.max(5,largest*.00008)).length};
}
function components(m,w,h){const seen=new Uint8Array(m.length),all=[];for(let i=0;i<m.length;i++)if(m[i]&&!seen[i]){const q=[i];seen[i]=1;for(let j=0;j<q.length;j++){const k=q[j],x=k%w;for(const p of [x?k-1:-1,x<w-1?k+1:-1,k-w,k+w])if(p>=0&&p<m.length&&m[p]&&!seen[p]){seen[p]=1;q.push(p)}}all.push(q)}return all}
function distanceField(mask,w,h){const d=new Float32Array(mask.length);for(let i=0;i<d.length;i++)d[i]=mask[i]?Math.max(w,h)*2:0;
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){const i=y*w+x;if(!mask[i])continue;d[i]=Math.min(d[i],x?d[i-1]+1:1,y?d[i-w]+1:1,x&&y?d[i-w-1]+1.414:1,x<w-1&&y?d[i-w+1]+1.414:1e6)}
 for(let y=h-1;y>=0;y--)for(let x=w-1;x>=0;x--){const i=y*w+x;if(!mask[i])continue;d[i]=Math.min(d[i],x<w-1?d[i+1]+1:1,y<h-1?d[i+w]+1:1,x<w-1&&y<h-1?d[i+w+1]+1.414:1,x&&y<h-1?d[i+w-1]+1.414:1e6)}return d}
function flowField(lum,mask,w,h){const out=new Float32Array(w*h*3);for(let y=3;y<h-3;y++)for(let x=3;x<w-3;x++){const i=y*w+x;if(!mask[i])continue;let xx=0,xy=0,yy=0;for(let k=-2;k<=2;k++)for(let j=-2;j<=2;j++){const q=i+k*w+j,gx=lum[q+1]-lum[q-1],gy=lum[q+w]-lum[q-w];xx+=gx*gx;xy+=gx*gy;yy+=gy*gy}const angle=.5*Math.atan2(2*xy,xx-yy)+PI/2,coh=Math.hypot(xx-yy,2*xy)/Math.max(1,xx+yy);out[3*i]=Math.cos(2*angle);out[3*i+1]=Math.sin(2*angle);out[3*i+2]=coh}return out}
const newMesh=(mode)=>({positions:[],normals:[],uvs:[],projected:[],tangent:[],indices:[],groups:[],mode});
function vert(m,p,n,t,f=1){const i=m.positions.length/3;m.positions.push(...p);m.normals.push(...n);m.uvs.push(...uv(p[0],p[1]));m.projected.push(f);m.tangent.push(t[0],-t[1]);return i}
function finish(m){const normals=new Float32Array(m.positions.length);for(let i=0;i<m.indices.length;i+=3){const a=m.indices[i]*3,b=m.indices[i+1]*3,c=m.indices[i+2]*3,p=m.positions,v=cross([p[b]-p[a],p[b+1]-p[a+1],p[b+2]-p[a+2]],[p[c]-p[a],p[c+1]-p[a+1],p[c+2]-p[a+2]]);for(const j of [a,b,c])for(let t=0;t<3;t++)normals[j+t]+=v[t]}for(let i=0;i<normals.length;i+=3){const n=unit(Array.from(normals.slice(i,i+3)));for(let j=0;j<3;j++)normals[i+j]=n[j]}
 m.positions=new Float32Array(m.positions);m.normals=normals;m.uvs=new Float32Array(m.uvs);m.projected=new Float32Array(m.projected);m.tangent=new Float32Array(m.tangent);m.indices=new Uint32Array(m.indices);return m}
// Closed front/back mesh, each occupied cell contributes two faces and boundary walls.
// The depth is inferred from local mask width (not a known side view).
export function relief(a,params={},kind='fringe'){
 const p={...DEFAULTS,...params},g=Math.round(p.grid),w=a.width,h=a.height,m=newMesh('relief'),cell=new Uint8Array(g*g),ids=new Map();
 const maxD=a.distance.reduce((n,x)=>Math.max(n,x),1);const lumMean=median(Array.from(a.color));
 for(let y=0;y<g;y++)for(let x=0;x<g;x++)cell[y*g+x]=sample(a.mask,w,h,(x+.5)/g*w,(y+.5)/g*h);
 // Resolve diagonal cell saddles, where two independent walls would otherwise
 // share one non-manifold vertical edge. Preserve the higher-evidence bridge.
 for(let pass=0;pass<8;pass++){let changed=0;for(let y=0;y<g-1;y++)for(let x=0;x<g-1;x++){const i=y*g+x,ids=[i,i+1,i+g,i+g+1],q=ids.map(j=>cell[j]);if((q[0]&&q[3]&&!q[1]&&!q[2])||(q[1]&&q[2]&&!q[0]&&!q[3])){const candidates=ids.filter(j=>!cell[j]);const score=j=>sample(a.distance,w,h,(j%g+.5)/g*w,((j/g|0)+.5)/g*h);cell[score(candidates[0])>=score(candidates[1])?candidates[0]:candidates[1]]=1;changed++}}if(!changed)break;}

 function vtx(x,y,front){const key=(y*(g+1)+x)*2+front;if(ids.has(key))return ids.get(key);const u=x/g,v=y/g,xx=2*u-1,yy=1-2*v;
  const d=sample(a.distance,w,h,u*w,v*h)/maxD,l=sample(a.lum,w,h,u*w,v*h);const thick=.012+p.depth*Math.sqrt(clamp(d,0,1));
  const arch=kind==='fringe'?p.arch*Math.sqrt(Math.max(0,1-xx*xx))*(.75+.25*yy):kind==='bun'?p.arch*Math.max(0,1-xx*xx-yy*yy):0;
  const z=arch+(front?thick+p.grain*clamp((l-lumMean)/60,-.45,.45):-thick*.78);const j=vert(m,[xx,yy,z],[0,0,front?1:-1],[0,1],front);ids.set(key,j);return j}
 for(let y=0;y<g;y++)for(let x=0;x<g;x++)if(cell[y*g+x]){
  const f=[vtx(x,y,1),vtx(x+1,y,1),vtx(x+1,y+1,1),vtx(x,y+1,1)],b=[vtx(x,y,0),vtx(x+1,y,0),vtx(x+1,y+1,0),vtx(x,y+1,0)];
  m.indices.push(f[0],f[2],f[1],f[0],f[3],f[2],b[0],b[1],b[2],b[0],b[2],b[3]);
  const neighbors=[y?cell[(y-1)*g+x]:0,x<g-1?cell[y*g+x+1]:0,y<g-1?cell[(y+1)*g+x]:0,x?cell[y*g+x-1]:0];
  for(let k=0;k<4;k++)if(!neighbors[k]){const l=(k+1)%4;m.indices.push(f[k],f[l],b[l],f[k],b[l],b[k])}
 }
 m.groups.push({id:'closed-relief',start:0,count:m.indices.length});return finish(m)
}
function catmull(points,t){const n=points.length-1,u=clamp(t,0,1)*n,j=Math.min(n-1,Math.floor(u)),s=u-j,a=points[Math.max(0,j-1)],b=points[j],c=points[j+1],d=points[Math.min(n,j+2)];return b.map((v,k)=>.5*((2*v)+(-a[k]+c[k])*s+(2*a[k]-5*v+4*c[k]-d[k])*s*s+(-a[k]+3*v-3*c[k]+d[k])*s*s*s))}
function tube(m,centers,radii,p,group,flatten=.66){
 const start=m.indices.length,N=centers.length,K=Math.round(p.sides),base=m.positions.length/3;let prev=null;
 for(let i=0;i<N;i++){const q=centers[i],T=unit(sub(centers[Math.min(N-1,i+1)],centers[Math.max(0,i-1)]));let U=unit(cross([0,0,1],T));if(Math.hypot(...U)<.1)U=prev||[1,0,0];if(prev&&dot(U,prev)<0)U=mul(U,-1);prev=U;const V=unit(cross(T,U));const r=Math.max(.001,radii[i]);
  for(let k=0;k<K;k++){const a=k/K*TAU,n=add(mul(U,Math.cos(a)),mul(V,Math.sin(a)/flatten)),xyz=add(q,add(mul(U,r*Math.cos(a)),mul(V,r*flatten*Math.sin(a))));vert(m,xyz,unit(n),T,clamp(n[2]*2,0,1))}
 }
 for(let i=0;i<N-1;i++)for(let j=0;j<K;j++){const a=base+i*K+j,b=base+i*K+(j+1)%K,c=a+K,d=b+K;m.indices.push(a,b,d,a,d,c)}
 // Caps are solid, not open tubes. Use the start/end axes for texture fallback.
 const c0=vert(m,centers[0],[0,0,-1],[0,1],0),c1=vert(m,centers[N-1],[0,0,1],[0,1],0);
 for(let j=0;j<K;j++){m.indices.push(c0,base+(j+1)%K,base+j,c1,base+(N-1)*K+j,base+(N-1)*K+(j+1)%K)}
 m.groups.push({id:group,start,count:m.indices.length-start});
}
function axisFit(a){
 const {mask,width:w,height:h}=a,pts=[];let x=0,y=0,n=0;
 for(let i=0;i<mask.length;i+=2)if(mask[i]){const q=px((i%w+.5)/w,(Math.floor(i/w)+.5)/h);pts.push(q);x+=q[0];y+=q[1];n++}
 if(n<20)throw Error('原画マスクが空です');const c=[x/n,y/n];let xx=0,xy=0,yy=0;for(const q of pts){const dx=q[0]-c[0],dy=q[1]-c[1];xx+=dx*dx;xy+=dx*dy;yy+=dy*dy}const angle=.5*Math.atan2(2*xy,xx-yy);let T=[Math.cos(angle),Math.sin(angle)];if(T[1]<0)T=mul(T,-1);const U=[-T[1],T[0]],t=pts.map(q=>dot(sub(q,c),T));
 let lo=Infinity,hi=-Infinity;for(const v of t){lo=Math.min(lo,v);hi=Math.max(hi,v)}
 const bins=Array.from({length:64},()=>[Infinity,-Infinity]);for(let i=0;i<pts.length;i++){const j=clamp(Math.floor((t[i]-lo)/(hi-lo)*64),0,63),v=dot(sub(pts[i],c),U);bins[j][0]=Math.min(bins[j][0],v);bins[j][1]=Math.max(bins[j][1],v)}
 const widths=bins.map((q,i)=>q[1]>=q[0]?{mid:(q[0]+q[1])/2,width:(q[1]-q[0])/2}:{mid:0,width:.005});
 return {c,T,U,lo,hi,widths};
}
export function braid(a,params={}){
 const p={...DEFAULTS,...params},ax=axisFit(a),m=newMesh('braid'),N=Math.round(p.segments),{c,T,U,lo,hi,widths}=ax;
 const interp=(t,k)=>{const v=t*63,j=Math.min(62,Math.floor(v));return mix(widths[j][k],widths[j+1][k],v-j)};
 for(let strand=0;strand<3;strand++){const line=[],r=[];for(let i=0;i<N;i++){const t=i/(N-1),w=Math.max(.004,interp(t,'width')*p.width),mid=interp(t,'mid'),q=lo+(hi-lo)*t,theta=TAU*(p.turns*t+strand/3)+p.phase,offset=w*(.42*Math.cos(theta)+p.plait*.16*Math.cos(3*theta))*p.spread,depth=w*.45*Math.sin(theta)*(1-p.plait*.25*Math.cos(3*theta))*p.spread;const xy=add(c,add(mul(T,q),mul(U,mid+offset)));line.push([xy[0],xy[1],depth+p.arch*.15*Math.sin(PI*t)]);r.push(w*(.49+.04*Math.cos(theta*2))*(.65+.35*Math.sin(PI*t)**.25))}
  tube(m,line,r,p,'braid-strand-'+(strand+1),clamp(p.depth/.20,.35,1.15))}
 return finish(m)
}
// Reviewed image-space guide knots and independently modelled thick locks. These
// annotations specify only visible curves; hidden surfaces are hypotheses.
export const GUIDES={
 fringe:[
  [[.522,.11],[.405,.105],[.27,.19],[.17,.33],[.12,.48],[.115,.63],[.162,.74],[.206,.86],[.18,.970]],
  [[.515,.145],[.39,.15],[.26,.23],[.19,.37],[.165,.51],[.17,.61],[.216,.72],[.255,.75]],
  [[.515,.17],[.42,.20],[.35,.27],[.28,.37],[.245,.48],[.225,.53]],
  [[.517,.19],[.453,.25],[.40,.34],[.368,.41],[.38,.46],[.412,.51]],
  [[.526,.20],[.488,.27],[.455,.36],[.45,.41],[.47,.46],[.511,.495]],
  [[.54,.115],[.63,.12],[.75,.18],[.84,.30],[.90,.45],[.92,.58],[.87,.73],[.83,.86],[.86,.96]],
  [[.54,.15],[.64,.16],[.76,.25],[.83,.37],[.86,.49],[.86,.62],[.82,.70],[.78,.75]],
  [[.54,.18],[.61,.22],[.68,.31],[.75,.38],[.80,.46],[.82,.52]],
  [[.54,.20],[.60,.27],[.63,.34],[.68,.41],[.73,.47]],
  [[.48,.10],[.37,.11],[.28,.155],[.20,.24],[.145,.36],[.10,.48],[.095,.59]],
  [[.55,.10],[.65,.115],[.75,.16],[.83,.26],[.89,.38],[.925,.5],[.94,.61]],
  [[.17,.54],[.15,.66],[.175,.77],[.215,.86],[.18,.976]],
  [[.88,.55],[.89,.67],[.855,.79],[.82,.88],[.867,.97]]
 ],
 bun:[
  [[.49,.09],[.37,.12],[.27,.22],[.23,.37],[.31,.44],[.49,.32]],
  [[.53,.08],[.66,.13],[.77,.24],[.80,.37],[.70,.44],[.51,.32]],
  [[.47,.23],[.35,.31],[.32,.44],[.37,.54],[.51,.595]],
  [[.52,.22],[.66,.31],[.69,.44],[.64,.55],[.51,.60]],
  [[.49,.28],[.48,.40],[.50,.51],[.53,.60]],
  [[.40,.26],[.29,.34],[.30,.47],[.39,.57],[.50,.61]],
  [[.61,.27],[.72,.35],[.72,.48],[.63,.57],[.51,.61]],
  [[.14,.43],[.20,.52],[.33,.60],[.49,.62],[.67,.58],[.84,.48]],
  [[.86,.38],[.88,.53],[.76,.66],[.59,.70],[.40,.65],[.20,.57]],
  [[.16,.51],[.15,.64],[.27,.73],[.46,.76],[.66,.72],[.83,.59]],
  [[.85,.59],[.83,.71],[.70,.78],[.51,.82],[.32,.82],[.22,.72]],
  [[.31,.74],[.41,.85],[.55,.88],[.67,.82],[.74,.73]],
  [[.33,.19],[.40,.12],[.48,.12],[.57,.17],[.64,.25],[.65,.31]],
  [[.66,.15],[.57,.10],[.48,.12],[.42,.18],[.38,.24],[.45,.29]],
  [[.29,.27],[.28,.18],[.40,.115],[.50,.16],[.55,.26]],
  [[.70,.26],[.72,.19],[.61,.12],[.51,.14],[.46,.24]]
 ]
};
function snapGuide(a,q,maxShift){
 const w=a.width,h=a.height,cx=q[0]*w,cy=q[1]*h,r=Math.max(1,Math.floor(maxShift*w)),step=Math.max(1,Math.floor(r/8));let best=q,bestScore=-Infinity;
 for(let y=Math.max(0,Math.floor(cy-r));y<=Math.min(h-1,Math.ceil(cy+r));y+=step)for(let x=Math.max(0,Math.floor(cx-r));x<=Math.min(w-1,Math.ceil(cx+r));x+=step){const d=Math.hypot(x-cx,y-cy);if(d>r||!a.mask[y*w+x])continue;const score=Math.min(a.distance[y*w+x],r*1.5)-d*.68;if(score>bestScore){bestScore=score;best=[(x+.5)/w,(y+.5)/h]}}
 return best
}
function addResidualLocks(m,a,p,kind){if(!p.repair)return;
 const N=128,r=raster(m,a,N),missing=new Uint8Array(N*N);let sourceN=0;
 for(let i=0;i<missing.length;i++){const u=(i%N+.5)/N,v=(Math.floor(i/N)+.5)/N;const fg=sample(a.mask,a.width,a.height,u*a.width,v*a.height);sourceN+=fg;if(fg&&!r.mask[i])missing[i]=1}
 const groups=components(missing,N,N).sort((x,y)=>y.length-x.length).filter(x=>x.length>Math.max(12,sourceN*.0025)).slice(0,p.repair);
 for(let g=0;g<groups.length;g++){const pts=groups[g].map(i=>px((i%N+.5)/N,(Math.floor(i/N)+.5)/N)),c=[sum(pts.map(q=>q[0]))/pts.length,sum(pts.map(q=>q[1]))/pts.length];let xx=0,xy=0,yy=0;for(const q of pts){const d=sub(q,c);xx+=d[0]*d[0];xy+=d[0]*d[1];yy+=d[1]*d[1]}const a0=.5*Math.atan2(2*xy,xx-yy),T=[Math.cos(a0),Math.sin(a0)],U=[-T[1],T[0]],ts=pts.map(q=>dot(sub(q,c),T)),lo=Math.min(...ts),hi=Math.max(...ts);if(hi-lo<.075)continue;
  const line=[],radii=[],n=28;
  for(let j=0;j<n;j++){const t=j/(n-1),v=mix(lo,hi,t),strip=pts.filter((q,k)=>Math.abs(ts[k]-v)<(hi-lo)/n*1.7+.012).map(q=>dot(sub(q,c),U));if(!strip.length)strip.push(0);const low=Math.min(...strip),high=Math.max(...strip),q=add(c,add(mul(T,v),mul(U,(low+high)*.5)));const cap=kind==='fringe'?.082:.13,r0=clamp((high-low)*.5+.006,.006,cap)*(.55+.45*Math.sin(PI*t)**.25);line.push([q[0],q[1],p.arch*Math.max(0,1-q[0]*q[0])+p.depth*.28]);radii.push(r0)}
  tube(m,line,radii,p,'residual-lock-'+(g+1),.52)
 }
}
export function locks(a,params={},kind='fringe'){
 const p={...DEFAULTS,...params},m=newMesh('locks'),paths=GUIDES[kind];if(!paths)throw Error('unsupported lock type');const N=Math.round(p.segments),w=a.width,h=a.height;
 for(let j=0;j<paths.length;j++){const guide=paths[j],line=[],radius=[],points=[];
  for(let i=0;i<N;i++){const t=i/(N-1),q=catmull(guide,t);points.push(p.snap?snapGuide(a,q,p.snap):q)}
  for(let i=0;i<N;i++){const t=i/(N-1),q=points[i].map((x,k)=>(points[Math.max(0,i-1)][k]+2*x+points[Math.min(N-1,i+1)][k])/4),v=px(q[0],q[1]),d=sample(a.distance,w,h,q[0]*w,q[1]*h)*2/w;
   const cap=kind==='fringe'?(j===0||j===5?.098:.078):.16;const taper=kind==='fringe'?clamp((1-t)*12,.08,1):clamp(.30+Math.sin(PI*t)*3,.30,1),r=clamp(d*.83,.0025,cap)*p.width*taper;
   const z=kind==='fringe'?p.arch*Math.sqrt(Math.max(0,1-v[0]*v[0]))*(.8+.2*v[1]) + p.depth*(.25+.085*(j%5))*Math.sin(PI*t):p.arch*(1-v[0]*v[0]-v[1]*v[1])+p.depth*(j===4?.9:j<7?.63:.36)+.035*Math.sin(PI*t);
   line.push([v[0],v[1],z]);radius.push(r)}
  tube(m,line,radius,p,kind+'-lock-'+(j+1),clamp(.4+p.depth*1.2,.32,.9))}
 addResidualLocks(m,a,p,kind);return finish(m)
}
export function build(a,kind,mode,p){if(mode==='relief')return relief(a,p,kind);if(mode==='braid'&&kind==='braid')return braid(a,p);if(mode==='locks')return locks(a,p,kind);throw Error('unsupported geometry')}
export function meshInfo(mesh){const p=mesh.positions;let min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];for(let i=0;i<p.length;i++) {min[i%3]=Math.min(min[i%3],p[i]);max[i%3]=Math.max(max[i%3],p[i])}return {vertices:p.length/3,triangles:mesh.indices.length/3,groups:mesh.groups.length,depth:max[2]-min[2],mode:mesh.mode}}
export function meshCheck(mesh){
 const edges=new Map(),positions=mesh.positions,idx=mesh.indices;let degenerate=0,finite=true;
 for(const x of positions)if(!Number.isFinite(x))finite=false;
 for(let i=0;i<idx.length;i+=3){const abc=[idx[i],idx[i+1],idx[i+2]],p=abc.map(k=>Array.from(positions.slice(k*3,k*3+3)));if(Math.hypot(...cross(sub(p[1],p[0]),sub(p[2],p[0])))<1e-10)degenerate++;for(let j=0;j<3;j++){const a=abc[j],b=abc[(j+1)%3],key=Math.min(a,b)+':'+Math.max(a,b);edges.set(key,(edges.get(key)||0)+1)}}
 let openEdges=0,nonmanifoldEdges=0;for(const count of edges.values()){if(count===1)openEdges++;if(count>2)nonmanifoldEdges++}
 return {finite,openEdges,nonmanifoldEdges,degenerateTriangles:degenerate,closedByEdges:openEdges===0&&nonmanifoldEdges===0,intersectionsVerified:false}
}
export function raster(mesh,source,N=256,material='projection'){
 const {positions:p,indices:idx,uvs:uvs,tangent:tan,projected:pr,normals:norm}=mesh,n=N*N,mask=new Uint8Array(n),depth=new Float32Array(n),rgba=new Uint8ClampedArray(n*4),flow=new Float32Array(n*2);depth.fill(-Infinity);
 const x=new Float32Array(p.length/3),y=new Float32Array(x.length);for(let i=0;i<x.length;i++){x[i]=(p[3*i]+1)*.5*N;y[i]=(1-p[3*i+1])*.5*N}
 for(let j=0;j<idx.length;j+=3){const a=idx[j],b=idx[j+1],c=idx[j+2],ax=x[a],ay=y[a],bx=x[b],by=y[b],cx=x[c],cy=y[c],den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy);if(Math.abs(den)<1e-9)continue;
  const x0=clamp(Math.floor(Math.min(ax,bx,cx)),0,N-1),x1=clamp(Math.ceil(Math.max(ax,bx,cx)),0,N-1),y0=clamp(Math.floor(Math.min(ay,by,cy)),0,N-1),y1=clamp(Math.ceil(Math.max(ay,by,cy)),0,N-1);
  for(let yy=y0;yy<=y1;yy++)for(let xx=x0;xx<=x1;xx++){const X=xx+.5,Y=yy+.5,u=((by-cy)*(X-cx)+(cx-bx)*(Y-cy))/den,v=((cy-ay)*(X-cx)+(ax-cx)*(Y-cy))/den,w=1-u-v;if(u<-.0001||v<-.0001||w<-.0001)continue;const z=p[a*3+2]*u+p[b*3+2]*v+p[c*3+2]*w,i=yy*N+xx;if(z<depth[i])continue;depth[i]=z;mask[i]=1;
   const tx=uvs[2*a]*u+uvs[2*b]*v+uvs[2*c]*w,ty=uvs[2*a+1]*u+uvs[2*b+1]*v+uvs[2*c+1]*w,sx=clamp(Math.floor(tx*source.width),0,source.width-1),sy=clamp(Math.floor(ty*source.height),0,source.height-1),k=(sy*source.width+sx),q=k*4,proj=pr[a]*u+pr[b]*v+pr[c]*w;
   const light=.70+.30*Math.max(0,norm[a*3+2]*u+norm[b*3+2]*v+norm[c*3+2]*w);for(let zc=0;zc<3;zc++)rgba[i*4+zc]=material==='projection'&&proj>.1&&source.mask[k]?source.data[q+zc]:source.color[zc]*light;rgba[i*4+3]=255;flow[2*i]=tan[2*a]*u+tan[2*b]*v+tan[2*c]*w;flow[2*i+1]=tan[2*a+1]*u+tan[2*b+1]*v+tan[2*c+1]*w;
  }
 }return {width:N,height:N,mask,rgba,flow}
}
function boundary(mask,N){const b=new Uint8Array(mask.length);for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=y*N+x;if(mask[i]&&(x===0||y===0||x===N-1||y===N-1||!mask[i-1]||!mask[i+1]||!mask[i-N]||!mask[i+N]))b[i]=1}return b}
function closeTo(b,N,x,y,tol){for(let j=-tol;j<=tol;j++)for(let k=-tol;k<=tol;k++)if(x+k>=0&&x+k<N&&y+j>=0&&y+j<N&&b[(y+j)*N+x+k])return 1;return 0}
export function quality(mesh,source,render){
 const N=render.width,ref=new Uint8Array(N*N),refRGBA=new Uint8ClampedArray(N*N*4);let both=0,union=0,err=0,count=0,flowSum=0,fw=0,sx=0,sy=0,sxx=0,syy=0,sxy=0;
 let refEdges=0,modelEdges=0,refHit=0,modelHit=0,profileI=0,profileU=0;const rw=new Uint32Array(N),mw=new Uint32Array(N);
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=y*N+x,xx=clamp(Math.floor((x+.5)*source.width/N),0,source.width-1),yy=clamp(Math.floor((y+.5)*source.height/N),0,source.height-1),j=yy*source.width+xx,k=j*4,a=source.mask[j],b=render.mask[i];ref[i]=a;refRGBA.set(source.data.slice(k,k+4),i*4);if(a)rw[y]++;if(b)mw[y]++;if(a||b)union++;if(a&&b){both++;count++;const R=render.rgba,q=i*4;err+=Math.abs(R[q]-source.data[k])+Math.abs(R[q+1]-source.data[k+1])+Math.abs(R[q+2]-source.data[k+2]);const X=source.lum[j]/255,Y=(.2126*R[q]+.7152*R[q+1]+.0722*R[q+2])/255;sx+=X;sy+=Y;sxx+=X*X;syy+=Y*Y;sxy+=X*Y;
   if(mesh.mode!=='relief'&&render.flow){const dx=render.flow[2*i],dy=render.flow[2*i+1],m=dx*dx+dy*dy,coh=source.flow[3*j+2];if(m>.0001&&coh>.2){flowSum+=coh*(.5+.5*((dx*dx-dy*dy)/m*source.flow[3*j]+2*dx*dy/m*source.flow[3*j+1]));fw+=coh}}}}
 const rb=boundary(ref,N),mb=boundary(render.mask,N),tol=Math.max(1,Math.round(N/256*2));for(let i=0;i<rb.length;i++){if(rb[i]){refEdges++;refHit+=closeTo(mb,N,i%N,(i/N)|0,tol)}if(mb[i]){modelEdges++;modelHit+=closeTo(rb,N,i%N,(i/N)|0,tol)}}for(let i=0;i<N;i++){profileI+=Math.min(rw[i],mw[i]);profileU+=Math.max(rw[i],mw[i])}
 const R=refEdges?refHit/refEdges:0,P=modelEdges?modelHit/modelEdges:0,I=union?both/union:0,B=R+P?2*R*P/(R+P):0,W=profileU?profileI/profileU:0,F=fw?flowSum/fw:null,C=count?1-err/(count*3*255):0;
 const mx=sx/Math.max(count,1),my=sy/Math.max(count,1),vx=sxx/Math.max(count,1)-mx*mx,vy=syy/Math.max(count,1)-my*my,cov=sxy/Math.max(count,1)-mx*my,ssim=clamp(((2*mx*my+.0001)*(2*cov+.0009))/Math.max(1e-8,(mx*mx+my*my+.0001)*(vx+vy+.0009)),0,1);
 // No arbitrary points for unavailable evidence. Texture uses supplied image; separate from geometry.
 const weights=F===null?[[I,.5],[B,.25],[W,.25]]:[[I,.40],[B,.2],[W,.15],[F,.25]];
 const score=weights.reduce((s,[v,w])=>s+v*w,0);
 return {geometry2D:score,silhouette:I,boundary:B,width:W,flow:F,projectedColor:C,projectedLuminance:ssim,textureIndependent:null,unseen3D:null,assemblyFit:null,overall:null,over:union-both,refPixels:sum(ref),coverage:{observedViews:1,requiredViews:4},referenceMask:ref,referenceRGBA:refRGBA}
}
export function candidateList(kind,mode,params={}){
 const p={...DEFAULTS,...params},out=[p];
 if(mode==='relief'){for(const grid of [96,144,208,256,320])out.push({...p,grid});return out}
 if(mode==='braid'){
  for(const width of [.92,1.04,1.13,1.22])out.push({...p,width});
  for(const turns of [3.5,4,4.5,5,5.5,6])for(const spread of [.72,1.05])out.push({...p,turns,spread});
  for(const phase of [0,PI/3,2*PI/3,PI])out.push({...p,phase});for(const plait of [.35,.7,1.0])out.push({...p,plait});
 }else{
  for(const width of [.95,1.15,1.35,1.55,1.75])out.push({...p,width});
  for(const snap of [.015,.035,.055])for(const repair of [0,2,4])out.push({...p,snap,repair});
  for(const depth of [.09,.22,.32])for(const width of [1.15,1.45])out.push({...p,depth,width});
 }return out.slice(0,24)
}
export function evaluate(a,kind,mode,p,N=256){const m=build(a,kind,mode,p),r=raster(m,a,N),q=quality(m,a,r);return {params:p,mesh:m,render:r,metrics:q}}
