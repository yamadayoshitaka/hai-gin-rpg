// Shared registered PBR texture atlas. The index grid is derived from the compiled 2D source.
// No generated albedo, per-object IDs, or fallback geometry.
import * as THREE from 'three';
export function terrainBlendMaterial(compiled, materials, fixedAssetId=null, sharedAtlas=null){
 const ids=[...materials.keys()].sort(),n=Math.ceil(Math.sqrt(ids.length));if(ids.length<2||n>4||!compiled?.walkCells||!compiled.width||!compiled.height||!(compiled.cellSizeM>0))return null;
 // Reject stale ground IDs. Registered water cells have independent water geometry and intentionally map to index 0, never a substituted ground material.
 const lookup=new Map(ids.map((id,i)=>[id,i+1]));
 if(compiled.walkCells.length!==compiled.width*compiled.height||compiled.walkCells.some(cell=>cell?.tile!=null&&!lookup.has(cell.tile)&&cell?.shape!=='water'))return null;
 const authoredUV=ids.map((id,i)=>compiled.terrainTextureRepeat?.[id]===2?i:null).filter(i=>i!==null);
 const authoredUVCondition=authoredUV.length?authoredUV.map(i=>`id==${i.toFixed(1)}`).join('||'):'false';
 const overlayIndex=lookup.get(compiled.seamOverlayAssetId)??0;
 const straightIndices=(compiled.straightBoundaryAssetIds||[]).map(id=>lookup.get(id)||0).slice(0,4);while(straightIndices.length<4)straightIndices.push(0);
 const fixedIndex=fixedAssetId==null?null:lookup.get(fixedAssetId);if(fixedAssetId!=null&&!fixedIndex)return null;
 const size=512,inner=480,gutter=16,side=size*n,canvases={};const make=(key,fill,space)=>{
  const canvas=document.createElement('canvas');canvas.width=canvas.height=side;const ctx=canvas.getContext('2d');
  for(const [i,id] of ids.entries()){
   const x=i%n*size,y=Math.floor(i/n)*size,mat=materials.get(id),image=mat[key]?.image;
   ctx.fillStyle=fill(mat);ctx.fillRect(x,y,size,size);
   if(image){ctx.save();ctx.beginPath();ctx.rect(x,y,size,size);ctx.clip();for(let dz=-1;dz<=1;dz++)for(let dx=-1;dx<=1;dx++)ctx.drawImage(image,x+gutter+dx*inner,y+gutter+dz*inner,inner,inner);ctx.restore();}
  }
  const t=new THREE.CanvasTexture(canvas);t.flipY=false;t.colorSpace=space;t.wrapS=t.wrapT=THREE.ClampToEdgeWrapping;t.anisotropy=4;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;canvases[key]=t;return t;
 };
 const map=sharedAtlas?.map??make('map',m=>'#'+m.color.getHexString(),THREE.SRGBColorSpace),normal=sharedAtlas?.normalMap??make('normalMap',()=> '#8080ff',THREE.NoColorSpace),rough=sharedAtlas?.roughnessMap??make('roughnessMap',m=>'rgb(255,'+Math.round((m.roughness??1)*255)+',0)',THREE.NoColorSpace);
 const glowFactors=ids.map(id=>{const m=materials.get(id),e=m.emissive,k=m.emissiveIntensity??1;return new THREE.Vector3((e?.r??0)*k,(e?.g??0)*k,(e?.b??0)*k);});
 const hasGlow=glowFactors.some(v=>v.lengthSq()>0);
 const glow=hasGlow?(sharedAtlas?.emissiveMap??make('emissiveMap',()=> '#ffffff',THREE.SRGBColorSpace)):null;
 const data=sharedAtlas?null:new Uint8Array(compiled.width*compiled.height*4);
 if(data)for(const [i,cell] of compiled.walkCells.entries()){data[i*4]=lookup.get(cell?.tile)||0;data[i*4+3]=255;}
 const index=sharedAtlas?.userData.terrainIndex??new THREE.DataTexture(data,compiled.width,compiled.height);if(!sharedAtlas){index.minFilter=index.magFilter=THREE.NearestFilter;index.generateMipmaps=false;index.needsUpdate=true;}
 const mat=new THREE.MeshStandardMaterial({map,normalMap:normal,roughnessMap:rough,roughness:1,metalness:0,normalScale:new THREE.Vector2(.8,.8),...(hasGlow?{emissive:0xffffff,emissiveMap:glow}:{})});
 mat.onBeforeCompile=shader=>{
  Object.assign(shader.uniforms,{terrainIndex:{value:index},terrainGrid:{value:new THREE.Vector2(compiled.width,compiled.height)},terrainCell:{value:compiled.cellSizeM},terrainAtlas:{value:n},overlayTerrainId:{value:overlayIndex},straightTerrainIds:{value:new THREE.Vector4(...straightIndices)}});
  if(hasGlow)for(const [i,v] of glowFactors.entries())shader.uniforms['terrainGlow'+i]={value:v};
  shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 terrainXZ;').replace('#include <begin_vertex>','#include <begin_vertex>\nterrainXZ=position.xz;');
  shader.fragmentShader=shader.fragmentShader.replace('#include <common>',`#include <common>
    varying vec2 terrainXZ;uniform sampler2D terrainIndex;uniform vec2 terrainGrid;uniform float terrainCell;uniform float terrainAtlas;\n    uniform float overlayTerrainId;uniform vec4 straightTerrainIds;
    bool straightTerrain(float id){return id>.5&&(id==straightTerrainIds.x||id==straightTerrainIds.y||id==straightTerrainIds.z||id==straightTerrainIds.w);}
    float terrainId(vec2 p){return floor(texture2D(terrainIndex,(clamp(p,vec2(0.),terrainGrid-1.)+.5)/terrainGrid).r*255.+.5);}
    vec2 terrainUV(float id){id=max(0.,id-1.);vec2 t=vec2(mod(id,terrainAtlas),floor(id/terrainAtlas));vec2 warp=vec2(sin(terrainXZ.y*.19)+sin(terrainXZ.x*.11+terrainXZ.y*.07),cos(terrainXZ.x*.17)+sin(terrainXZ.y*.13-terrainXZ.x*.05))*.28;vec2 repeatUV=(${authoredUVCondition})?fract(terrainXZ/2.):fract((terrainXZ+warp)/4.);vec2 safeUV=clamp(repeatUV,vec2(1./480.),vec2(479./480.));return (t+(safeUV*(480./512.)+16./512.))/terrainAtlas;}
    ${hasGlow?glowFactors.map((_,i)=>`uniform vec3 terrainGlow${i};`).join(' '):''}
    vec3 terrainEmissionFactor(float id){${hasGlow?glowFactors.map((_,i)=>`if(id==${(i+1).toFixed(1)})return terrainGlow${i};`).join(' '):''}return vec3(0.);}
    vec4 terrainTex(sampler2D tex,float id,float fallbackId,bool emission){float resolved=id<.5?fallbackId:id;vec4 c=texture2D(tex,terrainUV(resolved));if(emission)c.rgb*=terrainEmissionFactor(resolved);return c;}
    float terrainCurve(float t,vec2 origin){float envelope=pow(sin(3.14159265*t),2.);return .015+.24*envelope;}
    float curvedTerrainId(vec2 pos){vec2 cell=floor(pos);vec2 uv=fract(pos);float own=terrainId(cell);
      vec2 left=cell-vec2(1.,0.),top=cell-vec2(0.,1.);
      float leftId=terrainId(left),topId=terrainId(top);
      vec2 right=cell+vec2(1.,0.),bottom=cell+vec2(0.,1.);
      float rightId=terrainId(right),bottomId=terrainId(bottom);
      if(straightTerrain(own))return own;
      // Geometry uses the registered priority overlay asset on either side of a
      // transition. Match that exact contour in the PBR material lookup.
      // Four-way junction: priority overlay wins from every direction before
      // ordinary left/top transitions; otherwise corners can expose a lower
      // priority material through a registered overlay.
      if(overlayTerrainId>.5&&own==overlayTerrainId)return own;
      if(overlayTerrainId>.5&&cell.x>0.&&leftId==overlayTerrainId&&!straightTerrain(leftId)&&own!=leftId&&uv.x<terrainCurve(uv.y,left))return leftId;
      if(overlayTerrainId>.5&&cell.y>0.&&topId==overlayTerrainId&&!straightTerrain(topId)&&own!=topId&&uv.y<terrainCurve(uv.x,top))return topId;
      if(overlayTerrainId>.5&&cell.x+1.<terrainGrid.x&&rightId==overlayTerrainId&&!straightTerrain(rightId)&&own!=rightId&&uv.x>1.-terrainCurve(uv.y,cell))return rightId;
      if(overlayTerrainId>.5&&cell.y+1.<terrainGrid.y&&bottomId==overlayTerrainId&&!straightTerrain(bottomId)&&own!=bottomId&&uv.y>1.-terrainCurve(uv.x,cell))return bottomId;
      if(cell.x>0.&&leftId>.5&&!straightTerrain(leftId)&&leftId!=own&&uv.x<terrainCurve(uv.y,left))return leftId;
      if(cell.y>0.&&topId>.5&&!straightTerrain(topId)&&topId!=own&&uv.y<terrainCurve(uv.x,top))return topId;
      return own;}
    vec4 terrainSample(sampler2D tex,bool emission){vec2 cell=terrainXZ/terrainCell;float own=${fixedIndex==null?"curvedTerrainId(cell)":fixedIndex.toFixed(1)};
      vec4 base=terrainTex(tex,own,max(1.,own),emission);
      // Only soften the outermost 8cm of registered straight roads. Keep the
      // cobblestone interior and all collision/placement geometry unchanged.
      if(${fixedIndex==null?"true":"false"}&&straightTerrain(own)){
        vec2 tile=floor(cell),uv=fract(cell);float neighbor=0.,distanceToEdge=1.;
        if(uv.x<distanceToEdge){float id=terrainId(tile-vec2(1.,0.));if(tile.x>0.&&id>.5&&id!=own&&!straightTerrain(id)){neighbor=id;distanceToEdge=uv.x;}}
        if(1.-uv.x<distanceToEdge){float id=terrainId(tile+vec2(1.,0.));if(tile.x+1.<terrainGrid.x&&id>.5&&id!=own&&!straightTerrain(id)){neighbor=id;distanceToEdge=1.-uv.x;}}
        if(uv.y<distanceToEdge){float id=terrainId(tile-vec2(0.,1.));if(tile.y>0.&&id>.5&&id!=own&&!straightTerrain(id)){neighbor=id;distanceToEdge=uv.y;}}
        if(1.-uv.y<distanceToEdge){float id=terrainId(tile+vec2(0.,1.));if(tile.y+1.<terrainGrid.y&&id>.5&&id!=own&&!straightTerrain(id)){neighbor=id;distanceToEdge=1.-uv.y;}}
        float feather=.08/terrainCell;
        if(neighbor>.5&&distanceToEdge<feather){
          float mixAmount=.25*(1.-smoothstep(0.,feather,distanceToEdge));
          base=mix(base,terrainTex(tex,neighbor,neighbor,emission),mixAmount);
        }
      }
      return base;}
    vec4 terrainSample(sampler2D tex){return terrainSample(tex,false);}
  `);
  shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>','diffuseColor *= terrainSample(map);');
  shader.fragmentShader=shader.fragmentShader.replace('#include <normal_fragment_maps>',THREE.ShaderChunk.normal_fragment_maps.replace(/texture2D\(\s*normalMap\s*,\s*vNormalMapUv\s*\)/g,'terrainSample(normalMap)'));
  shader.fragmentShader=shader.fragmentShader.replace('#include <roughnessmap_fragment>',THREE.ShaderChunk.roughnessmap_fragment.replace(/texture2D\(\s*roughnessMap\s*,\s*vRoughnessMapUv\s*\)/g,'terrainSample(roughnessMap)'));
  if(hasGlow)shader.fragmentShader=shader.fragmentShader.replace('#include <emissivemap_fragment>','totalEmissiveRadiance *= terrainSample(emissiveMap,true).rgb;');
  mat.userData.terrainShaderCompiled={version:'v20-registered-emission',hasWarp:shader.fragmentShader.includes('fract((terrainXZ+warp)/4.)'),hasAtlas:shader.fragmentShader.includes('terrainSample(map)'),hasTerrainIndex:shader.fragmentShader.includes('uniform sampler2D terrainIndex')};
 };
 mat.customProgramCacheKey=()=> 'dev2-registered-pbr-v20-registered-emission-'+(fixedIndex??'ground')+'-uv-'+authoredUV.join(',')+'-ids-'+ids.length+'-glow-'+hasGlow;
 mat.userData.terrainIndex=index;
 if(!sharedAtlas)mat.addEventListener('dispose',()=>{index.dispose();map.dispose();normal.dispose();rough.dispose();glow?.dispose();});
 return mat;
}
