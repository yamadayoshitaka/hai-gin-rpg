// Derive approximate normal/roughness maps from source luminance, not measured material properties.
export function deriveTreePbr(texture,{strength=1,roughness=.8}={}){
 const {pixels,width:w,height:h}=texture;if(!Number.isInteger(w)||!Number.isInteger(h)||w<1||h<1||pixels.length!==w*h*4||!Number.isFinite(strength)||strength<0||!Number.isFinite(roughness)||roughness<0||roughness>1)throw Error('Invalid material input');
 const normal=new Uint8Array(w*h*4),rough=new Uint8Array(w*h*4);
 const lum=(x,y)=>{const i=(Math.max(0,Math.min(h-1,y))*w+Math.max(0,Math.min(w-1,x)))*4;return (.2126*pixels[i]+.7152*pixels[i+1]+.0722*pixels[i+2])/255};
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){const i=(y*w+x)*4,dx=(lum(x+1,y)-lum(x-1,y))*strength,dy=(lum(x,y+1)-lum(x,y-1))*strength,n=Math.hypot(dx,dy,1);normal.set([Math.round(127.5*(1-dx/n)),Math.round(127.5*(1+dy/n)),Math.round(127.5*(1+1/n)),255],i);const r=Math.round(roughness*255);rough.set([r,r,r,255],i);}
 return {baseColor:pixels,normal,roughness:rough,width:w,height:h,sourceId:texture.sourceId,provenance:{baseColor:'source-pixels',normal:'inferred-luminance-gradient',roughness:'configured-constant'},status:'candidate'};
}
