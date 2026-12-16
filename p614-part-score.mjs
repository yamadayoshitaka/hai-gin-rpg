// Independent, visible-part CPU comparison, 256px (source labels at 512).
// Approximate occlusion; not photorealistic rendered IoU or semantic accuracy.
import {VIEWS,KINDS,labelFor} from './p614-part-analysis.mjs';
const N=256;
export function compareParts(groups,meta,cal,parts,swap=false){
 const [cx,top,cz]=meta.center,H=meta.head_height,result={};let sum=0,weight=0;
 for(const v of VIEWS){
  const view=swap?(v==='left'?'right':v==='right'?'left':v):v,c=cal[v],src=parts[v],out=new Uint8Array(N*N),depth=new Float32Array(N*N);depth.fill(-Infinity);
  const proj=(x,y,z)=>{const h=view==='front'?x-cx:view==='back'?cx-x:view==='left'?z-cz:cz-z,d=view==='front'?z-cz:view==='back'?cz-z:view==='left'?cx-x:x-cx;
   return [2*(c.x+h/H*c.scale),2*(c.y+(top-y)/H*c.scale),d,h,top-y]};
  for(const g of Object.values(groups)){const p=g.position;
   for(let i=0;i<g.count;i++){const kind=labelFor(g.strandParts?.[i]);if(!kind)continue;const base=i*25*3;
    for(let j=1;j<25;j++){const k=base+j*3,l=k-3;if(k+2>=p.length)continue;
     const a=proj(p[l],p[l+1],p[l+2]),b=proj(p[k],p[k+1],p[k+2]);
     if(a[2]<0&&b[2]<0&&Math.abs(a[3])<meta.width*.40&&a[4]>.29*H&&a[4]<.85*H)continue;
     const dx=b[0]-a[0],dy=b[1]-a[1],steps=Math.max(1,Math.min(64,Math.ceil(Math.hypot(dx,dy))));
     for(let s=0;s<=steps;s++){const t=s/steps,x=Math.round(a[0]+dx*t),y=Math.round(a[1]+dy*t),z=a[2]+(b[2]-a[2])*t;
      for(let oy=-1;oy<=1;oy++)for(let ox=-1;ox<=1;ox++){const xx=x+ox,yy=y+oy;if(xx<0||xx>=N||yy<0||yy>=N)continue;const idx=yy*N+xx;if(z>=depth[idx]){depth[idx]=z;out[idx]=kind}}
     }
    }
   }
  }
  const counts=KINDS.map(()=>({both:0,miss:0,over:0,source:0}));
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){
   const i=y*N+x,a=src.labels[Math.min(src.height-1,Math.floor((y+.5)*src.height/N))*src.width+Math.min(src.width-1,Math.floor((x+.5)*src.width/N))],b=out[i];
   // Unknown and accessory are explicitly unevaluable, not free points.
   if(a===labelFor('accessory'))continue;
   if(a){counts[a].source++;if(a===b)counts[a].both++;else counts[a].miss++}
   if(b&&a!==b)counts[b].over++;
  }
  const scores={};for(let k=1;k<KINDS.length-1;k++){const q=counts[k];if(q.source<12){scores[KINDS[k]]=null;continue}
   const iou=q.both/Math.max(1,q.both+q.miss+q.over);scores[KINDS[k]]={iou,sourcePixels:q.source,missing:q.miss,excess:q.over};sum+=iou;weight++;
  }
  result[v]=scores;
 }
 return {mean:weight?sum/weight:null,views:result,measuredPartViews:weight,accessory:null,resolution:N,approximate:true}
}
