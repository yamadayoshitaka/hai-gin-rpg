// Reviewed registered ASSY contact sheet (not identification of missing P530).
// Coordinates are in each 256x256 review cell. Part labels are visual-review
// annotations, transferred only after four-image content matching.
import {SIGNATURES} from './p614-source-signatures.mjs';
export const VIEWS=['front','left','right','back'];
export const KINDS=['unknown','fringe','antenna','side','braid','bun','rearFree','accessory'];
const K=Object.fromEntries(KINDS.map((s,i)=>[s,i]));
const rect=(x,y,w,h)=>[[x,y],[x+w,y],[x+w,y+h],[x,y+h]];
const mirror=p=>Object.fromEntries(Object.entries(p).map(([k,polys])=>[k,polys.map(poly=>poly.map(([x,y])=>[256-x,y]))]));
// Polygons cover only the visible labelled part. Unlabelled areas remain unknown.
const lf={
 fringe:[[[55,27],[97,8],[146,7],[185,29],[194,84],[178,111],[151,99],[133,132],[112,119],[94,89],[72,108],[50,79]]],
 antenna:[[[43,62],[76,61],[85,121],[72,199],[86,255],[48,255],[35,181]],[[180,66],[214,72],[224,183],[213,255],[180,255],[194,188],[184,121]]],
 braid:[[[31,97],[38,38],[75,11],[116,4],[76,33],[51,79]],[[152,5],[190,12],[221,40],[232,94],[210,75],[184,32]]],
 accessory:[[[9,99],[34,67],[54,81],[55,174],[34,232],[18,162]],[[201,72],[231,69],[247,122],[237,220],[216,179],[202,125]]],
 rearFree:[rect(13,181,31,75),rect(219,182,30,74)]
};
const ll={
 fringe:[[[169,14],[201,9],[246,37],[250,99],[237,127],[219,94],[205,68],[184,49]]],
 antenna:[[[178,57],[208,72],[210,135],[202,213],[208,255],[177,255],[171,173]]],
 side:[[[91,11],[162,9],[182,24],[149,69],[101,110],[72,104]]],
 braid:[[[164,6],[192,13],[179,43],[151,70],[126,90],[95,107],[74,101],[92,75],[122,47],[148,21]]],
 bun:[[[37,22],[73,12],[99,31],[102,64],[80,87],[42,85],[25,65],[24,45]]],
 accessory:[[[48,28],[94,27],[114,66],[93,89],[108,111],[89,218],[43,205],[17,150],[24,102],[53,78]]],
 rearFree:[[[13,111],[43,131],[77,135],[90,198],[110,255],[14,255]]]
};
const lr={
 fringe:[[[78,9],[103,17],[112,35],[105,62],[93,100],[78,124],[58,107],[26,94],[16,54],[32,23]]],
 antenna:[[[67,66],[90,85],[101,119],[106,164],[93,218],[93,255],[62,255],[62,193],[74,143]]],
 side:[[[100,4],[161,4],[200,24],[222,60],[198,111],[180,140],[145,130],[100,90],[110,49]]],
 braid:[[[90,5],[117,7],[134,32],[154,49],[180,68],[208,77],[215,96],[188,108],[159,93],[132,72],[112,49],[99,27]]],
 bun:[[[207,35],[231,28],[250,37],[255,54],[255,81],[237,96],[213,83],[202,60]]],
 accessory:[[[205,43],[229,35],[250,47],[251,84],[229,100],[253,122],[255,205],[229,221],[202,189],[195,128],[211,91],[199,75]]],
 rearFree:[[[208,124],[255,136],[255,255],[183,255],[176,215],[196,154]]]
};
const lb={
 side:[[[70,17],[116,4],[163,6],[210,18],[211,53],[176,57],[155,32],[112,33],[89,60],[57,68]]],
 braid:[[[61,18],[91,30],[102,57],[90,92],[67,122],[39,104],[38,65]],[[172,24],[199,12],[223,49],[232,89],[214,121],[187,99],[171,68]]],
 bun:[[[104,32],[143,26],[174,36],[192,61],[180,87],[143,94],[106,83],[91,59]]],
 accessory:[[[88,53],[108,58],[117,91],[143,82],[163,91],[186,59],[201,53],[210,84],[180,103],[221,134],[215,163],[183,188],[177,229],[144,195],[113,227],[99,184],[64,162],[51,138],[95,105],[70,84]]],
 rearFree:[[[45,96],[81,109],[104,169],[135,181],[166,169],[207,107],[228,101],[236,255],[40,255]]]
};
const af={
 side:[[[44,60],[88,27],[126,42],[105,84],[77,112],[52,142],[40,118]],[[129,42],[170,23],[206,47],[216,112],[202,141],[178,112],[148,85]]],
 fringe:[[[50,54],[90,32],[127,42],[106,84],[78,122],[63,137],[51,113]],[[130,42],[167,31],[201,53],[201,117],[189,140],[171,116],[147,85]]],
 antenna:[[[56,116],[73,137],[65,190],[60,225],[48,202]],[[192,116],[204,143],[199,217],[185,226],[188,171]]],
 braid:[[[36,85],[42,52],[69,38],[78,65],[57,115],[36,128]],[[178,40],[206,49],[220,78],[223,119],[200,137],[201,105]]],
 accessory:[[[44,60],[47,21],[85,6],[112,0],[150,0],[196,10],[216,46],[208,60],[163,39],[129,35],[91,38]]]
};
const al={
 fringe:[[[61,42],[97,31],[125,50],[113,79],[83,112],[52,121],[36,106],[39,73]]],
 antenna:[[[82,91],[104,97],[103,163],[97,218],[84,231],[75,187],[78,138]]],
 side:[[[67,24],[120,17],[176,31],[188,58],[157,98],[103,117],[82,90],[111,56]]],
 braid:[[[112,18],[158,17],[186,38],[214,74],[229,107],[202,133],[178,106],[159,70],[133,45]]],
 bun:[[[152,100],[200,92],[224,111],[237,141],[231,169],[207,188],[164,184],[142,165],[133,136]]],
 accessory:[[[43,43],[58,10],[76,0],[118,12],[143,22],[145,33],[112,25],[88,28],[66,41]]]
};
const ab={
 side:[[[53,55],[80,29],[130,27],[180,37],[204,64],[194,99],[162,117],[102,117],[67,96]]],
 braid:[[[45,78],[78,69],[101,84],[127,102],[153,85],[181,69],[208,83],[210,113],[185,135],[153,131],[127,120],[99,135],[63,123],[42,106]]],
 bun:[[[82,119],[115,106],[154,105],[181,119],[201,146],[194,178],[171,205],[127,215],[92,199],[68,170],[69,143]]],
 antenna:[[[54,127],[66,148],[65,221],[53,220]],[[195,125],[208,148],[210,219],[198,222]]],
 accessory:[[[44,56],[53,21],[79,3],[109,0],[151,0],[191,12],[211,49],[192,45],[157,30],[108,32],[77,44]]]
};
export const PROFILES={
 lucia:{id:'lucia',label:'額に下りる前髪＋左右編み込み＋上部お団子＋下ろした髪',fringe:'flat',mode:'half',halfBun:true,bilateral:true,bunRadius:.16,rearGather:.55,accessory:'金色留め具・紫リボン',sideReversed:false,calibration:{front:[130,10,205],left:[145,9,200],right:[126,9,200],back:[138,10,200]},regions:{front:lf,left:ll,right:lr,back:lb},
 // Six independently reviewed root -> tip paths. Coordinates use image left/right.
 frontGuides:[[[116,10],[111,24],[113,51],[116,76],[121,101],[130,129]],[[91,16],[85,29],[86,48],[91,70],[95,89],[111,115]],[[68,26],[59,43],[58,66],[59,83],[66,99],[69,112]],[[139,10],[144,25],[147,49],[146,72],[139,98],[130,129]],[[163,16],[174,31],[178,46],[174,68],[166,89],[151,109]],[[188,26],[198,43],[201,62],[197,79],[190,95],[185,111]]]},
 altea:{id:'altea',label:'中央分け＋左右編み込み＋低いお団子',fringe:'center',mode:'bun',halfBun:false,bilateral:true,bunRadius:.19,rearGather:1,accessory:'王冠・耳飾り（髪と分離）',sideReversed:true,calibration:{front:[128,37,166],left:[130,27,176],right:[126,27,176],back:[128,38,166]},regions:{front:af,left:al,right:mirror(al),back:ab},
 frontGuides:[[[124,37],[117,42],[111,54],[104,65],[93,79],[77,96]],[[116,39],[103,45],[88,60],[77,77],[67,92],[62,115]],[[97,39],[80,54],[69,70],[58,91],[56,112],[56,136]],[[132,37],[142,44],[148,55],[156,66],[167,80],[181,97]],[[141,39],[153,46],[169,60],[180,77],[190,94],[195,116]],[[160,39],[178,55],[190,70],[199,91],[201,112],[201,136]]]}
};
export function rectFor(w,h,side=512){const s=Math.min(side/w,side/h);return {x:(side-w*s)/2,y:(side-h*s)/2,w:w*s,h:h*s}}
const clamp=(x,l,h)=>Math.max(l,Math.min(h,x));
function signature(image,rect){
 const {width:w,height:h,data}=image,out=[];
 for(let y=0;y<8;y++)for(let x=0;x<8;x++){
  let r=0,g=0,b=0,n=0;
  for(let j=Math.floor(rect.y+y*rect.h/8);j<Math.ceil(rect.y+(y+1)*rect.h/8);j+=2)
  for(let i=Math.floor(rect.x+x*rect.w/8);i<Math.ceil(rect.x+(x+1)*rect.w/8);i+=2){if(i<0||j<0||i>=w||j>=h)continue;const k=(j*w+i)*4;r+=data[k];g+=data[k+1];b+=data[k+2];n++}
  out.push(r/Math.max(1,n),g/Math.max(1,n),b/Math.max(1,n))
 }return out
}
export function recognizeReviewed(refs){
 const distances={},options=[];
 for(const [id,profile] of Object.entries(PROFILES)){
  for(const swapped of [false,true]){
   const map=Object.fromEntries(VIEWS.map(v=>[v,swapped?(v==='left'?'right':v==='right'?'left':v):v]));
   const d={};for(const v of VIEWS){const r=refs[v];if(!r?.high||!r.highRect){d[v]=Infinity;continue}const a=signature(r.high,r.highRect),b=SIGNATURES[id][map[v]];d[v]=a.reduce((s,p,i)=>s+Math.abs(p-b[i]),0)/a.length}
   const score=VIEWS.reduce((s,v)=>s+d[v],0)/4;
   distances[id+(swapped?':swapped':'')]=d;options.push({id,profile,swapped,map,d,score})
  }
 }
 options.sort((a,b)=>a.score-b.score);
 const best=options[0],other=options.find(q=>q.id!==best.id),verified=best.score<=19&&VIEWS.every(v=>best.d[v]<=26)&&other.score-best.score>=8;
 return {profile:verified?best.profile:null,viewMap:best.map,sourceViewSwap:!!best.profile.sideReversed!==best.swapped,distances,method:'four-view reviewed image signature with per-image orientation matching; not general semantic AI',verified};
}
export function reviewedCalibration(profile,refs,map){
 return Object.fromEntries(VIEWS.map(v=>{const r=refs[v].highRect,[x,y,h]=profile.calibration[map?.[v]||v];return [v,{x:(r.x+x*r.w/256)/4,y:(r.y+y*r.h/256)/4,scale:h*r.h/256/4}]}));
}
function inside(x,y,p){let c=false;for(let i=0,j=p.length-1;i<p.length;j=i++){const [a,b]=p[i],[u,v]=p[j];if((b>y)!==(v>y)&&x<(u-a)*(y-b)/(v-b)+a)c=!c}return c}
function accessoryPixel(a,k,id){const r=a[k],g=a[k+1],b=a[k+2];return (id==='lucia'&&b>g+9&&b>r+3&&Math.max(r,g,b)<180)||(r>g+7&&g>b+8&&r-b>23&&g>45)}
export function segmentReviewed(profile,refs,hi,map=null){
 const result={};for(const v of VIEWS){
  const r=refs[v],f=hi[v],{width:w,height:h}=f,rect=r.highRect,labels=new Uint8Array(w*h),count=Object.fromEntries(KINDS.map(k=>[k,0])),a=r.high.data;
  // Native-resolution segmentation is constrained by reviewed visible regions,
  // but accessory color is independent of the old hair mask.
  const regions=profile.regions[map?.[v]||v],priority=['rearFree','side','antenna','fringe','braid','bun'];
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){const i=y*w+x,u=(x-rect.x)/rect.w*256,z=(y-rect.y)/rect.h*256;if(u<0||u>=256||z<0||z>=256)continue;
   let k=0;if(f.mask[i])for(const key of priority)if(regions[key]?.some(p=>inside(u,z,p)))k=K[key];
   if(!k&&profile.id==='lucia'&&regions.bun?.some(p=>inside(u,z,p))){const rr=a[i*4],gg=a[i*4+1],bb=a[i*4+2],mx=Math.max(rr,gg,bb),mn=Math.min(rr,gg,bb);if(mn>65&&mx-mn<42&&bb>=rr-9&&gg>=rr-18)k=K.bun;}
   if(regions.accessory?.some(p=>inside(u,z,p))&&accessoryPixel(a,i*4,profile.id))k=K.accessory;
   labels[i]=k;if(k)count[KINDS[k]]++
  }result[v]={labels,width:w,height:h,count}
 }return result
}
export function reviewedGuides(profile,rect,cal,meta,parts=null,allCal=null,sourceViewSwap=profile.sideReversed){
 const ids=['fringeLeft1','fringeLeft2','fringeLeft3','fringeRight1','fringeRight2','fringeRight3'];
 const depthAt=y=>{if(!parts||!allCal)return null;const values=[];
  for(const v of ['left','right']){const p=parts[v],c=allCal[v],yy=Math.round((c.y+y*c.scale)*4),xs=[];
   for(let j=Math.max(0,yy-3);j<Math.min(p.height,yy+4);j++)for(let x=0;x<p.width;x++)if(p.labels[j*p.width+x]===K.fringe)xs.push(x);
   if(xs.length<6)continue;xs.sort((a,b)=>a-b);const sign=(v==='left'?1:-1)*(sourceViewSwap?-1:1);
   const z=sign*(xs[Math.floor(xs.length*.5)]/4-c.x)/c.scale;if(z>.04&&z<.85)values.push(z);
  }return values.length?values.reduce((a,b)=>a+b,0)/values.length:null};
 return Object.fromEntries(profile.frontGuides.map((line,i)=>[ids[i],{confidence:.85,reviewed:true,depthEstimated:true,points:line.map(([x,y])=>{const nx=((rect.x+x/256*rect.w)/4-cal.x)/cal.scale,ny=((rect.y+y/256*rect.h)/4-cal.y)/cal.scale;return [nx,ny,0,depthAt(ny)]})}]));
}
// Visible component centerline in four views. Occluded depth falls back to
// the scalp route; every control remains an estimate, not hidden ground truth.
export function longPartGuides(parts,cal,sourceViewSwap=false){
 const out={};
 const rowPoints=(p,kind,mid,sign)=>{const rows=[];for(let y=0;y<p.height;y++){const xs=[];for(let x=0;x<p.width;x++)if(p.labels[y*p.width+x]===K[kind]&&sign*(x-mid)>=0)xs.push(x);if(xs.length>=4)rows.push([xs[Math.floor(xs.length/2)],y])}return rows};
 function depth(kind,ny,preferred){const order=preferred==='left'?['left','right']:['right','left'];for(const view of order){const p=parts[view],c=cal[view],row=Math.round((c.y+ny*c.scale)*4),xs=[];for(let y=Math.max(0,row-5);y<Math.min(p.height,row+6);y++)for(let x=0;x<p.width;x++)if(p.labels[y*p.width+x]===K[kind])xs.push(x);if(xs.length<5)continue;xs.sort((a,b)=>a-b);const sign=(view==='left'?1:-1)*(sourceViewSwap?-1:1);return clamp(sign*(xs[Math.floor(xs.length*.5)]/4-c.x)/c.scale,-.80,.8)}return null}
 for(const [kind,view] of [['antenna','front'],['rearFree','back']]){
  const p=parts[view],c=cal[view],flip=view==='back'?-1:1;
  for(const [key,sign] of [['Left',-1],['Right',1]]){const rows=rowPoints(p,kind,c.x*4,sign*flip);if(rows.length<16)continue;
   const lo=rows[Math.floor(rows.length*.05)][1],hi=rows[Math.floor(rows.length*.97)][1];
   const points=Array.from({length:6},(_,i)=>{const y=lo+(hi-lo)*i/5,q=rows.reduce((best,r)=>Math.abs(r[1]-y)<Math.abs(best[1]-y)?r:best,rows[0]),ny=(q[1]/4-c.y)/c.scale,nx=flip*(q[0]/4-c.x)/c.scale;return [nx,ny,0,depth(kind,ny,key.toLowerCase())]});
   out[kind+key]={points,confidence:.8,reviewed:true,depthEstimated:true}
  }
 }return out
}
export function applySourceLengths(profile,settings,parts,cal){
 const m=measurements(parts),rb=m.back[profile.halfBun?'rearFree':'bun'].bounds,ab=m.front.antenna.bounds;
 if(rb)settings.rear.length=clamp((rb[3]/4-cal.back.y)/cal.back.scale,.35,2.5);
 if(ab)settings.antenna.length=clamp((ab[3]/4-cal.front.y)/cal.front.scale,.2,2.5);
}
export function measurements(parts){return Object.fromEntries(VIEWS.map(v=>{const p=parts[v],b=KINDS.map(()=>[Infinity,Infinity,-1,-1]);for(let i=0;i<p.labels.length;i++){const k=p.labels[i];if(!k)continue;const x=i%p.width,y=Math.floor(i/p.width),q=b[k];q[0]=Math.min(q[0],x);q[1]=Math.min(q[1],y);q[2]=Math.max(q[2],x);q[3]=Math.max(q[3],y)}return [v,Object.fromEntries(KINDS.slice(1).map(k=>[k,{pixels:p.count[k],visible:p.count[k]>30,bounds:p.count[k]?b[K[k]]:null}]))]}))}
export function sourceColors(parts,refs){
 const colors={};for(const k of ['fringe','antenna','side','braid','bun','rearFree']){const a=[[],[],[]];for(const v of VIEWS){const p=parts[v],data=refs[v].high.data;for(let i=0;i<p.labels.length;i+=7)if(p.labels[i]===K[k])for(let j=0;j<3;j++)a[j].push(data[i*4+j])}if(a[0].length>25){const rgb=a.map(x=>{x.sort((a,b)=>a-b);return x[Math.floor(x.length/2)]});colors[k]='#'+rgb.map(x=>x.toString(16).padStart(2,'0')).join('')}}return colors
}
export function sourceTopology(profile,settings,global,parts,cal,refs){
 const b=parts.back,bb=refs.back.highRect;let n=0,x=0,y=0;
 for(let j=0;j<b.labels.length;j++)if(b.labels[j]===K.bun){n++;x+=j%b.width;y+=Math.floor(j/b.width)}
 const tieY=n?clamp(1-(y/n/4-cal.back.y)/cal.back.scale,.25,.92):profile.mode==='bun'?.38:.7;
 const tieX=n?clamp(-(x/n/4-cal.back.x)/cal.back.scale*2,-.35,.35):0;
 const selected=global.topologyMode&&global.topologyMode!=='auto'?global.topologyMode:profile.mode;
 if(selected!==profile.mode)throw Error('指定結髪は確認画像と異なります。詳細調整で手動作成してください');
 return {mode:profile.mode,confidence:null,tieY,tieX,provenance:'reviewed-four-view-part-annotations',sourceBraidVerified:profile.bilateral,reviewRequired:true,halfBun:profile.halfBun}
}
export function applyReviewed(profile,settings,global,topology){
 settings.fringe.fringeStyle=profile.fringe;settings.fringe.cut='layered';
 settings.side.braidSides=profile.bilateral;settings.side.gather=.78;settings.side.visible=true;settings.side.length=Math.max(.35,settings.side.length);
 settings.side.braidWidth=.065;settings.side.braidStart=.25;settings.side.braidHeight=clamp(topology.tieY+.18,.55,.91);
 // Part-specific, not character name special cases: these values come from the reviewed profile.
 global.braidLeftWidth=global.braidRightWidth=.065;global.braidLeftEnabled=global.braidRightEnabled=true;
 global.rearGather=profile.rearGather;global.halfBun=profile.halfBun;global.bunRadius=profile.bunRadius;
 global.fringeLeftAngle=global.fringeRightAngle=0;global.fringeLeftCurve=global.fringeRightCurve=0;
 settings.rear.arrange=profile.mode;settings.rear.tieY=settings.side.tieY=topology.tieY;settings.rear.tieX=settings.side.tieX=topology.tieX;
 settings.rear.tieZ=settings.side.tieZ=-1;settings.rear.visible=true;settings.rear.cut='natural';
 if(profile.mode==='bun')settings.rear.length=Math.max(.4,Math.min(.8,settings.rear.length));
 return settings;
}
export function reviewedConstraint(profile,s,g){return s.rear.arrange===profile.mode&&s.fringe.fringeStyle===profile.fringe&&s.side.braidSides&&g.braidLeftEnabled!==false&&g.braidRightEnabled!==false&&!!g.halfBun===profile.halfBun&&s.rear.visible&&s.side.visible&&s.fringe.visible&&s.fringe.length>0&&s.antenna.length>0}
export function labelFor(kind){return K[kind]||0}
