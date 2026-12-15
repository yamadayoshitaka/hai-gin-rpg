// P612 image-driven guide extraction. All coordinates are normalized to
// the existing 128px comparison frame; analysis runs at up to 512px.
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export function traceSource(f,cal,meta){
 const {width:w,height:h,mask,flow,bounds:b}=f,scale=w/128,mid=cal.x*scale,H=cal.scale*scale,top=cal.y*scale;
 const sample=(x,y)=>{x=Math.round(x);y=Math.round(y);if(x<0||x>=w||y<0||y>=h||!mask[y*w+x])return null;const k=(y*w+x)*3;let a=.5*Math.atan2(flow[k+1],flow[k]),dx=Math.cos(a),dy=Math.sin(a);if(dy<0){dx=-dx;dy=-dy}return {dx,dy,conf:flow[k+2]}};
 const traces=[];for(let lane=0;lane<6;lane++){
  const x0=mid+(lane-2.5)*H*.085;let x=x0,y=Math.max(b.y0+2,top+.06*H),path=[],sum=0;
  for(let i=0;i<Math.ceil(H*.65);i++){
   const q=sample(x,y);if(!q){if(path.length>H*.09)break;y+=1;continue}
   path.push([x,y]);sum+=q.conf;const dx=q.conf>.22?clamp(q.dx/Math.max(.24,q.dy),-2.6,2.6):0;
   x+=dx*Math.max(1,scale*.5);y+=Math.max(1,scale*.5);
   if(y>top+.63*H||x<1||x>=w-1)break;
  }
  if(path.length>=6){const points=Array.from({length:6},(_,i)=>path[Math.round(i*(path.length-1)/5)]).map(p=>[(p[0]-mid)/H,(p[1]-top)/H]);traces.push({lane,points,confidence:sum/path.length})}
 }
 const valid=traces.filter(t=>t.confidence>.2),drift=valid.reduce((s,t)=>s+t.points[5][0]-t.points[0][0],0)/Math.max(1,valid.length);
 return {traces,drift,confidence:valid.length/6,style:Math.abs(drift)>.045?(drift<0?'left':'right'):'undetermined'};
}
export function inferGuides(analysis,cal,meta){
 const f=traceSource(analysis.front,cal.front,meta),l=traceSource(analysis.left,cal.left,meta),r=traceSource(analysis.right,cal.right,meta);
 const ids=['fringeLeft3','fringeLeft2','fringeLeft1','fringeRight1','fringeRight2','fringeRight3'],guides={};
 for(const t of f.traces){if(t.confidence<.2)continue;const side=t.lane<3?l:r,profile=side.traces.filter(x=>x.confidence>.2).sort((a,b)=>b.confidence-a.confidence)[0];
  guides[ids[t.lane]]={confidence:t.confidence,points:t.points.map((p,i)=>[p[0],p[1],profile?clamp((profile.points[i][0]-profile.points[0][0])*(t.lane<3?1:-1),-.10,.10):0]),depthEstimated:!profile};
 }
 return {guides,style:f.style,drift:f.drift,confidence:f.confidence,depthStatus:'profile-correspondence-estimated'};
}
// Detect dark eyebrow peaks in exposed skin under the frontal hairline.
// Occluded or low contrast landmarks are never silently treated as truth.
export function estimateForehead(image,mask,cal){
 const w=image.width,h=image.height,a=image.data,S=w/128,H=cal.scale*S,mid=cal.x*S,top=cal.y*S,pairs=[];
 const lum=i=>.299*a[i*4]+.587*a[i*4+1]+.114*a[i*4+2];
 for(const x0 of [mid-H*.17,mid,mid+H*.17]){
  const x=Math.round(x0);if(x<4||x>=w-4)continue;
  let line=-1;for(let y=Math.max(2,Math.round(top+.12*H));y<Math.min(h-4,top+.53*H);y++){let n=0;for(let k=-2;k<=2;k++)n+=mask[y*w+x+k];if(n>=3)line=y;else if(line>=0&&y-line>=Math.max(3,S*2))break}
  if(line<0)continue;
  let best={y:-1,score:0};for(let y=Math.max(line+Math.round(.035*H),Math.round(top+.34*H));y<Math.min(h-5,top+.65*H);y++){let score=0,skin=0;for(let k=-3;k<=3;k++){const i=y*w+x+k;if(mask[i])continue;score+=(lum(i-3*w)+lum(i+3*w))*.5-lum(i);if(a[i*4]>a[i*4+2]+10)skin++}if(skin>=3&&score>best.score)best={y,score}}
  if(best.score<42||best.y-line<.035*H||best.y-line>.27*H)continue;
  pairs.push({hairline:[x/S,line/S],brow:[x/S,best.y/S],confidence:clamp(best.score/200,0,1)});
 }
 return {pairs,confidence:pairs.length===3?Math.min(...pairs.map(p=>p.confidence)):0,source:'estimated-visible-edge-not-occluded-hairline'};
}
