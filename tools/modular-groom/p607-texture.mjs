// RGBA maps in strand UV space; U across ribbon, V root to tip.
export function buildHairTextures(width=512,height=2048){
 if(!Number.isInteger(width)||!Number.isInteger(height)||width<16||height<16||width>4096||height>4096)throw Error('Invalid texture dimensions');
 const albedo=new Uint8Array(width*height*4),normal=new Uint8Array(albedo.length),roughness=new Uint8Array(albedo.length);
 const clamp=x=>Math.max(0,Math.min(1,x));
 function relief(u,v){return .45*Math.sin(u* Math.PI*2*13+.35*Math.sin(v*9))+.22*Math.sin(u*Math.PI*2*31+v*3)+.12*Math.sin(u*Math.PI*2*67-v*4)}
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
 const u=(x+.5)/width,v=(y+.5)/height,i=(y*width+x)*4,h=relief(u,v);
 const dx=(relief(u+1/width,v)-relief(u-1/width,v))*width*.002;
 const dy=(relief(u,v+1/height)-relief(u,v-1/height))*height*.002;
 const n=Math.hypot(dx,dy,1),shade=Math.round(255*clamp(.86+.13*h));
 const alpha=Math.round(255*clamp(Math.min(u,1-u)*30));
 albedo.set([shade,shade,shade,alpha],i);
 normal.set([Math.round(127.5*(1-dx/n)),Math.round(127.5*(1-dy/n)),Math.round(127.5*(1+1/n)),255],i);
 const rough=Math.round(255*clamp(.48+.13*h));roughness.set([rough,rough,rough,255],i);
 }
 return {width,height,albedo,normal,roughness};
}
