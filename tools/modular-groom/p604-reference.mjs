// P604 reference-driven orthographic matching. No dependency on DOM or Three.
export const VIEWS=['front','left','right','back'];
export const SIZE=128;
export function project(p,view,cal,H,center){
 const [x,y,z]=p,[cx,top,cz]=center;
 const horizontal=view==='front'?x-cx:view==='back'?cx-x:view==='left'?z-cz:cz-z;
 const depth=view==='front'?z-cz:view==='back'?cz-z:view==='left'?cx-x:x-cx;
 return [cal.x+horizontal/H*cal.scale,cal.y+(top-y)/H*cal.scale,depth];
}
export function extractMask(rgba,w,h,samples,tolerance=45){
 const out=new Uint8Array(w*h);if(!samples.length)return out;
 for(let i=0;i<out.length;i++){const k=i*4;if(rgba[k+3]<100)continue;
  const r=rgba[k],g=rgba[k+1],b=rgba[k+2];
  if(samples.some(s=>Math.hypot(r-s[0],g-s[1],b-s[2])<=tolerance))out[i]=1;
 }return out;
}
export function scoreMasks(a,b){let i=0,u=0,over=0,miss=0;for(let k=0;k<a.length;k++){if(a[k]&&b[k])i++;if(a[k]||b[k])u++;if(a[k]&&!b[k])over++;if(!a[k]&&b[k])miss++}return {iou:u?i/u:0,over,miss,intersection:i,union:u}}
export function scoreViews(pred,refs){const scores={};let sum=0,n=0;for(const v of VIEWS){if(!refs[v])continue;const s=scoreMasks(pred[v],refs[v]);scores[v]=s;sum+=s.iou;n++}return {mean:n?sum/n:0,views:scores}}
export function guideFromTwo(back,side,sideName,meta,calBack,calSide){
 if(back.length<2||side.length<2)throw Error('背面と側面で毛束経路を2点以上指定してください');
 // Resample each stroke by normalized arc length, preserving ordered path.
 const resample=(p,n)=>{const d=[0];for(let i=1;i<p.length;i++)d.push(d[i-1]+Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]));if(d.at(-1)<2)throw Error('ガイドが短すぎます');return Array.from({length:n},(_,i)=>{let t=d.at(-1)*i/(n-1),k=1;while(k<d.length-1&&d[k]<t)k++;let f=(t-d[k-1])/Math.max(1e-6,d[k]-d[k-1]);return p[k-1].map((v,j)=>v+(p[k][j]-v)*f)})};
 const a=resample(back,24),b=resample(side,24),[cx,top,cz]=meta.center,H=meta.head_height;let err=0;
 const pts=a.map((p,i)=>{const q=b[i],yb=(p[1]-calBack.y)/calBack.scale,ys=(q[1]-calSide.y)/calSide.scale;err+=Math.abs(yb-ys);return [cx-(p[0]-calBack.x)/calBack.scale*H,top-(yb+ys)*.5*H,cz+(sideName==='left'?1:-1)*(q[0]-calSide.x)/calSide.scale*H]});
 if(err/24>.18)throw Error('背面と側面の経路の高さが合いません。画像位置またはガイドを修正してください');return {points:pts,verticalError:err/24};
}
export function sampleGuide(guide,t){const p=guide?.points;if(!p||p.length<2)return null;let i=Math.max(0,Math.min(p.length-1,t*(p.length-1))),j=Math.min(p.length-2,Math.floor(i));return p[j].map((v,k)=>v+(p[j+1][k]-v)*(i-j))}
