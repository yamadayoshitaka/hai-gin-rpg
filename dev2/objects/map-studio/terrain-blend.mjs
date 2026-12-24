// Shared registered PBR texture atlas. The index grid is derived from the compiled 2D source.
// No generated albedo, per-object IDs, or fallback geometry.
import * as THREE from 'three';
export function terrainBlendMaterial(compiled, materials){
 const ids=[...materials.keys()],n=Math.ceil(Math.sqrt(ids.length));if(ids.length<2||n>4||!compiled?.walkCells||!compiled.width||!compiled.height||!(compiled.cellSizeM>0))return null;
 // Reject stale 2D tile IDs instead of silently rendering them as the first PBR material.
 const lookup=new Map(ids.map((id,i)=>[id,i+1]));
 if(compiled.walkCells.length!==compiled.width*compiled.height||compiled.walkCells.some(cell=>cell?.tile!=null&&!lookup.has(cell.tile)))return null;
 const size=512,inner=480,gutter=16,side=size*n,canvases={};const make=(key,fill,space)=>{
  const canvas=document.createElement('canvas');canvas.width=canvas.height=side;const ctx=canvas.getContext('2d');
  for(const [i,id] of ids.entries()){
   const x=i%n*size,y=Math.floor(i/n)*size,mat=materials.get(id),image=mat[key]?.image;
   ctx.fillStyle=fill(mat);ctx.fillRect(x,y,size,size);
   if(image){ctx.save();ctx.beginPath();ctx.rect(x,y,size,size);ctx.clip();for(let dz=-1;dz<=1;dz++)for(let dx=-1;dx<=1;dx++)ctx.drawImage(image,x+gutter+dx*inner,y+gutter+dz*inner,inner,inner);ctx.restore();}
  }
  const t=new THREE.CanvasTexture(canvas);t.flipY=false;t.colorSpace=space;t.wrapS=t.wrapT=THREE.ClampToEdgeWrapping;t.anisotropy=4;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;canvases[key]=t;return t;
 };
 const map=make('map',m=>'#'+m.color.getHexString(),THREE.SRGBColorSpace),normal=make('normalMap',()=> '#8080ff',THREE.NoColorSpace),rough=make('roughnessMap',m=>'rgb(255,'+Math.round((m.roughness??1)*255)+',0)',THREE.NoColorSpace);
 const data=new Uint8Array(compiled.width*compiled.height*4);
 for(const [i,cell] of compiled.walkCells.entries()){data[i*4]=lookup.get(cell?.tile)||0;data[i*4+3]=255;}
 const index=new THREE.DataTexture(data,compiled.width,compiled.height);index.minFilter=index.magFilter=THREE.NearestFilter;index.generateMipmaps=false;index.needsUpdate=true;
 const mat=new THREE.MeshStandardMaterial({map,normalMap:normal,roughnessMap:rough,roughness:1,metalness:0,normalScale:new THREE.Vector2(.8,.8)});
 mat.onBeforeCompile=shader=>{
  Object.assign(shader.uniforms,{terrainIndex:{value:index},terrainGrid:{value:new THREE.Vector2(compiled.width,compiled.height)},terrainCell:{value:compiled.cellSizeM},terrainAtlas:{value:n}});
  shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 terrainXZ;').replace('#include <begin_vertex>','#include <begin_vertex>\nterrainXZ=position.xz;');
  shader.fragmentShader=shader.fragmentShader.replace('#include <common>',`#include <common>
    varying vec2 terrainXZ;uniform sampler2D terrainIndex;uniform vec2 terrainGrid;uniform float terrainCell;uniform float terrainAtlas;
    float terrainId(vec2 p){return floor(texture2D(terrainIndex,(clamp(p,vec2(0.),terrainGrid-1.)+.5)/terrainGrid).r*255.+.5);}
    vec2 terrainUV(float id){id=max(0.,id-1.);vec2 t=vec2(mod(id,terrainAtlas),floor(id/terrainAtlas));return (t+(fract(terrainXZ/4.)*(480./512.)+16./512.))/terrainAtlas;}
    vec4 terrainTex(sampler2D tex,float id,float fallbackId){vec2 uv=terrainUV(id<.5?fallbackId:id);return texture2D(tex,uv);}
    vec4 terrainSample(sampler2D tex){vec2 coord=terrainXZ/terrainCell-.5,p=floor(coord);vec2 local=fract(coord);float wavex=sin(terrainXZ.y*1.7+sin(terrainXZ.x*.63))*0.11+sin(terrainXZ.y*4.1)*0.035;float wavez=sin(terrainXZ.x*1.9+sin(terrainXZ.y*.71))*0.11+sin(terrainXZ.x*3.7)*0.035;vec2 f=smoothstep(vec2(.18),vec2(.82),local-vec2(wavex,wavez));float own=max(1.,terrainId(floor(terrainXZ/terrainCell)));
    return mix(mix(terrainTex(tex,terrainId(p),own),terrainTex(tex,terrainId(p+vec2(1.,0.)),own),f.x),mix(terrainTex(tex,terrainId(p+vec2(0.,1.)),own),terrainTex(tex,terrainId(p+vec2(1.)),own),f.x),f.y);}
  `);
  shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>','diffuseColor *= terrainSample(map);');
  shader.fragmentShader=shader.fragmentShader.replace('#include <normal_fragment_maps>',THREE.ShaderChunk.normal_fragment_maps.replace(/texture2D\(\s*normalMap\s*,\s*vNormalMapUv\s*\)/g,'terrainSample(normalMap)'));
  shader.fragmentShader=shader.fragmentShader.replace('#include <roughnessmap_fragment>',THREE.ShaderChunk.roughnessmap_fragment.replace(/texture2D\(\s*roughnessMap\s*,\s*vRoughnessMapUv\s*\)/g,'terrainSample(roughnessMap)'));
 };
 mat.customProgramCacheKey=()=> 'dev2-registered-pbr-blend-v5-feathered-edge';
 mat.userData.terrainIndex=index;
 mat.addEventListener('dispose',()=>{index.dispose();map.dispose();normal.dispose();rough.dispose();});
 return mat;
}
