// P609: editable scalp surface. The source GLB and original root atlas are immutable.
const TAU=Math.PI*2,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),smooth=t=>{t=clamp(t,0,1);return t*t*(3-2*t)},mix=(a,b,t)=>a+(b-a)*t;
export const BASE_DEFAULTS={forehead:.35,hairlineHeight:.45,hairlineRoundness:.5,templeInset:.35,earArc:.5,crownRoundness:.8,occipitalVolume:.35,napeDepth:.4,crownCoverage:1,symmetryFix:.65};
export const BASE_FIELDS=[
 ['forehead','額の広さ',-1,1,.05],['hairlineHeight','生え際の高さ',-1,1,.05],['hairlineRoundness','生え際の丸み',0,1,.05],['templeInset','こめかみの入り',0,1,.05],['earArc','耳周りの丸み',0,1,.05],['crownRoundness','頭頂の丸み',0,1,.05],['occipitalVolume','後頭部のふくらみ',0,1,.05],['napeDepth','うなじの深さ',0,1,.05],['crownCoverage','頭頂被覆の厚み',.6,1,.025],['symmetryFix','左右対称補正',0,1,.05]];
const norm=p=>{const n=Math.hypot(...p)||1;return p.map(v=>v/n)};
export function sampleScalp(d,a,r){const A=d.meta.azimuth_count,R=d.meta.rings,u=((a%TAU+TAU)%TAU)*A/TAU,k=Math.floor(u),t=u-k,l=(k+1)%A,v=clamp(r,0,1)*R,j=Math.floor(v),w=v-j,ix=(j,k)=>j===0?0:1+(j-1)*A+k,ids=[ix(j,k),ix(j,l),ix(Math.min(R,j+1),k),ix(Math.min(R,j+1),l)];const read=arr=>[0,1,2].map(c=>mix(mix(arr[ids[0]*3+c],arr[ids[1]*3+c],t),mix(arr[ids[2]*3+c],arr[ids[3]*3+c],t),w));return [read(d.surface),norm(read(d.normals))]}
const cache=new WeakMap();
export function shapeScalp(source,global={},count=12000){
 const settings={...BASE_DEFAULTS,...global},m=source.meta,H=m.head_height,[cx,top,cz]=m.center,A=m.azimuth_count,R=m.rings;
 const key=JSON.stringify(BASE_FIELDS.map(([k,,lo,hi])=>clamp(Number.isFinite(+settings[k])?+settings[k]:BASE_DEFAULTS[k],lo,hi)));
 let c=cache.get(source);if(!c||c.key!==key){
  const b=Object.fromEntries(BASE_FIELDS.map(([k,,lo,hi],i)=>[k,JSON.parse(key)[i]]));
  const isAltea=m.character==='altea',surface=new Float32Array(source.surface.length),normals=new Float32Array(surface.length),indices=[];
  // A closed dome is built above Altea's truncated skin plane; forehead
  // controls shorten/extend the hairline along the actual template grid.
  const point=(a,r)=>{
   const front=Math.max(0,Math.cos(a)),back=Math.max(0,-Math.cos(a)),side=Math.abs(Math.sin(a));
   const temple=Math.exp(-(((Math.abs(Math.atan2(Math.sin(a),Math.cos(a)))-.87)/.35)**2));
   const ear=Math.exp(-(((Math.abs(Math.atan2(Math.sin(a),Math.cos(a)))-1.65)/.32)**2));
   const trim=front**2*(.12*b.forehead+.13*b.hairlineHeight+.04*b.hairlineRoundness)+temple*.12*b.templeInset+ear*.075*b.earArc+back**4*(.08-.13*b.napeDepth);
   const rr=clamp(r*(1-trim*smooth(r)),0,1),[p]=sampleScalp(source,a,rr),[mir]=sampleScalp(source,-a,rr);
   p[0]=mix(p[0],2*cx-mir[0],b.symmetryFix*.5);p[1]=mix(p[1],mir[1],b.symmetryFix*.5);p[2]=mix(p[2],mir[2],b.symmetryFix*.5);
   const rho=Math.hypot(p[0]-cx,p[2]-cz)/H;
   if(isAltea){
    const cap=top+H*(.105+.045*b.crownRoundness-.15*(rho/.32)**2);
    const influence=smooth((p[1]-top+.23*H)/(.16*H))*smooth((.37-rho)/.10);
    p[1]+=Math.max(0,cap-p[1])*influence;
   }else p[1]+=H*.035*b.crownRoundness*smooth(1-r)*smooth(1-r);
   // A small exterior margin is mandatory, including at the pole.
   const radial=norm([p[0]-cx,0,p[2]-cz]),lift=H*(.004+.006*b.crownCoverage);
   p[0]+=radial[0]*lift*smooth(r/.15);p[2]+=radial[2]*(lift*smooth(r/.15)+H*.026*b.occipitalVolume*back*smooth(r));p[1]+=lift*smooth(1-r);
   return p;
  };
  surface.set(point(0,0),0);
  for(let j=1;j<=R;j++)for(let i=0;i<A;i++)surface.set(point(i*TAU/A,j/R),(1+(j-1)*A+i)*3);
  for(let i=0;i<A;i++)indices.push(0,1+i,1+(i+1)%A);
  for(let j=1;j<R;j++)for(let i=0;i<A;i++){const k=1+(j-1)*A+i,l=1+(j-1)*A+(i+1)%A;indices.push(k,k+A,l,l,k+A,l+A)}
  // Area-weighted normals, flipped to the exterior of the scalp.
  for(let i=0;i<indices.length;i+=3){const a=indices[i]*3,b=indices[i+1]*3,c=indices[i+2]*3,u=[surface[b]-surface[a],surface[b+1]-surface[a+1],surface[b+2]-surface[a+2]],v=[surface[c]-surface[a],surface[c+1]-surface[a+1],surface[c+2]-surface[a+2]],n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];for(const j of [a,b,c])for(let k=0;k<3;k++)normals[j+k]+=n[k]}
  for(let i=0;i<surface.length;i+=3){let n=norm(Array.from(normals.slice(i,i+3))),out=[surface[i]-cx,surface[i+1]-(top-.38*H),surface[i+2]-cz];if(n.reduce((s,v,k)=>s+v*out[k],0)<0)n=n.map(v=>-v);if(i===0)n=[0,1,0];normals.set(n,i)}
  c={key,data:{...source,surface,normals,roots:new Float32Array(source.roots.length),baseIndex:Uint32Array.from(indices)},filled:0};cache.set(source,c)
 }
 const d=c.data,n=Math.min(source.meta.strand_count,Math.max(0,count));
 for(let i=c.filled;i<n;i++){const o=i*5,a=source.roots[o+3],r=source.roots[o+4],[p,normal]=sampleScalp(d,a,r);d.roots.set([p[0]-normal[0]*H*.001,p[1]-normal[1]*H*.001,p[2]-normal[2]*H*.001,a,r],o)}
 c.filled=Math.max(c.filled,n);return d
}
export function baseGeometry(d){const A=d.meta.azimuth_count,R=d.meta.rings,uv=new Float32Array(d.surface.length/3*2);uv.set([.5,.5]);for(let j=1;j<=R;j++)for(let i=0;i<A;i++){const a=i*TAU/A,r=j/R,k=2*(1+(j-1)*A+i);uv[k]=.5+.49*r*Math.sin(a);uv[k+1]=.5+.49*r*Math.cos(a)}return {position:d.surface,index:d.baseIndex,uv}}
export function shortGeometry(d,count=12000){const H=d.meta.head_height,position=[],index=[],color=[],uv=[];count=Math.min(count,d.meta.strand_count);
 for(let i=0;i<count;i++){const o=i*5,a=d.roots[o+3],r=d.roots[o+4],[p,n]=sampleScalp(d,a,r),[q]=sampleScalp(d,a,Math.min(1,r+.025)),t=norm(q.map((v,k)=>v-p[k])),s=norm([n[1]*t[2]-n[2]*t[1],n[2]*t[0]-n[0]*t[2],n[0]*t[1]-n[1]*t[0]]),b=position.length/3,shade=.64+.31*((i*0.61803398875)%1);
  for(let j=0;j<3;j++){const u=j/2,wide=H*.0009*(1-.9*u*u);for(const k of [-1,1]){position.push(...p.map((v,l)=>v+n[l]*H*(.001+.003*u)+t[l]*H*.013*u+s[l]*wide*k));color.push(shade,shade,shade);uv.push(k<0?0:1,u)}if(j){const k=b+j*2;index.push(k-2,k-1,k,k-1,k+1,k)}}
 }return {position:Float32Array.from(position),index:Uint32Array.from(index),color:Float32Array.from(color),uv:Float32Array.from(uv)}
}
