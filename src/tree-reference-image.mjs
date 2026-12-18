import {extractTreeOutline} from './tree-reference-outline.mjs';
// Explicit crop and background calibration; no assumed image scale.
export function measureTreeView(rgba,width,height,crop,background,tolerance=35){
 const {x,y,w,h}=crop;
 if(![x,y,w,h,width,height].every(Number.isInteger)||x<0||y<0||w<2||h<2||x+w>width||y+h>height||rgba.length!==width*height*4)throw Error('Invalid crop');
 if(!Array.isArray(background)||background.length!==3||background.some(v=>!Number.isFinite(v)||v<0||v>255)||!Number.isFinite(tolerance)||tolerance<0)throw Error('Invalid background calibration');
 const mask=new Uint8Array(w*h);
 for(let j=0;j<h;j++)for(let i=0;i<w;i++){const k=((y+j)*width+x+i)*4;mask[j*w+i]=rgba[k+3]>127&&Math.hypot(rgba[k]-background[0],rgba[k+1]-background[1],rgba[k+2]-background[2])>tolerance?1:0;}
 return {...extractTreeOutline(mask,w,h),crop,background,tolerance,units:'normalized-image',metricScale:null};
}
