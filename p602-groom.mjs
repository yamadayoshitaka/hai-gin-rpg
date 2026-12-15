// P602: four independent groom regions; original roots never move.
export const PARTS=['fringe','antenna','side','rear'];
export const DEFAULTS={fringe:{length:.37,type:'straight',width:1,color:'#d2d5df',tip:'#e7e9f0',visible:true},antenna:{length:.93,type:'straight',width:.85,color:'#d2d5df',tip:'#e7e9f0',visible:true},side:{length:1.35,type:'straight',width:1,color:'#d2d5df',tip:'#e7e9f0',visible:true},rear:{length:1.65,type:'straight',width:1,color:'#d2d5df',tip:'#e7e9f0',visible:true}};
const TAU=2*Math.PI,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t,wrap=a=>((a%TAU)+TAU)%TAU,delta=(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a)),smooth=t=>t*t*(3-2*t),unit=(x,y,z)=>{const d=Math.hypot(x,y,z)||1;return [x/d,y/d,z/d]},hash=(i)=>{let v=Math.imul(i+1,0x9e3779b1);v^=v>>>16;v=Math.imul(v,0x85ebca6b);return ((v^(v>>>13))>>>0)/4294967296};
export function parseGroom(meta,buffer){if(meta.revision!=='P602'||buffer.byteLength!==Object.values(meta.layout).reduce((n,r)=>Math.max(n,(r.offset+r.length)*4),0))throw Error('Invalid groom package');const d={meta};for(const [k,r] of Object.entries(meta.layout))d[k]=new Float32Array(buffer,r.offset*4,r.length);return d}
function sample(d,a,r){const A=d.meta.azimuth_count,R=d.meta.rings;const u=wrap(a)*A/TAU,k=Math.floor(u),t=u-k,l=(k+1)%A,v=clamp(r,0,1)*R,j=Math.floor(v),w=v-j;const i=(j,k)=>j===0?0:1+(j-1)*A+k;const ids=[i(j,k),i(j,l),i(Math.min(R,j+1),k),i(Math.min(R,j+1),l)];const read=arr=>[0,1,2].map(c=>mix(mix(arr[ids[0]*3+c],arr[ids[1]*3+c],t),mix(arr[ids[2]*3+c],arr[ids[3]*3+c],t),w));return [read(d.surface),unit(...read(d.normals))]}
function clearance(d,a,y){const m=d.meta,A=m.envelope_azimuth,N=m.layout.envelope.shape[1];if(y<m.envelope_y_min||y>m.envelope_y_max)return 0;const u=wrap(a)*A/TAU,k=Math.floor(u),t=u-k,v=clamp((y-m.envelope_y_min)/(m.envelope_y_max-m.envelope_y_min)*(N-1),0,N-1),j=Math.floor(v),w=v-j,l=Math.min(N-1,j+1);return mix(mix(d.envelope[k*N+j],d.envelope[k*N+l],w),mix(d.envelope[(k+1)*N+j],d.envelope[(k+1)*N+l],w),t)}
function region(d,x,a,r){const deg=Math.abs(a)*180/Math.PI,side=a<0?0:1,front=d.meta.ear_angles[side][0];if(deg<52&&Math.abs(x-d.meta.center[0])<d.meta.width*.44)return 'fringe';if(r>.72&&deg>=52&&deg<front+1)return 'antenna';if(deg<128)return 'side';return 'rear'}
const color=s=>{const a=parseInt(s.slice(1),16);return [a>>16&255,a>>8&255,a&255].map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4})};
export function buildGroom(d,settings,parting=0,count=12000,lines=false){
 const m=d.meta,H=m.head_height,[cx,top,cz]=m.center,S=lines?19:15,groups={};for(const id of PARTS)groups[id]={position:[],color:[],uv:[],index:[],count:0,crown:0};
 count=Math.min(count,m.strand_count);
 const cfg={};for(const id of PARTS){const s=settings[id]||DEFAULTS[id];cfg[id]={...s,rootColor:color(s.color),tipColor:color(s.tip)}}
 for(let i=0;i<count;i++){
  const o=i*5,x=d.roots[o],y=d.roots[o+1],z=d.roots[o+2],a=d.roots[o+3],r=clamp(d.roots[o+4],0,1);
  const id=region(d,x,a,r),g=groups[id],s=cfg[id],random=hash(i),crown=r<.61;g.count++;if(crown)g.crown++;
  const px=cx+clamp(parting,-.75,.75)*m.width*.30,sd=x>=px?1:-1;
  // Crown flows away from selected parting towards the exterior layer.
  // A narrow smooth transition prevents a bald slot or an overlapping hard seam.
  const strength=crown?smooth(clamp((.67-r)/.67,0,1)):0;
  let dest=a;
  if(id==='side'||id==='rear'){const target=sd*(id==='rear'?2.57:1.53);dest=a+delta(a,target)*strength*.80}
  if(id==='fringe')dest=a+clamp(parting,-.75,.75)*.25*strength;
  const edge=sample(d,dest,1)[0],edgeY=edge[1],endY=Math.min(edgeY-.028*H,top-clamp(s.length,.18,2.5)*H+(random-.5)*H*(id==='fringe'?.006:.045));
  const headSteps=Math.max(3,Math.min(S-4,Math.round((S-1)*(.27+.29*(1-r))))),points=[],radii=[];
  const layer=H*(.014+.045*strength+.012*random+(id==='fringe'?.009:0));
  const curl=s.type==='curly'?.044:s.type==='wavy'?.025:s.type==='coarse'?.008:0;
  const cycles=s.type==='curly'?4.4:s.type==='wavy'?2.1:1.3;
  // Follow the scalp continuously over the crown; only descend after the
  // actual base edge. This avoids radial vertical hairs exposing the crown.
  for(let j=0;j<S;j++){
   let p;
   if(j===0)p=[x,y,z];
   else if(j<=headSteps){const u=j/headSteps,rr=mix(r,1,u),aa=a+delta(a,dest)*smooth(u);const [q,n]=sample(d,aa,rr);const lift=mix(.003*H,layer,smooth(u));p=q.map((v,k)=>v+n[k]*lift);if(j===1){const w=.55;p=p.map((v,k)=>mix([x,y,z][k],v,w))}}
   else{const u=(j-headSteps)/(S-1-headSteps),yy=mix(edgeY,endY,u);const wav=H*curl*Math.sin(TAU*cycles*u+random*TAU)*Math.sin(Math.PI*u*.91);const aa=dest+wav/(m.width*.45);const minR=clearance(d,aa,yy);const baseR=Math.hypot(edge[0]-cx,edge[2]-cz)+layer;const rad=Math.max(baseR,minR+layer)+Math.max(0,H*curl*Math.cos(TAU*cycles*u+random*TAU))*u; p=[cx+Math.sin(aa)*rad,yy,cz+Math.cos(aa)*rad]}
   points.push(p);
  }
  const base=g.position.length/3,shade=.68+.32*random,coarse=s.type==='coarse'?1.45:s.type==='fine'?.72:1,ww=H*.0037*clamp(s.width,.45,2)*coarse*(.8+.35*random);
  for(let j=0;j<S;j++){const p=points[j],t=j/(S-1),c=s.rootColor.map((v,k)=>mix(v,s.tipColor[k],t)*shade*(.70+.30*Math.sin(Math.min(t*2,1)*Math.PI/2)));
   if(lines){g.position.push(...p);g.color.push(...c);if(j)g.index.push(base+j-1,base+j);continue}
   const before=points[Math.max(0,j-1)],after=points[Math.min(S-1,j+1)],T=unit(...after.map((v,k)=>v-before[k]));const normal=unit(p[0]-cx,Math.max(0,p[1]-(top-H*.30)),p[2]-cz);
   let B=unit(T[1]*normal[2]-T[2]*normal[1],T[2]*normal[0]-T[0]*normal[2],T[0]*normal[1]-T[1]*normal[0]);if(Math.hypot(...B)<.1)B=[Math.cos(dest),0,-Math.sin(dest)];
   const width=ww*(.70+.30*Math.sin(Math.PI*t))*(id==='fringe'?1-.15*t:1-.84*t**4);
   for(const k of [-1,1]){g.position.push(p[0]+k*B[0]*width,p[1]+k*B[1]*width,p[2]+k*B[2]*width);g.color.push(...c);g.uv.push(k<0?0:1,t)}
   if(j){const b=base+j*2;g.index.push(b-2,b-1,b,b-1,b+1,b)}
  }
 }
 for(const g of Object.values(groups)){g.position=new Float32Array(g.position);g.color=new Float32Array(g.color);g.uv=new Float32Array(g.uv);g.index=new Uint32Array(g.index)}
 return groups;
}
