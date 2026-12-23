// Commercially self-contained procedural tile textures; no third-party image licensing.
// One reusable 256x256 canvas per tile material. Generated at runtime, not per map cell.
export const TERRAIN_TEXTURE_IDS=['grass','soil','sand','rock','snow','water','road','slope','steps','cliff','rock-detail','waterfall','boundary'];
const palettes={
 grass:['#526d37','#789b50','#9bb66c'],soil:['#57402c','#866044','#ae8661'],
 sand:['#aa9568','#d8c49a','#f0dcb0'],rock:['#4e5555','#777d79','#a0a6a1'],
 snow:['#c6d8df','#e8eff2','#ffffff'],water:['#1d5975','#397e9c','#85c4d5'],
 road:['#676b69','#969a93','#b8b9ad'],slope:['#4c6b3a','#749754','#a0ad6a'],
 steps:['#656560','#97958b','#c1b9a8'],cliff:['#444b4b','#777b76','#a6a398'],
 'rock-detail':['#454c4b','#737975','#a2a5a0'],waterfall:['#4a98b3','#a4d9e5','#e7f8f9'],
 boundary:['#5d5146','#817362','#ac9980']
};
function rand(seed){let s=seed>>>0;return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296;};}
export function drawTerrainTexture(id,ctx,size=256){
 if(!palettes[id])throw Error('unknown terrain texture '+id);
 const r=rand([...id].reduce((n,c)=>Math.imul(n,31)+c.charCodeAt(0),2166136261)),colors=palettes[id];
 ctx.fillStyle=colors[1];ctx.fillRect(0,0,size,size);
 // Seamless multiscale color variation: periodic value noise wraps on both axes.
 // A single CPU generation per material; no per-frame texture processing.
 const rgb=hex=>[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16));
 const shades=colors.map(rgb),seed=[...id].reduce((n,c)=>Math.imul(n,33)^c.charCodeAt(0),5381)>>>0;
 const hash=(x,y)=>{let v=(seed^Math.imul(x,374761393)^Math.imul(y,668265263))>>>0;v=Math.imul(v^(v>>>13),1274126177);return ((v^(v>>>16))>>>0)/4294967295;};
 const noise=(x,y,n)=>{const u=x*n/size,v=y*n/size,ix=Math.floor(u),iy=Math.floor(v),a=u-ix,b=v-iy;
  const sx=a*a*(3-2*a),sy=b*b*(3-2*b),h=(dx,dy)=>hash((ix+dx)%n,(iy+dy)%n);
  return (h(0,0)*(1-sx)+h(1,0)*sx)*(1-sy)+(h(0,1)*(1-sx)+h(1,1)*sx)*sy;};
 const base=ctx.createImageData(size,size);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  const v=.55*noise(x,y,4)+.3*noise(x,y,12)+.15*noise(x,y,32);
  const t=Math.max(0,Math.min(1,v*1.7-.35)),lo=t<.5?shades[0]:shades[1],hi=t<.5?shades[1]:shades[2],w=t<.5?t*2:(t-.5)*2,p=(y*size+x)*4;
  for(let c=0;c<3;c++)base.data[p+c]=Math.round(lo[c]*(1-w)+hi[c]*w);
  base.data[p+3]=255;
 }
 ctx.putImageData(base,0,0);
 const dots=id==='sand'||id==='snow'?1800:1100;
 for(let i=0;i<dots;i++){
  const x=r()*size,y=r()*size,rad=(id==='rock'||id==='cliff'?2:1.4)+r()*3;
  ctx.fillStyle=colors[r()<.55?0:2];ctx.globalAlpha=.12+r()*.4;
  ctx.beginPath();ctx.ellipse(x,y,rad,rad*(.3+r()*.7),r()*6.28,0,6.283);ctx.fill();
 }
 ctx.globalAlpha=1;
 if(['road','steps'].includes(id)){
  ctx.strokeStyle='#414645';ctx.globalAlpha=.65;ctx.lineWidth=2;
  const rows=4;for(let j=0;j<=rows;j++){const y=j*size/rows;ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(size,y);ctx.stroke();}
  for(let j=0;j<rows;j++)for(let i=0;i<4;i++){const x=(i+(j%2)*.5)*size/4;ctx.beginPath();ctx.moveTo(x,j*size/rows);ctx.lineTo(x,(j+1)*size/rows);ctx.stroke();}
  ctx.globalAlpha=1;
 }
 if(['rock','cliff','rock-detail','boundary'].includes(id)){
  ctx.strokeStyle=colors[0];ctx.lineWidth=1.5;ctx.globalAlpha=.6;
  for(let i=0;i<16;i++){const x=r()*size,y=r()*size;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+6+r()*18,y+4+r()*16);ctx.stroke();}
  ctx.globalAlpha=1;
 }
 if(id==='water'||id==='waterfall'){
  ctx.strokeStyle=colors[2];ctx.lineWidth=1.6;ctx.globalAlpha=.4;
  for(let i=0;i<20;i++){const y=r()*size,x=r()*size;ctx.beginPath();ctx.moveTo(x,y);ctx.quadraticCurveTo(x+10,y-3,x+23,y);ctx.stroke();}
  ctx.globalAlpha=1;
 }
 // Material-specific microstructure: deterministic, tileable-looking detail without image downloads.
 if(['grass','slope'].includes(id)){
  for(let i=0;i<1700;i++){const x=r()*size,y=r()*size,len=2+r()*7;
   ctx.strokeStyle=colors[r()<.72?0:2];ctx.globalAlpha=.2+r()*.45;ctx.lineWidth=.5+r()*.6;
   ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+(r()-.5)*3,y-len);ctx.stroke();
  }
 }else if(['soil','sand','snow'].includes(id)){
  for(let i=0;i<650;i++){const x=r()*size,y=r()*size;
   ctx.strokeStyle=colors[r()<.6?0:2];ctx.globalAlpha=.13+r()*.22;ctx.lineWidth=.4+r()*.8;
   ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+1+r()*4,y+(r()-.5)*2);ctx.stroke();
  }
 }else if(['rock','cliff','rock-detail','boundary'].includes(id)){
  for(let i=0;i<150;i++){const x=r()*size,y=r()*size,dx=4+r()*16;
   ctx.strokeStyle=r()<.55?colors[0]:colors[2];ctx.globalAlpha=.2+r()*.35;ctx.lineWidth=.5+r()*1.2;
   ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+dx,y+(r()-.5)*9);ctx.lineTo(x+dx+4,y+(r()-.5)*15);ctx.stroke();
  }
 }
 // Fine stratification and weathering: generated once per shared texture.
 if(['rock','cliff','rock-detail'].includes(id)){
  for(let i=0;i<48;i++){
   let x=r()*size,y=r()*size;const length=10+r()*38;
   ctx.beginPath();ctx.moveTo(x,y);
   for(let j=1;j<=4;j++)ctx.lineTo(x+length*j/4,y+Math.sin(j*1.7+i)*2+(r()-.5)*5);
   ctx.strokeStyle=r()<.55?colors[0]:colors[2];ctx.lineWidth=.45+r()*1.1;ctx.globalAlpha=.12+r()*.2;ctx.stroke();
  }
 }else if(['grass','slope'].includes(id)){
  for(let i=0;i<260;i++){
   const x=r()*size,y=r()*size,rad=1+r()*3;
   ctx.fillStyle=r()<.5?colors[0]:colors[2];ctx.globalAlpha=.08+r()*.14;
   ctx.beginPath();ctx.ellipse(x,y,rad,rad*.45,r()*6.28,0,Math.PI*2);ctx.fill();
  }
 }
 ctx.globalAlpha=1;
}
export function createTerrainTextures(THREE){
 const result=new Map();
 for(const id of TERRAIN_TEXTURE_IDS){
  const canvas=document.createElement('canvas');canvas.width=canvas.height=256;
  drawTerrainTexture(id,canvas.getContext('2d'));
  const texture=new THREE.CanvasTexture(canvas);
  texture.wrapS=texture.wrapT=THREE.RepeatWrapping;
  texture.colorSpace=THREE.SRGBColorSpace;
  texture.anisotropy=2;
  texture.generateMipmaps=true;
  texture.minFilter=THREE.LinearMipmapLinearFilter;
  texture.magFilter=THREE.LinearFilter;
  // Derive a compact tangent-space normal map from the same deterministic height detail.
  // This avoids third-party assets and shares one texture per material, not per tile.
  if(id!=='water'&&id!=='waterfall'){
   const source=canvas.getContext('2d').getImageData(0,0,256,256).data;
   const normalCanvas=document.createElement('canvas');normalCanvas.width=normalCanvas.height=256;
   const nctx=normalCanvas.getContext('2d'),pixels=nctx.createImageData(256,256);
   const luminance=(x,y)=>{const p=((y+256)%256*256+(x+256)%256)*4;return (source[p]*.2126+source[p+1]*.7152+source[p+2]*.0722)/255;};
   const strength=id==='snow'?.55:id==='sand'?.9:2;
   for(let y=0;y<256;y++)for(let x=0;x<256;x++){
    const dx=(luminance(x+1,y)-luminance(x-1,y))*strength;
    const dy=(luminance(x,y+1)-luminance(x,y-1))*strength;
    const len=Math.hypot(dx,dy,1),p=(y*256+x)*4;
    pixels.data[p]=Math.round(127.5*(1-dx/len));
    pixels.data[p+1]=Math.round(127.5*(1-dy/len));
    pixels.data[p+2]=Math.round(127.5*(1+1/len));
    pixels.data[p+3]=255;
   }
   nctx.putImageData(pixels,0,0);
   const normal=new THREE.CanvasTexture(normalCanvas);
   normal.wrapS=normal.wrapT=THREE.RepeatWrapping;
   normal.anisotropy=2;normal.generateMipmaps=true;
   normal.minFilter=THREE.LinearMipmapLinearFilter;
   normal.magFilter=THREE.LinearFilter;
   result.set(id+':normal',normal);
  }
  result.set(id,texture);
 }
 return result;
}
