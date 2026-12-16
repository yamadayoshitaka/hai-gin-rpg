// CPU-only bounded candidate scoring. No scene mutation, GPU allocation,
 // or framebuffer reads. The projection is an approximation, not a render.
const V=['front','left','right','back'],N=128,clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export function cpuCompare(groups,meta,cal,analysis,global,settings){
 const [cx,top,cz]=meta.center,H=meta.head_height,pred={},metrics={};let sum=0,weight=0;
 const project=(x,y,z,v)=>v==='front'?[x-cx,top-y,z-cz]:v==='back'?[cx-x,top-y,cz-z]:v==='left'?[z-cz,top-y,cx-x]:[cz-z,top-y,x-cx];
 for(const v of V){
  const pv=global.sourceViewSwap?(v==='left'?'right':v==='right'?'left':v):v;
  const c=cal[v],f=analysis[v],out=new Uint8Array(N*N);pred[v]=out;
  const mark=(x,y)=>{x=Math.round(x);y=Math.round(y);if(x>=1&&x<N-1&&y>=1&&y<N-1){const i=y*N+x;out[i]=out[i-1]=out[i+1]=out[i-N]=out[i+N]=1}};
  for(const g of Object.values(groups)){const p=g.position;
   for(let i=0;i<g.count;i++){const base=i*25*3;for(let j=1;j<25;j++){
    const k=base+j*3,l=k-3;if(k+2>=p.length)continue;
    const a=project(p[l],p[l+1],p[l+2],pv),b=project(p[k],p[k+1],p[k+2],pv);
    const x=c.x+a[0]/H*c.scale,y=c.y+a[1]/H*c.scale,xx=c.x+b[0]/H*c.scale,yy=c.y+b[1]/H*c.scale;
    // Approximate occlusion of the face; rear silhouette outside head remains visible.
    if(a[2]<0&&b[2]<0&&Math.abs(a[0])<meta.width*.40&&a[1]>.29*H&&a[1]<.85*H)continue;
    const dx=xx-x,dy=yy-y,n=Math.max(1,Math.min(32,Math.ceil(Math.hypot(dx,dy))));
    for(let s=0;s<=n;s++)mark(x+dx*s/n,y+dy*s/n);
    if(i%4===0&&j%3===0){const px=Math.round(x),py=Math.round(y);if(px>=0&&px<N&&py>=0&&py<N){const k=(py*N+px)*3,w=f.flow[k+2];if(w>.25){const a=Math.atan2(dy,dx);sum+=(.5+.5*(Math.cos(2*a)*f.flow[k]+Math.sin(2*a)*f.flow[k+1]))*w;weight+=w}}}
   }}
  }
  let both=0,either=0;for(let i=0;i<out.length;i++){if(out[i]&&f.mask[i])both++;if(out[i]||f.mask[i])either++}
  metrics[v]={iou:either?both/either:0};
 }
 const mean=V.reduce((n,v)=>n+metrics[v].iou,0)/4,flow=weight?sum/weight:.5;
 const expected=global.sourceGuides||{};let err=0,n=0;
 for(const g of Object.values(groups))for(const [id,guide] of Object.entries(g.guides||{})){const ref=expected[id];if(!ref)continue;for(let j=1;j<6;j++){const p=guide.control[j],q=ref.points[j];err+=Math.hypot((p[0]-cx)/H-q[0],(top-p[1])/H-q[1]);n++}}
 const curve=n?Math.exp(-err/n*5):null;
 const rear=groups.rear?.count||0,coverage=clamp(rear/Math.max(1,Object.values(groups).reduce((s,g)=>s+g.count,0))/.28,0,1);
 const values={silhouette:mean,flow,curve,rearCoverage:coverage};
 // Unmeasured items are explicitly null rather than awarded a perfect score.
 const weighted=[[mean,.35],[flow,.25],[curve,.25],[coverage,.15]].filter(([v])=>v!==null);
 const objective=weighted.reduce((s,[v,w])=>s+v*w,0)/weighted.reduce((s,[v,w])=>s+w,0);
 return {pred,result:{mean,views:metrics},flow,objective,metrics:{...values,forehead:global.foreheadMeasurement?global.foreheadFitError??null:null,braidTopology:null,color:null,collision:null},approximate:true};
}

