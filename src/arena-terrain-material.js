import * as T from 'three';
import {tileCanvas} from './shared-stage-assets.js?v=arena747';
// Local, deterministic authored PBR surfaces; no external downloads or API dependencies.
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
const mix=(a,b,t)=>a+(b-a)*t;
const fade=t=>t*t*(3-2*t);
function hash(x,z,s){let v=Math.imul(x+107,374761393)^Math.imul(z+173,668265263)^Math.imul(s+19,1274126177);v=Math.imul(v^(v>>>13),1274126177);return ((v^(v>>>16))>>>0)/4294967295}
function noise(x,z,f,seed){const xx=x*f,zz=z*f,ix=Math.floor(xx),iz=Math.floor(zz),u=fade(xx-ix),v=fade(zz-iz),wrap=n=>((n%f)+f)%f;return mix(mix(hash(wrap(ix),wrap(iz),seed),hash(wrap(ix+1),wrap(iz),seed),u),mix(hash(wrap(ix),wrap(iz+1),seed),hash(wrap(ix+1),wrap(iz+1),seed),u),v)}
const config=id=>/water|river|ice/.test(id)?{relief:.10,rough:.30,variation:14}:/mud/.test(id)?{relief:.26,rough:.62,variation:28}:/stone|cobble|brick|rock|cliff|tile|marble|gravel|crack/.test(id)?{relief:.83,rough:.91,variation:38}:/grass|flower|moss|leaf/.test(id)?{relief:.42,rough:.96,variation:40}:/snow/.test(id)?{relief:.26,rough:.86,variation:13}:{relief:.52,rough:.95,variation:34};
function canvas(size){const c=document.createElement('canvas');c.width=c.height=size;return c}
function surface(id,season,res,variant){const base=tileCanvas(id,season,res,variant),ctx=base.getContext('2d',{willReadFrequently:true}),color=ctx.getImageData(0,0,res,res),height=ctx.createImageData(res,res),rough=ctx.createImageData(res,res),cfg=config(id),seed=[...id+season+variant].reduce((a,b)=>Math.imul(a,31)+b.charCodeAt(0),19);for(let z=0;z<res;z++)for(let x=0;x<res;x++){const i=(z*res+x)*4,u=x/(res-1),v=z/(res-1),large=noise(u,v,3,seed),medium=noise(u,v,11,seed+1),fine=noise(u,v,53,seed+2),grain=hash(x,z,seed+3);const macro=(large-.5)*.65+(medium-.5)*.35,micro=(fine-.5)*.6+(grain-.5)*.4,lum=(color.data[i]*.25+color.data[i+1]*.60+color.data[i+2]*.15)/255,variation=cfg.variation*(macro+micro*.58);
 for(let k=0;k<3;k++)color.data[i+k]=clamp(color.data[i+k]+variation+(k===0?macro*7:k===2?-macro*4:0),0,255);
 const h=clamp(128+cfg.relief*((lum-.45)*148+(medium-.5)*48+(fine-.5)*42+(grain-.5)*12),0,255),r=clamp(255*(cfg.rough+(medium-.5)*.13+(fine-.5)*.07),0,255);
 for(let k=0;k<3;k++){height.data[i+k]=h;rough.data[i+k]=r}height.data[i+3]=rough.data[i+3]=255;
 }ctx.putImageData(color,0,0);const h=canvas(res),r=canvas(res);h.getContext('2d').putImageData(height,0,0);r.getContext('2d').putImageData(rough,0,0);return [base,h,r]}
// Atlas padding avoids filtering adjacent material tiles; all three channels share UVs.
// Keep at most 4096px per channel for Android and use the same quality in duel/roam.
export function makeTerrainAtlas(ids,season){const unique=[...new Set(ids)],variants=2,cols=Math.ceil(Math.sqrt(unique.length*variants)),res=Math.min(512,Math.floor(4096/cols)-8),stride=res+8,size=cols*stride,canvases=[canvas(size),canvas(size),canvas(size)],contexts=canvases.map(c=>c.getContext('2d')),index=new Map();
 unique.forEach((id,i)=>{index.set(id,i*variants);for(let k=0;k<variants;k++){const n=i*variants+k,x=n%cols*stride+4,z=Math.floor(n/cols)*stride+4;surface(id,season,res,k).forEach((c,j)=>{const ctx=contexts[j];ctx.drawImage(c,x,z);ctx.drawImage(c,0,0,1,res,x-4,z,4,res);ctx.drawImage(c,res-1,0,1,res,x+res,z,4,res);ctx.drawImage(c,0,0,res,1,x,z-4,res,4);ctx.drawImage(c,0,res-1,res,1,x,z+res,res,4);for(const [sx,sy,dx,dy] of [[0,0,x-4,z-4],[res-1,0,x+res,z-4],[0,res-1,x-4,z+res],[res-1,res-1,x+res,z+res]])ctx.drawImage(c,sx,sy,1,1,dx,dy,4,4)})}});
 const maps=canvases.map((c,i)=>{const t=new T.CanvasTexture(c);t.colorSpace=i===0?T.SRGBColorSpace:T.NoColorSpace;t.anisotropy=8;t.generateMipmaps=false;t.minFilter=T.LinearFilter;return t});
 const material=new T.MeshStandardMaterial({map:maps[0],bumpMap:maps[1],roughnessMap:maps[2],bumpScale:.085,roughness:1,metalness:0,vertexColors:true,side:T.DoubleSide});
 return {material,resolution:res,channels:3,uv(id,x,z){const n=(index.get(id)??0)+((Math.imul(x+19,73856093)^Math.imul(z+31,19349663))>>>0)%variants,tx=(n%cols*stride+4+.5)/size,ty=(Math.floor(n/cols)*stride+4+.5)/size,du=(res-1)/size;return [tx,1-ty,tx+du,1-ty-du]}};
}
export function terrainTint(x,z,id){const f=.88+.12*Math.sin(x*.21+z*.17)*Math.cos(z*.13-x*.09),green=/grass|flower|moss/.test(id);return [f, f*(green?1.02:1),f*(green?.96:1)]}
