// P606 source image segmentation and initial hairstyle measurements.
// RGB-only registered hair images: distinguish flat panel/opening colors
// from textured hair; no semantic approval or generated source pixels.
const N=128,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
export function analyzeHair(image,prior=null,useExtracted=false){
 const a=image.data,w=image.width,h=image.height;const count=w*h;
 const lum=new Float32Array(count),texture=new Float32Array(count);
 for(let i=0;i<count;i++)lum[i]=.299*a[i*4]+.587*a[i*4+1]+.114*a[i*4+2];
 const colors=new Map(),pixel=i=>[a[i*4],a[i*4+1],a[i*4+2]],key=c=>c.map(x=>Math.floor(x/12)).join(',');
 const add=(i,weight)=>{const c=pixel(i),k=key(c),r=colors.get(k)||{n:0,c:[0,0,0]};r.n+=weight;for(let j=0;j<3;j++)r.c[j]+=c[j]*weight;colors.set(k,r)};
 for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){const i=y*w+x;texture[i]=(Math.abs(lum[i-1]-lum[i+1])+Math.abs(lum[i-w]-lum[i+w]))*.5}
 // Background samples include panel margins and the opening between the
 // two locks; flat colors frequently occur inside as well as outside.
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){const i=y*w+x;if(x<3||x>=w-3||y<3||y>=h-3)add(i,3);else if(texture[i]<1.1&&((x>w*.40&&x<w*.60&&y>h*.45)||x<w*.12||x>w*.88))add(i,1)}
 const bg=[...colors.values()].sort((x,y)=>y.n-x.n).slice(0,12).filter(x=>x.n>12).map(r=>r.c.map(x=>x/r.n));
 const near=(i)=>Math.min(...bg.map(c=>Math.hypot(a[i*4]-c[0],a[i*4+1]-c[1],a[i*4+2]-c[2])));
 const mask=new Uint8Array(count);for(let i=0;i<count;i++){const x=i%w,y=Math.floor(i/w),d=near(i);if(x<2||x>=w-2||y<2||y>=h-2)continue;if(d>29||d>13&&texture[i]>4.5||d>8&&texture[i]>10)mask[i]=1}
 // Close isolated one-pixel gaps but retain the central face opening.
 const closed=mask.slice();for(let y=2;y<h-2;y++)for(let x=2;x<w-2;x++){let i=y*w+x;if(!mask[i]&&mask[i-1]&&mask[i+1]&&mask[i-w]&&mask[i+w])closed[i]=1}
 // Main component plus nearby attached hair tips. Remove stray labels.
 const seen=new Uint8Array(count),components=[];
 for(let i=0;i<count;i++){if(!closed[i]||seen[i])continue;const q=[i];seen[i]=1;for(let j=0;j<q.length;j++){let p=q[j],x=p%w;for(const v of [x>0?p-1:-1,x<w-1?p+1:-1,p-w,p+w])if(v>=0&&v<count&&closed[v]&&!seen[v]){seen[v]=1;q.push(v)}}components.push(q)}
 components.sort((a,b)=>b.length-a.length);const out=new Uint8Array(count);const big=components[0]||[];for(const i of big)out[i]=1;
 const bounds=m=>{let x0=w,y0=h,x1=-1,y1=-1,n=0;for(let i=0;i<m.length;i++)if(m[i]){const x=i%w,y=(i/w)|0;x0=Math.min(x,x0);x1=Math.max(x,x1);y0=Math.min(y,y0);y1=Math.max(y,y1);n++}return {x0,y0,x1,y1,n}};
 let b=bounds(out);for(const comp of components.slice(1,20))if(comp.length>Math.max(8,b.n*.012)&&comp.some(i=>{const x=i%w,y=(i/w)|0;return x>=b.x0-5&&x<=b.x1+5&&y>=b.y0-4&&y<=b.y1+7}))for(const i of comp)out[i]=1;
 if(useExtracted&&prior){out.set(prior)}
 b=bounds(out);
 if(b.n<count*.035||b.n>count*.87||b.x1-b.x0<12||b.y1-b.y0<15){if(prior){const p=bounds(prior);if(p.n>count*.035&&p.n<count*.87&&p.x1-p.x0>12&&p.y1-p.y0>15){out.set(prior);b=p}else throw Error('髪領域の自動抽出に失敗')}} 
 if(!b.n)throw Error('髪領域なし');
 const rows=[];for(let y=b.y0;y<=b.y1;y++){let lo=w,hi=-1,n=0,s=0;for(let x=b.x0;x<=b.x1;x++)if(out[y*w+x]){lo=Math.min(x,lo);hi=Math.max(x,hi);n++;s+=x}rows.push({y,lo,hi,n,c:n?s/n:(b.x0+b.x1)*.5})}
 const middle=(b.x0+b.x1)*.5,upper=rows.slice(0,Math.max(3,Math.round(rows.length*.45)));
 const upperWidth=Math.max(1,...upper.map(r=>r.hi-r.lo+1));
 const rgb=[0,1,2].map(k=>{const v=[];for(let i=0;i<count;i++)if(out[i]&&texture[i]>2)v.push(a[i*4+k]);v.sort((x,y)=>x-y);return v[Math.floor(v.length*.5)]??180});
 // Hair-only front: center opening marks the end of the fringe. Long
 // side strands and a tapering rear silhouette inform initial lengths.
 let opening=null;for(let y=b.y0+3;y<=b.y1;y++){let gap=0;for(let x=Math.round(middle-upperWidth*.12);x<=Math.round(middle+upperWidth*.12);x++)if(!out[y*w+x])gap++;if(gap>upperWidth*.14){opening=y;break}}
 const middleRows=rows.slice(Math.floor(rows.length*.45),Math.floor(rows.length*.75)),lower=rows.slice(Math.floor(rows.length*.72));
 const tailRatio=lower.reduce((n,r)=>n+Math.max(0,r.hi-r.lo+1),0)/Math.max(1,lower.length)/upperWidth;
 const neckRatio=middleRows.reduce((n,r)=>n+Math.max(0,r.hi-r.lo+1),0)/Math.max(1,middleRows.length)/upperWidth;
 // Multi-scale structure tensor over the actual masked pixels.
 // Tangent orientation is modulo pi; confidence rejects flat pixels.
 const flow=new Float32Array(count*3),edgeProfile=[];
 const mid=(b.x0+b.x1)*.5,span=Math.max(1,b.x1-b.x0);
 let fx=0,fy=0,fw=0;
 for(let y=4;y<h-4;y++)for(let x=4;x<w-4;x++){const i=y*w+x;if(!out[i])continue;let xx=0,xy=0,yy=0;
  for(const radius of [1,2,4])for(let dy=-radius;dy<=radius;dy+=radius)for(let dx=-radius;dx<=radius;dx+=radius){
   const p=i+dy*w+dx;if(p-w<0||p+w>=count||!out[p])continue;
   const gx=lum[p+1]-lum[p-1],gy=lum[p+w]-lum[p-w];xx+=gx*gx;xy+=gx*gy;yy+=gy*gy;
  }
  const conf=Math.hypot(xx-yy,2*xy)/Math.max(1,xx+yy);const theta=.5*Math.atan2(2*xy,xx-yy)+Math.PI*.5;
  flow[i*3]=Math.cos(2*theta);flow[i*3+1]=Math.sin(2*theta);flow[i*3+2]=conf;
  if(y<b.y0+(b.y1-b.y0)*.45&&Math.abs(x-mid)<span*.25){fx+=flow[i*3]*conf;fy+=flow[i*3+1]*conf;fw+=conf}
 }
 // End of upper frontal hair per column, excluding isolated lower locks.
 for(let k=0;k<21;k++){const x=Math.round(mid+span*(k/20-.5)*.33*2);let bottom=-1,gap=0;for(let y=b.y0;y<=Math.min(b.y1,b.y0+(b.y1-b.y0)*.70);y++){if(out[y*w+x]){bottom=y;gap=0}else if(bottom>=0&&++gap>3)break}if(bottom>=0)edgeProfile.push([x,bottom])}
 const edgeMean=edgeProfile.reduce((n,p)=>n+p[1],0)/Math.max(1,edgeProfile.length);
 const edgeVar=Math.sqrt(edgeProfile.reduce((n,p)=>n+(p[1]-edgeMean)**2,0)/Math.max(1,edgeProfile.length))/span;
 const flowAngle=.5*Math.atan2(fy,fx),flowConfidence=Math.hypot(fx,fy)/Math.max(1,fw);
 return {mask:out,bounds:b,rows,upperWidth,opening,rgb,tailRatio,neckRatio,flow,edgeProfile,edgeVar,flowAngle,flowConfidence,width:w,height:h};
}
export function initialFromViews(analysis,meta,settings,global,character){
 const copy=x=>JSON.parse(JSON.stringify(x)),s=copy(settings),g=copy(global),front=analysis.front,back=analysis.back;
 // Estimate head scale from the measured upper hairstyle width and
 // actual scalp width/H. Calibrations are candidates, not known landmarks.
 const cal={};for(const [v,f] of Object.entries(analysis)){
  const ratio=v==='front'||v==='back'?meta.width/meta.head_height:.66;
  const scale=clamp(f.upperWidth/Math.max(.35,ratio+.08),30,180);
  cal[v]={x:(f.bounds.x0+f.bounds.x1)*.5,y:f.bounds.y0+scale*.035,scale};
 }
 const len=(v)=>clamp((analysis[v].bounds.y1-cal[v].y)/cal[v].scale,.28,2.5);
 const fringe=front.opening===null?.38:clamp((front.opening-cal.front.y)/cal.front.scale,.18,.75);
 s.fringe.length=fringe;s.fringe.cut=front.edgeVar>.065?'shaggy':front.edgeVar>.025?'layered':'blunt';s.fringe.fringeStyle=front.edgeVar>.06?'center':front.flowConfidence>.38&&Math.abs(front.flowAngle)<1.05?(front.flowAngle<0?'left':'right'):'center';s.antenna.length=clamp(len('front')*.85,.24,2.5);s.antenna.width=.65;s.antenna.tipTaper=.96;s.antenna.antennaLocks=1;s.side.length=clamp((len('left')+len('right'))*.5,.25,2.5);s.rear.length=len('back');
 if(character!=='lucia'){const c='#'+front.rgb.map(v=>Math.round(v).toString(16).padStart(2,'0')).join('');for(const p of Object.values(s))p.color=p.tip=c}
 const row=front.rows[Math.min(front.rows.length-1,Math.max(0,Math.round(front.rows.length*.25)))],parting=clamp((row.c-(front.bounds.x0+front.bounds.x1)*.5)/Math.max(1,front.upperWidth)*2,-.65,.65);
 const likelyTie=back.tailRatio<.62&&back.neckRatio<.80&&len('back')>.72;
 return {settings:s,global:g,parting,cal,likelyTie};
}

