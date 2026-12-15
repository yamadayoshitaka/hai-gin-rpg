import * as T from 'three';
// Repeatable procedural detail maps, shared across all terrain chunks.
export function createGroundTextures(size=512){
 const color=new Uint8Array(size*size*4),normal=new Uint8Array(size*size*4),rough=new Uint8Array(size*size*4),height=new Float32Array(size*size);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){const u=x/size,v=y/size;let h=0;for(const [a,b,k] of [[7,11,.23],[19,5,.18],[43,31,.12],[97,61,.07],[151,103,.035]])h+=Math.sin(2*Math.PI*(a*u+b*v)+Math.cos(2*Math.PI*(b*u-a*v))*.8)*k;height[y*size+x]=h;}
 const byte=v=>Math.round(Math.min(1,Math.max(0,v))*255);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){const i=y*size+x,k=i*4,h=height[i],dx=(height[y*size+(x+1)%size]-height[y*size+(x+size-1)%size])*.9,dy=(height[((y+1)%size)*size+x]-height[((y+size-1)%size)*size+x])*.9,n=Math.hypot(dx,dy,1);color.set([byte(.82+h*.26),byte(.84+h*.25),byte(.79+h*.22),255],k);normal.set([byte(.5-dx/n*.5),byte(.5-dy/n*.5),byte(.5+.5/n),255],k);const r=byte(.8+h*.25);rough.set([r,r,r,255],k);}
 function tex(data,srgb=false){const t=new T.DataTexture(data,size,size,T.RGBAFormat);t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;if(srgb)t.colorSpace=T.SRGBColorSpace;t.needsUpdate=true;return t;}
 return {map:tex(color,true),normalMap:tex(normal),roughnessMap:tex(rough)};
}
