// P602: four independent groom regions; original roots never move.
import {TOPOLOGY_DEFAULTS} from './p613-topology.mjs';
import {ARCH_DEFAULTS,GUIDE_DEFAULTS,frontGuide,resampleSpline,keepExterior,braidCrossing} from './p614-spline.mjs';
import {shapeScalp,BASE_DEFAULTS} from './p609-base.mjs';
import {sampleGuide} from './p604-reference.mjs';
export const PARTS=['fringe','antenna','side','rear'];
export const DEFAULTS={fringe:{length:.37,type:'straight',width:1,color:'#d2d5df',tip:'#e7e9f0',visible:true},antenna:{length:.93,type:'straight',width:.85,color:'#d2d5df',tip:'#e7e9f0',visible:true},side:{length:1.35,type:'straight',width:1,color:'#d2d5df',tip:'#e7e9f0',visible:true},rear:{length:1.65,type:'straight',width:1,color:'#d2d5df',tip:'#e7e9f0',visible:true}};
const TAU=2*Math.PI,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t,wrap=a=>((a%TAU)+TAU)%TAU,delta=(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a)),smooth=t=>t*t*(3-2*t),unit=(x,y,z)=>{const d=Math.hypot(x,y,z)||1;return [x/d,y/d,z/d]},hash=(i)=>{let v=Math.imul(i+1,0x9e3779b1);v^=v>>>16;v=Math.imul(v,0x85ebca6b);return ((v^(v>>>13))>>>0)/4294967296};
export function parseGroom(meta,buffer){if(meta.revision!=='P602'||buffer.byteLength!==Object.values(meta.layout).reduce((n,r)=>Math.max(n,(r.offset+r.length)*4),0))throw Error('Invalid groom package');const d={meta};for(const [k,r] of Object.entries(meta.layout))d[k]=new Float32Array(buffer,r.offset*4,r.length);return d}
function sample(d,a,r){const A=d.meta.azimuth_count,R=d.meta.rings;const u=wrap(a)*A/TAU,k=Math.floor(u),t=u-k,l=(k+1)%A,v=clamp(r,0,1)*R,j=Math.floor(v),w=v-j;const i=(j,k)=>j===0?0:1+(j-1)*A+k;const ids=[i(j,k),i(j,l),i(Math.min(R,j+1),k),i(Math.min(R,j+1),l)];const read=arr=>[0,1,2].map(c=>mix(mix(arr[ids[0]*3+c],arr[ids[1]*3+c],t),mix(arr[ids[2]*3+c],arr[ids[3]*3+c],t),w));return [read(d.surface),unit(...read(d.normals))]}
export function clearance(d,a,y){
 const m=d.meta,A=m.envelope_azimuth,N=m.layout.envelope.shape[1],rows=m.layout.envelope.shape[0];
 if(!Number.isFinite(a)||!Number.isFinite(y))throw Error('nonfinite envelope query');
 if(y<m.envelope_y_min||y>m.envelope_y_max)return 0;
 if(!(A>0&&N>1&&(rows===A||rows===A+1)&&d.envelope.length===rows*N))throw Error('invalid envelope layout '+JSON.stringify({A,N,rows,length:d.envelope.length}));
 const u=wrap(a)*A/TAU,raw=Math.floor(u),k=raw%A,t=u-raw,next=(k+1)%A;
 const v=clamp((y-m.envelope_y_min)/(m.envelope_y_max-m.envelope_y_min)*(N-1),0,N-1),j=Math.floor(v),w=v-j,l=Math.min(N-1,j+1);
 const value=mix(mix(d.envelope[k*N+j],d.envelope[k*N+l],w),mix(d.envelope[next*N+j],d.envelope[next*N+l],w),t);
 if(!Number.isFinite(value))throw Error('invalid envelope sample '+JSON.stringify({character:m.character,a,y,k,next,j,l}));
 return value;
}
function region(d,x,a,r){const deg=Math.abs(a)*180/Math.PI,side=a<0?0:1,front=d.meta.ear_angles[side][0];if(deg<52&&Math.abs(x-d.meta.center[0])<d.meta.width*.44)return 'fringe';if(r>.72&&deg>=52&&deg<front+1)return 'antenna';if(deg<128)return 'side';return 'rear'}
export const GLOBAL_DEFAULTS={...BASE_DEFAULTS,...ARCH_DEFAULTS,...TOPOLOGY_DEFAULTS,nape:'natural',partAngle:0,fringeLeftAngle:-28,fringeRightAngle:28,fringeLeftCurve:.35,fringeRightCurve:.35,fringeLeftLength:1,fringeRightLength:1,fringeLeftWidth:1,fringeRightWidth:1,fringeLeftShaggy:.25,fringeRightShaggy:.25,braidLeftWidth:.045,braidRightWidth:.045,braidLeftPitch:7,braidRightPitch:7,braidLeftEnabled:true,braidRightEnabled:true,antennaLeftWidth:1,antennaRightWidth:1,antennaLeftCurve:0,antennaRightCurve:0};
for(const id of PARTS)Object.assign(DEFAULTS[id],{cut:id==='fringe'?'shaggy':'natural',direction:0,arrange:'loose',braidDirection:1,tieX:0,tieY:.65,tieZ:-1,gather:0,braidSides:false,braidWidth:.045,braidPitch:7,braidStart:.35,braidHeight:.68,braidEnd:.58,fringeStyle:'center',antennaLocks:1,antennaSpread:.30,antennaCurve:0,tipTaper:.85});
export const FRINGE_LOCKS=['fringeLeft1','fringeLeft2','fringeLeft3','fringeRight1','fringeRight2','fringeRight3'];
export const LOCK_DEFAULTS=Object.fromEntries(FRINGE_LOCKS.map((id,i)=>[id,{...GUIDE_DEFAULTS,angle:0,curve:0,tipCurve:0,length:1,width:1,taper:.96,shaggy:.35}]));
const lockFor=a=>'fringe'+(a<0?'Left':'Right')+(1+Math.min(2,Math.floor(Math.abs(a)/(52*Math.PI/180)*3)));
const color=s=>{const a=parseInt(s.slice(1),16);return [a>>16&255,a>>8&255,a&255].map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4})};
// Hairline changes affect the base mesh, short fibers and long roots alike.
export function baseWarp(d,p,forehead=0){
 const [cx,top,cz]=d.meta.center,H=d.meta.head_height,a=Math.atan2(p[0]-cx,p[2]-cz);
 const front=Math.pow(Math.max(0,Math.cos(a)),3);if(front<.001||!forehead)return [...p];
 const [edge]=sample(d,a,1),dy=p[1]-edge[1],w=smooth(clamp(1-Math.abs(dy)/(.22*H),0,1));
 const y=p[1]+clamp(forehead,-1,1)*.065*H*front*w;
 const r=Math.hypot(p[0]-cx,p[2]-cz),before=clearance(d,a,p[1]),after=clearance(d,a,y);
 const nr=Math.max(0,r+(after-before)*w);
 return [cx+Math.sin(a)*nr,y,cz+Math.cos(a)*nr]
}
function scalp(d,a,r,forehead){const [p,n]=sample(d,a,r);return [baseWarp(d,p,forehead),n]}
function diskTarget(x,z,dx,dz){const l=Math.hypot(dx,dz)||1;dx/=l;dz/=l;const dot=x*dx+z*dz,k=Math.max(0,-dot+Math.sqrt(Math.max(0,dot*dot+1-x*x-z*z)));return [x+dx*k,z+dz*k]}
export function buildGroom(d,settings,parting=0,count=12000,lines=false,global={},splitOutput=false){
 global={...GLOBAL_DEFAULTS,...global};d=shapeScalp(d,global,count);
 const m=d.meta,H=m.head_height,[cx,top,cz]=m.center,S=25,groups={};global={...global,forehead:0};const make=()=>({position:[],color:[],uv:[],index:[],count:0,crown:0,strandParts:[]});const outputIds=[...FRINGE_LOCKS,'antennaLeft','antennaRight','sideLeft','sideRight','braidLeft','braidRight','rear'];for(const id of (splitOutput?outputIds:PARTS))groups[id]=make();
 count=Math.min(count,m.strand_count);const cfg={};for(const id of PARTS){const s={...DEFAULTS[id],...settings[id]};cfg[id]={...s,rootColor:color(s.color),tipColor:color(s.tip)}}
 // Paired antenna roots: exact same polar coordinate magnitude, random
 // seed and cut profile. Each side remains attached to its own scalp.
 const antenna=[];for(let i=0;i<count;i++){const o=i*5;if(region(d,d.roots[o],d.roots[o+3],d.roots[o+4])==='antenna')antenna.push(i)}
 const paired=new Map();for(let k=0;k+1<antenna.length;k+=2){const i=antenna[k],j=antenna[k+1],o=i*5,a=Math.abs(d.roots[o+3]),r=clamp(d.roots[o+4],0,1);paired.set(i,[-a,r,k]);paired.set(j,[a,r,k])}
 for(let i=0;i<count;i++){
  const o=i*5;let x=d.roots[o],y=d.roots[o+1],z=d.roots[o+2],a=d.roots[o+3],r=clamp(d.roots[o+4],0,1);
  let id=region(d,x,a,r),random=hash(i);
  if(id==='antenna'){const pair=paired.get(i);if(!pair||hash(pair[2]+90123)>.35){id='side'}else{[a,r]=pair;random=hash(pair[2]+400001);const sign=Math.sign(a),k=Math.max(1,Math.min(3,Math.round(cfg.antenna.antennaLocks))),lane=Math.floor(random*k);a=sign*(1.02+lane*.13+(hash(pair[2]+124)-.5)*.055*cfg.antenna.antennaSpread);r=.84+(hash(pair[2]+125)-.5)*.07;const [p,n]=sample(d,a,r);[x,y,z]=p.map((v,k)=>v-n[k]*.002*H)}}
  const left=a<0,sideKey=left?'Left':'Right',lockId=lockFor(a),lock={...LOCK_DEFAULTS[lockId],...global.fringeLocks?.[lockId]};let s={...cfg[id]};
  if(id==='fringe'){s.length*=global['fringe'+sideKey+'Length'];s.width*=global['fringe'+sideKey+'Width'];s.shaggy=global['fringe'+sideKey+'Shaggy'];s.direction=clamp(s.direction+global['fringe'+sideKey+'Angle'],-85,85);s.fringeCurve=clamp(global['fringe'+sideKey+'Curve']+lock.curve,-1,1);s.direction=clamp(s.direction+lock.angle,-85,85);s.length*=lock.length;s.width*=lock.width;s.tipTaper=lock.taper;s.shaggy=lock.shaggy;}
  if(id==='antenna'){s.width*=global['antenna'+sideKey+'Width'];s.antennaCurve=clamp(s.antennaCurve+global['antenna'+sideKey+'Curve'],-1,1);}
  if(id==='side'){s.braidWidth=global['braid'+sideKey+'Width'];s.braidPitch=global['braid'+sideKey+'Pitch'];s.braidSides=s.braidSides&&global['braid'+sideKey+'Enabled'];}
  const braid=id==='side'&&s.braidSides&&r>clamp(s.braidStart,.12,.85)&&Math.abs(a)>.85&&s.cut!=='undercut'&&s.cut!=='fade';
  const outId=id==='fringe'?lockId:id==='antenna'?'antenna'+sideKey:id==='side'?(braid?'braid':'side')+sideKey:id;
  const g=groups[splitOutput?outId:id];if(s.length<=0)continue;g.count++;if(r<.65)g.crown++;
  const sx=Math.sin(a)*r,sz=Math.cos(a)*r,phi=global.partAngle*Math.PI/180,ax=Math.cos(phi),az=Math.sin(phi);
  const side=(sx*ax+sz*az>=parting*.52)?1:-1,sgn=Math.sign(a)||1;
  let dx,dz;
  if(id==='fringe'){const f=s.fringeStyle;dx=f==='left'?-.85:f==='right'?.85:f==='flat'?0:(f==='mshape'?.38:.65)*(left?-1:1);dz=1}
  else if(id==='antenna'){dx=.30*sgn;dz=.8}
  else if(id==='side'){dx=side*ax;dz=side*az-.13}
  else{dx=.14*Math.sin(a);dz=-1}
  const turn=s.direction*Math.PI/180*(id==='antenna'?sgn:1),u=dx*Math.cos(turn)+dz*Math.sin(turn),v=-dx*Math.sin(turn)+dz*Math.cos(turn);
  const [tx,tz]=diskTarget(sx,sz,u,v);
  // All crown roots first move perpendicular to a continuous part line.
  // Then bend towards their own region. This removes the radial whorl
  // produced by assigning the crown a single polar origin.
  const crownBlend=smooth(clamp((.72-r)/.72,0,1)),reach=Math.min(.36,Math.hypot(tx-sx,tz-sz)*.65);
  let bx=mix((sx+tx)*.5,sx+side*ax*reach,crownBlend),bz=mix((sz+tz)*.5,sz+side*az*reach,crownBlend);
  const bnorm=Math.hypot(bx,bz);if(bnorm>.98){bx*=.98/bnorm;bz*=.98/bnorm}
  // Antenna symmetry is independent of the global parting angle.
  if(id==='antenna'){bx=(sx+tx)*.5;bz=(sz+tz)*.5}
  if(id==='rear'){bx=(sx+tx)*.5;bz=(sz+tz)*.5}
  if(id==='fringe'){const c=clamp(s.fringeCurve,-1,1);bx=clamp((sx+tx)*.5+c*(left?-1:1)*.34,-.97,.97);bz=clamp((sz+tz)*.5-c*.15,-.97,.97);const n=Math.hypot(bx,bz);if(n>.98){bx*=.98/n;bz*=.98/n}}
  const dest=Math.atan2(tx,tz),edge=scalp(d,dest,1,global.forehead)[0],edgeY=edge[1];
  const isNape=id==='rear'&&r>.65,trim=s.cut==='undercut'||(isNape&&global.nape==='undercut'),fade=s.cut==='fade'||(isNape&&global.nape==='fade'),short=trim||fade;
  let endY=top-clamp(s.length,0,2.5)*H+(random-.5)*H*(s.cut==='blunt'?.004:s.cut==='shaggy'?.13:s.cut==='layered'?.18:.045);
  if(s.cut==='layered')endY+=H*.12*(1-r);if(id==='fringe'){endY=top-H*clamp(s.length,.05,.48)+(random-.5)*H*(s.cut==='blunt'?.004:.09*clamp(s.shaggy,0,1))+H*(s.cut==='blunt'?.003:.025)*Math.sin(a*3);endY=Math.max(endY,top-.48*H)}
  const start=baseWarp(d,[x,y,z],global.forehead);
  // True short cut: end on scalp before the perimeter. Never force
  // long hair when the slider is short.
  const travel=short?(trim?.025:.09)*(.55+.45*r):id==='rear'?1:clamp(s.length/.27,.02,1);
  const onlySurface=short||travel<.999;
  const headSteps=onlySurface?S-1:Math.max(4,Math.min(S-3,Math.round((S-1)*(.42+.27*(1-r)))));
  const layer=H*(.026+(1-r)*.080+.009*random+(id==='fringe'?.006:0));
  const curl=s.type==='curly'?.044:s.type==='wavy'?.025:s.type==='coarse'?.008:0,cycles=s.type==='curly'?4.4:s.type==='wavy'?2.1:1.3;
  const rearTied=id==='rear'&&['half','tie','bun','braid'].includes(s.arrange)&&(s.arrange!=='half'||hash(i+7931)<clamp(global.rearGather*(global.halfBun?1.8-1.4*r:1.15-.3*r),.08,.94));
  g.strandParts.push(id==='rear'?(rearTied?(s.arrange==='bun'||(s.arrange==='half'&&global.halfBun)?'bun':'side'):'rearFree'):id==='side'?(braid?'braid':'side'):id);
  const tied=id!=='rear'&&['tie','bun','braid'].includes(s.arrange),tieA=Math.atan2(s.tieX,s.tieZ),tieY=top-H*(1-clamp(s.tieY,.2,.98)),tieR=clearance(d,tieA,tieY)+.075*H;
  const tie=[cx+Math.sin(tieA)*tieR,tieY,cz+Math.cos(tieA)*tieR],points=[];
  for(let j=0;j<S;j++){
   let p;
   if(j===0)p=start;
   else if(j<=headSteps){
    const t=j/headSteps,k=t*travel,qx=(1-k)**2*sx+2*k*(1-k)*bx+k*k*tx,qz=(1-k)**2*sz+2*k*(1-k)*bz+k*k*tz,rr=Math.min(1,Math.hypot(qx,qz)),aa=Math.atan2(qx,qz),[q,n]=scalp(d,aa,rr,global.forehead);
    const lift=short?H*(.002+.009*t*(fade?r:0)):mix(.003*H,layer,smooth(t));
    p=q.map((v,k)=>v+n[k]*lift);
   }else{
    const t=(j-headSteps)/(S-1-headSteps),yy=mix(edgeY,Math.min(edgeY-.008*H,endY),t);
    const wav=(id==='antenna'?H*s.antennaCurve*.055*t*t:0)+(id==='fringe'?H*(s.fringeCurve*.075*t*t+lock.tipCurve*.09*t*t*t)*(left?-1:1):0)+H*curl*Math.sin(TAU*cycles*t+random*TAU)*Math.sin(Math.PI*t*.91),aa=dest+wav/(m.width*.45),baseR=Math.hypot(edge[0]-cx,edge[2]-cz)+layer;
    const rad=Math.max(baseR,clearance(d,aa,yy)+layer)+Math.max(0,H*curl*Math.cos(TAU*cycles*t+random*TAU))*t;
    p=[cx+Math.sin(aa)*rad,yy,cz+Math.cos(aa)*rad];
   }
   if(tied&&!short&&j>1){
    const t=j/(S-1),blend=smooth(clamp((t-.12)/.48,0,1)),phase=random*TAU,remain=Math.max(.07,s.length*.55)*H;
    const normal=[Math.sin(tieA),0,Math.cos(tieA)],tangent=[Math.cos(tieA),0,-Math.sin(tieA)];
    let q;
    const guide=global.guides?.[id];const gp=sampleGuide(guide,clamp((t-.15)/.85,0,1));
    if(gp){
      const f=clamp((t-.15)/.85,0,1),a0=s.braidDirection*f*TAU*3+Math.floor(random*3)*TAU/3;
      const radius=H*(s.arrange==='braid'?.025:s.arrange==='bun'?.045:.018)*(1-.65*f);
      q=gp.map((v,k)=>v+tangent[k]*Math.cos(a0)*radius+normal[k]*Math.sin(a0)*radius);
    }else if(t<.60)q=tie.map((v,k)=>v+normal[k]*H*.02*Math.sin(phase)+tangent[k]*H*.03*Math.cos(phase));
    else{const f=(t-.60)/.4;
     if(s.arrange==='bun'){const ang=s.braidDirection*(f*TAU*1.45+phase),rad=H*(.035+.09*Math.sin(Math.PI*f));q=tie.map((v,k)=>v+tangent[k]*Math.cos(ang)*rad+normal[k]*(.05*H+.035*H*Math.sin(ang)));q[1]+=Math.sin(ang)*rad*.8}
     else if(s.arrange==='braid'){const ang=s.braidDirection*f*TAU*3+Math.floor(random*3)*TAU/3;const rad=H*.035*(1-.55*f);q=tie.map((v,k)=>v+tangent[k]*Math.sin(ang)*rad+normal[k]*(.035*H+Math.cos(ang)*rad));q[1]-=remain*f}
     else{q=tie.map((v,k)=>v+tangent[k]*(random-.5)*H*.10*f+normal[k]*H*.07*f);q[1]-=remain*f}
    }
    p=p.map((v,k)=>mix(v,q[k],blend));
    const aa=Math.atan2(p[0]-cx,p[2]-cz),rad=Math.hypot(p[0]-cx,p[2]-cz),safe=clearance(d,aa,p[1])+.012*H;if(rad<safe){p[0]=cx+Math.sin(aa)*safe;p[2]=cz+Math.cos(aa)*safe}
   }
   points.push(p)
  }
  // P607: side roots travel along their own hemisphere, then gather
  // at a shared rear junction. Two independent three-lobe braids use
  // alternating over-under depth, not a single helical ponytail.
  if(id==='side'&&!short&&(s.gather>0||s.braidSides)){
   const sign=Math.sign(a)||1,amount=clamp(s.gather,0,1);
   const joinY=top-H*(1-clamp(s.tieY,.25,.92)),joinA=Math.PI+clamp(s.tieX,-1,1)*.40;
   const joinR=clearance(d,joinA,joinY)+.045*H;
   const join=[cx+Math.sin(joinA)*joinR,joinY,cz+Math.cos(joinA)*joinR];
   const braided=braid;
   const pull=braided?1:(hash(i+9081)<amount?1:0);
   if(pull>0){
    const startA=sign*(braided?1.35:clamp(Math.abs(a),1.05,2.15)),height=top-H*(1-clamp(s.braidHeight,.35,.90));
    const startY=braided?height:mix(y,height,.8),bw=H*clamp(s.braidWidth,.012,.10);
    // Stable root allocation into three constituent locks and a local
    // cross-section spread; opposite sides share geometry parameters.
    const lane=Math.floor(random*3),phase=hash(i+17233)*TAU,spread=Math.sqrt(hash(i+70333));
    for(let j=1;j<S;j++){
     const t=j/(S-1),u=smooth(clamp((t-.20)/.65,0,1)),ang=sign*mix(Math.abs(startA),Math.PI,u);
     const yy=mix(startY,joinY,u)+Math.sin(Math.PI*u)*.035*H;
     const rad=clearance(d,ang,yy)+.012*H+(1-u)*.012*H;
     let q=[cx+Math.sin(ang)*rad,yy,cz+Math.cos(ang)*rad];
     if(braided){
      const theta=TAU*(u*clamp(s.braidPitch,2,12)/2+lane/3)*sign*s.braidDirection;
      const taper=1-.55*smooth(clamp((u-.75)/.25,0,1));
      const [crossing,over]=braidCrossing(u,lane,clamp(s.braidPitch,2,12)/2,sign*s.braidDirection);const cross=crossing*bw*.60*taper,depth=over*bw*.32*taper;
      // Crossed lobes vary both height and depth to create interleaving.
      q[1]+=cross+Math.sin(phase)*spread*bw*.25*taper;
      const rr=rad+bw*.65+depth+Math.cos(phase)*spread*bw*.22*taper;
      q[0]=cx+Math.sin(ang)*rr;q[2]=cz+Math.cos(ang)*rr;
     }else{
      q[1]+=(random-.5)*H*.10*(1-u);
     }
     const toJoin=smooth(clamp((t-.76)/.24,0,1));
     q=q.map((v,k)=>mix(v,join[k]+(k===1?(random-.5)*H*.025:0),toJoin));
     const blend=pull*smooth(clamp(t/.26,0,1));points[j]=points[j].map((v,k)=>mix(v,q[k],blend));
     const p=points[j],aa=Math.atan2(p[0]-cx,p[2]-cz),rr=Math.hypot(p[0]-cx,p[2]-cz),safe=clearance(d,aa,p[1])+.008*H;
     if(rr<safe){p[0]=cx+Math.sin(aa)*safe;p[2]=cz+Math.cos(aa)*safe}
    }
    if(braided){g.braidLeft=(g.braidLeft||0)+(sign<0?1:0);g.braidRight=(g.braidRight||0)+(sign>0?1:0)}
    else g.gathered=(g.gathered||0)+1;
   }
  }
  // Gather actual rear fibers into the same anchor as side braids. A half-up
  // style retains lower free hair; a bun or full tie has no dangling free roots.
  if(rearTied&&!short){
   g.tiedCount=(g.tiedCount||0)+1;
   const phase=hash(i+73123)*TAU,radial=Math.sqrt(hash(i+41373)),mode=s.arrange;
   const A=Math.PI+clamp(s.tieX,-1,1)*.40,Y=top-H*(1-clamp(s.tieY,.25,.92)),R=clearance(d,A,Y)+.045*H;
   const normal=[Math.sin(A),0,Math.cos(A)],tangent=[Math.cos(A),0,-Math.sin(A)],anchor=[cx+normal[0]*R,Y,cz+normal[2]*R];
   const width=H*.028*radial,offset=anchor.map((v,k)=>v+tangent[k]*Math.cos(phase)*width+(k===1?Math.sin(phase)*width:0));
   const join=14;
   for(let j=1;j<S;j++){
    const t=j/join;let p;
    if(j<=join){const u=smooth(clamp(t,0,1)),old=points[j];p=old.map((v,k)=>mix(v,offset[k],u));}
    else{const f=(j-join)/(S-1-join),tail=clamp(global.tieTailLength,.05,1.5)*H;
     if(mode==='bun'||(mode==='half'&&global.halfBun)){// Rounded, closed, separate upper bun; lower free roots remain independent.
      const q=f*TAU*1.35*s.braidDirection+phase,bw=H*clamp(global.bunRadius,.05,.25)*Math.sin(Math.PI*f*.94);p=offset.map((v,k)=>v+tangent[k]*Math.sin(q)*bw+(k===1?Math.cos(q)*bw:normal[k]*(bw*.70+.027*H*Math.sin(Math.PI*f))));}
     else if(mode==='braid'){const [cross,over]=braidCrossing(f,Math.floor(random*3),3,s.braidDirection),bw=H*.032*(1-.7*f);p=offset.map((v,k)=>v+tangent[k]*cross*bw+normal[k]*(over*bw+.025*H*f)-(k===1?tail*f:0));}
     else{p=offset.map((v,k)=>v+tangent[k]*(random-.5)*.07*H*f+normal[k]*.055*H*f-(k===1?tail*f:0));}
    }
    const a0=Math.atan2(p[0]-cx,p[2]-cz),rr=Math.hypot(p[0]-cx,p[2]-cz),safe=clearance(d,a0,p[1])+.008*H;if(rr<safe){p[0]=cx+Math.sin(a0)*safe;p[2]=cz+Math.cos(a0)*safe}points[j]=p;
   }
   const p=points[join];if(Math.hypot(...p.map((v,k)=>v-anchor[k]))<H*.08)g.junctionCount=(g.junctionCount||0)+1;
  }
  if(id==='rear'&&!rearTied&&!short){
   const guideId='rearFree'+sideKey,ref=global.sourceGuides?.[guideId];
   if(ref?.points?.length===6){
    const controls=[start.slice()];
    for(let j=1;j<6;j++){const q=ref.points[j],old=points[Math.round(j*(S-1)/5)],jitter=(random-.5)*H*.12;const measured=[cx+H*q[0]+jitter,top-H*q[1],Number.isFinite(q[3])?cz+H*q[3]:old[2]];const weight=.65+.22*j/5;controls.push(old.map((v,k)=>mix(v,measured[k],weight)))}
    const curve=keepExterior(resampleSpline(controls,S,global.fringeSmoothness),m,(a,y)=>clearance(d,a,y));
    points.splice(0,S,...curve);if(!g.guides)g.guides={};if(!g.guides[guideId])g.guides[guideId]={control:controls,path:curve};
   }
  }
  // Front and temple locks use explicit six-point 3D guides. Resample
  // the entire path by arc length, with C1 tangents at the joins.
  if((id==='fringe'||id==='antenna')&&!short){
   const lane=id==='fringe'?Number(lockId.at(-1))-1:Math.min(2,Math.floor(random*cfg.antenna.antennaLocks));
   const [rp,rn]=sample(d,a,r),guideId=id==='fringe'?lockId:'antenna'+sideKey;
   const ctl=frontGuide({root:start,rootNormal:rn,route:points,meta:m,side:left?-1:1,lane,lock:{...lock,id:guideId,curve:s.fringeCurve??s.antennaCurve},settings:s,global,random,antenna:id==='antenna',clearance:(a,y)=>clearance(d,a,y),offsets:global.guideOffsets?.[guideId]});
   const curve=keepExterior(resampleSpline(ctl,S,global.fringeSmoothness),m,(a,y)=>clearance(d,a,y));
   points.splice(0,S,...curve);
   if(!g.guides)g.guides={};
   if(!g.guides[guideId])g.guides[guideId]={control:ctl,path:curve};
  }
  const base=g.position.length/3,shade=.74+.26*random,coarse=s.type==='coarse'?1.45:s.type==='fine'?.72:1,ww=H*(id==='antenna'?.0015:.0045)*clamp(s.width,.45,id==='antenna'?1.2:2)*coarse*(.85+.3*random);
  for(let j=0;j<S;j++){const p=points[j],t=j/(S-1),c=s.rootColor.map((v,k)=>mix(v,s.tipColor[k],t)*shade*(.77+.23*Math.sin(Math.min(t*2,1)*Math.PI/2)));
   if(lines){g.position.push(...p);g.color.push(...c);if(j)g.index.push(base+j-1,base+j);continue}
   const before=points[Math.max(0,j-1)],after=points[Math.min(S-1,j+1)],T=unit(...after.map((v,k)=>v-before[k])),normal=unit(p[0]-cx,Math.max(0,p[1]-(top-H*.30)),p[2]-cz);
   let B=unit(T[1]*normal[2]-T[2]*normal[1],T[2]*normal[0]-T[0]*normal[2],T[0]*normal[1]-T[1]*normal[0]);if(Math.hypot(...B)<.1)B=[Math.cos(dest),0,-Math.sin(dest)];
   const width=ww*(.80+.45*(1-r)*Math.sin(Math.PI*t)+.35*crownBlend*(1-t))*(id==='fringe'?Math.max(.015,1-clamp(lock.taper*.5+global.fringeTipLightness*.5,.3,.99)*t**1.7):id==='antenna'?1-clamp(global.antennaTipLightness,.8,.995)*t**1.7:s.cut==='blunt'?1-.10*t:1-clamp(s.tipTaper,.3,.98)*t**3);
   for(const k of [-1,1]){g.position.push(p[0]+k*B[0]*width,p[1]+k*B[1]*width,p[2]+k*B[2]*width);g.color.push(...c);g.uv.push(k<0?0:1,t)}
   if(j){const b=base+j*2;g.index.push(b-2,b-1,b,b-1,b+1,b)}
  }
 }
 // Continuous close-fitting underlayer: the scalp template is the same
 // measured geometry as the root atlas. No silver base visible through
 // large missing crown sectors. Each tile belongs to an active part.
 if(!lines){const R=d.meta.rings,A=d.meta.azimuth_count;
  for(let j=0;j<R;j++)for(let i=0;i<A;i++){
   const a=(i+.5)*TAU/A,rr=(j+.5)/R,[q]=sample(d,a,rr);let id=region(d,q[0],Math.atan2(Math.sin(a),Math.cos(a)),rr);
   if(id==='antenna')id='side';const s=cfg[id],signed=Math.atan2(Math.sin(a),Math.cos(a)),sideKey=signed<0?'Left':'Right',lockId=lockFor(signed),lock={...LOCK_DEFAULTS[lockId],...global.fringeLocks?.[lockId]},g=groups[splitOutput?(id==='fringe'?lockId:id==='side'?'side'+sideKey:id):id];if(j>=Math.floor(R*.86)&&id!=='rear')continue;if(s.length<=0||(id==='fringe'&&(global['fringe'+sideKey+'Length']<=0||lock.length<=0))||s.cut==='undercut'||s.cut==='fade')continue;
   const corners=[[i,j],[i+1,j],[i,j+1],[i+1,j+1]],b=g.position.length/3;
   for(const [k,l] of corners){const aa=k*TAU/A,r=l/R,[p,n]=scalp(d,aa,r,global.forehead),lift=H*(.013+.022*(1-r));
    g.position.push(...p.map((v,z)=>v+n[z]*lift));const tone=.83+.11*Math.cos(aa*19+r*8);g.color.push(...s.rootColor.map(v=>v*tone));g.uv.push(k/A*12,r)}
   g.index.push(b,b+2,b+1,b+1,b+2,b+3);g.coverTiles=(g.coverTiles||0)+1;
  }
 }
 for(const g of Object.values(groups)){g.position=new Float32Array(g.position);g.color=new Float32Array(g.color);g.uv=new Float32Array(g.uv);g.index=new Uint32Array(g.index)}
 return groups;
}