// Compare projected strand tangents with the source structure tensor.
// Low weight: images contain occluded strands and stylized highlights.
export function flowAgreement(groups,analysis,cal,meta){
 const [cx,top,cz]=meta.center,H=meta.head_height;let sum=0,weight=0;
 for(const [id,g] of Object.entries(groups)){const a=g.position,S=25;
  for(let i=0;i<g.count;i+=3)for(let j=3;j<S-1;j+=3){const k=(i*S+j)*6,l=k+6;
   const p=[(a[k]+a[k+3])*.5,(a[k+1]+a[k+4])*.5,(a[k+2]+a[k+5])*.5],q=[(a[l]+a[l+3])*.5,(a[l+1]+a[l+4])*.5,(a[l+2]+a[l+5])*.5];
   for(const v of ['front','left','right','back']){const f=analysis[v],c=cal[v];let x,z,dx;
    if(v==='front'){if(p[2]<cz)continue;x=p[0]-cx;dx=q[0]-p[0]}else if(v==='back'){if(p[2]>cz)continue;x=cx-p[0];dx=p[0]-q[0]}else if(v==='left'){if(p[0]>cx)continue;x=p[2]-cz;dx=q[2]-p[2]}else{if(p[0]<cx)continue;x=cz-p[2];dx=p[2]-q[2]}
    const px=Math.round(c.x+x/H*c.scale),py=Math.round(c.y+(top-p[1])/H*c.scale);if(px<0||px>=f.width||py<0||py>=f.height)continue;
    const k=(py*f.width+px)*3,w=f.flow[k+2];if(w<.25)continue;
    const dy=p[1]-q[1],len=Math.hypot(dx,dy);if(len<1e-6)continue;
    const ang=Math.atan2(dy,dx);sum+=(.5+.5*(Math.cos(2*ang)*f.flow[k]+Math.sin(2*ang)*f.flow[k+1]))*w;weight+=w;
   }
  }
 }
 return weight?sum/weight:.5;
}
