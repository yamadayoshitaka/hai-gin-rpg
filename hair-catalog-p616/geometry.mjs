// P616 normalized head-space shared hair geometry, no character-specific baked color.
const TAU=2*Math.PI,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,k)=>a.map(v=>v*k),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>mul(a,1/Math.max(1e-8,Math.hypot(...a)));
const lerp=(a,b,t)=>a+(b-a)*t;
export const ROLES={base:'頭頂・生え際',fringe:'前髪',side_left:'左サイド',side_right:'右サイド',rear_base:'後ろ髪',nape:'うなじ',braid:'編み込み',bun:'結髪・お団子',clasp:'留め具',ribbon:'リボン'};
export const SLOTS=Object.keys(ROLES);
export const TEMPLATES=[
 ['base-short','base','頭頂・短髪'],['base-long','base','頭頂・後ろ流し'],['base-part','base','分け目あり頭頂'],
 ['fringe-centre','fringe','センター分け'],['fringe-middle','fringe','中央垂れ＋左右流し'],['fringe-left','fringe','左流し'],['fringe-right','fringe','右流し'],['fringe-blunt','fringe','ぱっつん'],['fringe-short','fringe','短い立ち上げ'],['fringe-spike','fringe','シャギー・スパイク'],['fringe-wave','fringe','波打ち前髪'],
 ['side-short-l','side_left','左・短いもみあげ'],['side-short-r','side_right','右・短いもみあげ'],['side-long-l','side_left','左・長い触覚'],['side-long-r','side_right','右・長い触覚'],['side-wave-l','side_left','左・S字'],['side-wave-r','side_right','右・S字'],
 ['rear-short','rear_base','短い後頭部'],['rear-bob','rear_base','ボブ'],['rear-long','rear_base','長髪・直毛'],['rear-wave','rear_base','長髪・波状'],['rear-up','rear_base','結髪用の後ろ流し'],['rear-half','rear_base','ハーフアップ'],
 ['nape-short','nape','短いうなじ'],['nape-long','nape','長いうなじ'],
 ['braid-left','braid','側頭編み込み・左'],['braid-right','braid','側頭編み込み・右'],['braid-hanging','braid','垂れる三つ編み'],
 ['bun-round','bun','丸いお団子'],['bun-loop','bun','折り返し結髪'],
 ['clasp-gold','clasp','金属留め具'],['ribbon-bow','ribbon','蝶結びリボン'],['ribbon-tail','ribbon','垂れリボン']
].map(([id,role,name])=>({id,role,name,kind:'shared-template',review:'procedural-draft'}));
export const TEMPLATE_MAP=Object.fromEntries(TEMPLATES.map(t=>[t.id,t]));
function cat(a,t){const n=a.length-1,u=clamp(t,0,1)*n,j=Math.min(n-1,Math.floor(u)),s=u-j,A=a[Math.max(0,j-1)],B=a[j],C=a[j+1],D=a[Math.min(n,j+2)];return B.map((b,k)=>.5*(2*b+(-A[k]+C[k])*s+(2*A[k]-5*b+4*C[k]-D[k])*s*s+(-A[k]+3*b-3*C[k]+D[k])*s*s*s))}
function mesh(){return {positions:[],indices:[],normals:[],tone:[],uvs:[],groups:[]}}
function vertex(m,p,n,t=1,uv=[.5,.5]){let i=m.positions.length/3;m.positions.push(...p);m.normals.push(...n);m.tone.push(t);m.uvs.push(...uv);return i}
function curve(m,points,radius=.08,flatten=.7,taper=.8,segments=28,sides=12,ridges=true){const start=m.indices.length,N=segments,K=ridges?Math.max(20,sides):sides,base=m.positions.length/3;let previous;
 for(let i=0;i<N;i++){const t=i/(N-1),P=cat(points,t),T=unit(sub(cat(points,Math.min(1,t+.005)),cat(points,Math.max(0,t-.005))));let U=unit(cross([0,0,1],T));if(Math.hypot(...U)<.1)U=previous||[1,0,0];if(previous&&U.reduce((s,v,k)=>s+v*previous[k],0)<0)U=mul(U,-1);previous=U;const V=unit(cross(T,U)),r=radius*(1-taper*Math.pow(t,2.5))*(.65+.35*Math.sin(Math.PI*t)**.45);
  for(let k=0;k<K;k++){const a=k/K*TAU,g=ridges?1+.035*Math.cos(a*5+t*2)+.018*Math.cos(a*9-t*3):1;const N=unit(add(mul(U,Math.cos(a)),mul(V,Math.sin(a)/flatten)));vertex(m,add(P,add(mul(U,r*g*Math.cos(a)),mul(V,r*g*flatten*Math.sin(a)))),N,ridges?.91+.09*Math.cos(a*5+t*.7)**2:1,[k/K,t])}}
 for(let i=0;i<N-1;i++)for(let j=0;j<K;j++){const a=base+i*K+j,b=base+i*K+(j+1)%K,c=a+K,d=b+K;m.indices.push(a,b,c,b,d,c)}
 const v0=vertex(m,points[0],unit(sub(points[0],points[1]))),v1=vertex(m,points.at(-1),unit(sub(points.at(-1),points.at(-2))));for(let j=0;j<K;j++)m.indices.push(v0,base+j,base+(j+1)%K,v1,base+(N-1)*K+(j+1)%K,base+(N-1)*K+j);
 m.groups.push({start,count:m.indices.length-start})
}
function ellipsoid(m,c,r,lat=22,lon=40,tones=false){const start=m.indices.length,b=m.positions.length/3,top=vertex(m,add(c,[0,r[1],0]),[0,1,0]);for(let y=1;y<lat;y++)for(let x=0;x<lon;x++){let a=y/lat*Math.PI,t=x/lon*TAU,n=[Math.sin(a)*Math.cos(t),Math.cos(a),Math.sin(a)*Math.sin(t)],p=n.map((v,i)=>v*r[i]+c[i]);vertex(m,p,unit(n.map((v,i)=>v/r[i])),tones?.83+.17*Math.cos(t*19+a*2)**2:1)}let end=vertex(m,add(c,[0,-r[1],0]),[0,-1,0]);for(let j=0;j<lon;j++){const q=(j+1)%lon;m.indices.push(top,b+1+q,b+1+j);for(let y=0;y<lat-2;y++){let a=b+1+y*lon+j,c=b+1+y*lon+q;m.indices.push(a,c,a+lon,c,c+lon,a+lon)}m.indices.push(end,b+1+(lat-2)*lon+j,b+1+(lat-2)*lon+q)}m.groups.push({start,count:m.indices.length-start})}
function finish(m){return {positions:new Float32Array(m.positions),normals:new Float32Array(m.normals),indices:new Uint32Array(m.indices),tone:new Float32Array(m.tone),uvs:new Float32Array(m.uvs),groups:m.groups}}
export function headMesh(){let m=mesh();ellipsoid(m,[0,0,0],[.56,.79,.54]);ellipsoid(m,[0,-.73,-.04],[.25,.45,.25],12,24);return finish(m)}
function braided(m,path,r=.105,turns=4.2){for(let s=0;s<3;s++){let p=[];for(let i=0;i<43;i++){let t=i/42,C=cat(path,t),T=unit(sub(cat(path,Math.min(1,t+.01)),cat(path,Math.max(0,t-.01)))),U=unit(cross([0,0,1],T));if(Math.hypot(...U)<.01)U=[1,0,0];let V=unit(cross(T,U)),a=TAU*(t*turns+s/3);p.push(add(C,add(mul(U,r*.53*Math.cos(a)),mul(V,r*.42*Math.sin(a)))))}curve(m,p,r*.55,.83,.42,64,12)}}
export function templateMesh(id){const q=TEMPLATE_MAP[id];if(!q)throw Error('unknown template '+id);const m=mesh(),role=q.role;
 if(role==='base'){// Layered locks follow the crown instead of covering the face with a sphere.
  const back=id==='base-long',part=id==='base-part';for(let j=0;j<26;j++){let a=TAU*j/26,x=Math.sin(a),z=Math.cos(a),front=z>0,root=[part?.075*Math.sign(x):0,.79,-.02],tip=[x*.57,front?.22-.06*Math.abs(x):-.35,z*.53];curve(m,[root,[x*.24,.81,z*.24],[x*.48,.61,z*.43],tip],.105+(back?.012:0),.56,.15,24,10)}
 }else if(role==='fringe'){
 let style=id.slice(7);for(let j=0;j<10;j++){let u=j/9*2-1,s=u<0?-1:1,x=u*.51,ytip=.18+Math.abs(u)*.15,xt=x;
  if(style==='centre'){xt=s*(.40+.18*Math.abs(u));ytip=.1+.06*Math.abs(u)}
  if(style==='middle'){xt=x*.85;ytip=.02+.24*Math.abs(u)}
  if(style==='left'||style==='right'){let d=style==='left'?-1:1;xt=clamp(x*.52+d*.32,-.6,.6);ytip=.04+.36*(1-Math.abs(u))+.14*u*d}
  if(style==='blunt'){ytip=.08+.04*Math.abs(u)}
  if(style==='short'||style==='spike'){ytip=.35+.17*Math.abs(u)+(style==='spike'?Math.sin(j*3)*.09:0);xt+=style==='spike'?Math.sin(j*2)*.08:0}
  if(style==='wave'){ytip=.05+.16*Math.abs(u);xt=x+Math.sin(j)*.06}
  curve(m,[[x*.35,.77,.25],[x*.66,.66,.51],[x*.93+.07*Math.sin(j),.44,.61],[xt,ytip,.58]],.079+(j%3)*.008,.52,style==='blunt'?.40:.86,30,12)
 }
 }else if(role.startsWith('side_')){const s=role==='side_left'?-1:1,long=id.includes('long')||id.includes('wave'),wave=id.includes('wave');for(let j=0;j<(long?4:3);j++){const d=(j-1.5)*.05;curve(m,[[s*.40,.55,.32+d],[s*(.57+d),.25,.31],[s*(.56+d),-.18,long?.35:.18],[s*(.48+d)+(wave?s*.09:0),long?-.85:-.32,.30+d],[s*(.47+d),long?-1.23:-.40,.24+d]],long?.061:.076,.64,.91,32,12)}
 }else if(role==='rear_base'){const lng=id.includes('long')||id.includes('wave'),bob=id.includes('bob'),up=id.includes('up')&&!id.includes('half'),half=id.includes('half'),wave=id.includes('wave');
 for(let j=0;j<16;j++){const a=Math.PI*.95+(j/15-.5)*Math.PI*.95,x=Math.sin(a),z=Math.cos(a),tipY=up?.06:lng?-1.39:bob?-.64:half?-1.05:-.42;let tipX=up?x*.20:x*.55;curve(m,[[x*.16,.72,z*.15],[x*.49,.40,z*.47],[x*.56,-.18,z*.52],[tipX+(wave?.08*Math.sin(j):0),tipY*.65,z*.63],[tipX,tipY,z*(up?.56:.61)]],.103,.75,.72,36,12)}
 }else if(role==='nape'){for(let j=0;j<8;j++){let x=(j-3.5)*.11;curve(m,[[x,.0,-.49],[x,-.33,-.56],[x*.92,id==='nape-long'?-.84:-.56,-.50]],.078,.74,.83,20,10)}}
 else if(role==='braid'){let s=id==='braid-left'?-1:1;const path=id==='braid-hanging'?[[.40,.48,.08],[.60,.12,.20],[.58,-.44,.3],[.48,-1.12,.37]]:[[s*.14,.72,.26],[s*.46,.61,.28],[s*.61,.42,.0],[s*.52,.25,-.33],[s*.22,.12,-.67]];braided(m,path,id==='braid-hanging'?.115:.106,id==='braid-hanging'?5:4)}
 else if(role==='bun'){let c=[0,.16,-.62],wide=id==='bun-loop';for(let j=0;j<(wide?9:10);j++){let a=j/(wide?9:10)*TAU,ca=Math.cos(a),sa=Math.sin(a),r=wide?.36:.28;curve(m,[[0,.27,-.53],[r*ca,.17+r*sa,-.72],[r*ca*.8,.14+r*sa*.8,-.92],[0,.10,-.95],[0,.02,-.73]],wide?.117:.106,.86,.20,36,12)}}
 else if(role==='clasp'){for(let s of [-1,1])curve(m,[[s*.30,.30,-.68],[s*.35,.13,-.78],[s*.22,.01,-.88],[0,.05,-.94]],.028,.90,.25,28,10,false);ellipsoid(m,[0,.04,-.96],[.07,.09,.036],10,20)}
 else if(role==='ribbon'){if(id==='ribbon-bow'){for(let s of [-1,1])curve(m,[[0,-.04,-.84],[s*.33,.12,-.91],[s*.46,-.15,-.91],[s*.17,-.20,-.89],[0,-.04,-.88]],.14,.25,.22,30,12,false);ellipsoid(m,[0,-.06,-.95],[.09,.08,.045],10,20)}else for(let s of [-1,1])curve(m,[[s*.05,-.10,-.88],[s*.22,-.40,-.83],[s*.32,-.83,-.72]],.125,.16,.12,28,12,false)}
 return finish(m)
}
export const SOURCE_FIT={base:{center:[0,.46,0],size:[1.15,.65,1.1]},fringe:{center:[0,.27,.55],size:[1.10,1.0,.24]},side_left:{center:[-.55,-.31,.26],size:[.25,1.3,.23]},side_right:{center:[.55,-.31,.26],size:[.25,1.3,.23]},rear_base:{center:[0,-.33,-.5],size:[1.1,1.6,.36]},nape:{center:[0,-.54,-.52],size:[.75,.52,.18]},braid:{center:[0,.23,-.64],size:[.82,.45,.24]},bun:{center:[0,.15,-.76],size:[.75,.65,.45]},clasp:{center:[0,.03,-.98],size:[.65,.35,.12]},ribbon:{center:[0,-.36,-.86],size:[.9,.84,.18]}};
export function normalizeSource(input,role){const f=SOURCE_FIT[role],p=input.positions,lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];for(let i=0;i<p.length;i++){let k=i%3;lo[k]=Math.min(lo[k],p[i]);hi[k]=Math.max(hi[k],p[i])}const zsign=['rear_base','nape','bun','braid','clasp','ribbon'].includes(role)?-1:1;let s=f.size.map((v,k)=>v/Math.max(.012,hi[k]-lo[k]));const pos=new Float32Array(p.length),norm=new Float32Array(p.length),tone=new Float32Array(p.length/3).fill(1);for(let i=0;i<p.length;i+=3){let a=unit([input.normals[i]/s[0]*zsign,input.normals[i+1]/s[1],input.normals[i+2]/s[2]*zsign]);for(let k=0;k<3;k++){const flip=k===0||k===2?zsign:1;pos[i+k]=(p[i+k]-(lo[k]+hi[k])/2)*s[k]*flip+f.center[k];norm[i+k]=a[k]}}return {positions:pos,normals:norm,indices:input.indices,tone,uvs:input.uvs,projected:input.projected,groups:input.groups}}
export function transform(mesh,rec,pivot=[0,0,0]){const pos=new Float32Array(mesh.positions.length),norm=new Float32Array(pos.length),scale=rec.scale,rot=rec.rotation.map(v=>v*Math.PI/180),t=rec.offset;
 const R=p=>{let[x,y,z]=p,[a,b,c]=rot;[y,z]=[y*Math.cos(a)-z*Math.sin(a),y*Math.sin(a)+z*Math.cos(a)];[x,z]=[x*Math.cos(b)+z*Math.sin(b),-x*Math.sin(b)+z*Math.cos(b)];[x,y]=[x*Math.cos(c)-y*Math.sin(c),x*Math.sin(c)+y*Math.cos(c)];return [x,y,z]};
 for(let i=0;i<pos.length;i+=3){let p=R(Array.from(mesh.positions.slice(i,i+3),(v,k)=>(v-pivot[k])*scale[k])),n=unit(R(Array.from(mesh.normals.slice(i,i+3),(v,k)=>v/scale[k])));for(let k=0;k<3;k++){pos[i+k]=p[k]+pivot[k]+t[k];norm[i+k]=n[k]}}return {...mesh,positions:pos,normals:norm}}
export function meshCenter(m){const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];m.positions.forEach((v,i)=>{lo[i%3]=Math.min(lo[i%3],v);hi[i%3]=Math.max(hi[i%3],v)});return lo.map((v,i)=>(v+hi[i])/2)}
export function rgb(hex){return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255)}
