// Preserve source pixels; alpha is supplied by a calibrated foreground mask.
export function extractTreeTexture(rgba,width,height,crop,{mask=null,sourceId,material}={}){
 const {x,y,w,h}=crop;if(!sourceId||!['bark','leaf'].includes(material)||![x,y,w,h,width,height].every(Number.isInteger)||x<0||y<0||w<1||h<1||x+w>width||y+h>height||rgba.length!==width*height*4||mask&&mask.length!==w*h)throw Error('Invalid texture source');
 const pixels=new Uint8Array(w*h*4);for(let j=0;j<h;j++)for(let i=0;i<w;i++){const k=(j*w+i)*4,s=((y+j)*width+x+i)*4;pixels.set(rgba.subarray(s,s+4),k);if(mask&&!mask[j*w+i])pixels[k+3]=0;}
 return {pixels,width:w,height:h,sourceId,crop,material,colorSpace:'srgb',maps:{baseColor:'observed',normal:'pending',roughness:'pending'},status:'candidate'};
}
