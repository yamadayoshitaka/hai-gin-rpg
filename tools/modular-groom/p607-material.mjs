import {buildHairTextures} from './p607-texture.mjs';
export function createGroomMeshes(THREE,groups,base,{width=512,height=2048}={}){
 const maps=buildHairTextures(width,height);
 const texture=(data,srgb=false)=>{
  const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
  const ctx=canvas.getContext('2d');ctx.putImageData(new ImageData(new Uint8ClampedArray(data),width,height),0,0);
  const t=new THREE.CanvasTexture(canvas);t.flipY=false;
  t.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;
  t.magFilter=THREE.LinearFilter;t.minFilter=THREE.LinearMipmapLinearFilter;
  t.generateMipmaps=true;t.needsUpdate=true;return t;
 };
 const albedo=texture(maps.albedo,true),normal=texture(maps.normal),roughness=texture(maps.roughness);
 const root=new THREE.Group();root.name='P607_ModularHair';
 const materials=[],geometries=[];
 for(const [id,g] of Object.entries({...groups,...(base?{base}:{})})){
  if(!g.position.length)continue;
  if(g.uv.length!==g.position.length/3*2)throw Error('Missing UV: '+id);
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.BufferAttribute(g.position,3));
  geometry.setAttribute('color',new THREE.BufferAttribute(g.color,3));
  geometry.setAttribute('uv',new THREE.BufferAttribute(g.uv,2));
  geometry.setIndex(new THREE.BufferAttribute(g.index,1));geometry.computeVertexNormals();
  const material=new THREE.MeshStandardMaterial({vertexColors:true,side:THREE.DoubleSide,roughness:.65,metalness:0,map:id==='base'?null:albedo,normalMap:id==='base'?null:normal,roughnessMap:id==='base'?null:roughness,alphaTest:id==='base'?0:.35});
  material.name='Hair_'+id;
  const mesh=new THREE.Mesh(geometry,material);mesh.name='Hair_'+id;root.add(mesh);
  materials.push(material);geometries.push(geometry);
 }
 return {root,dispose(){root.removeFromParent();materials.forEach(m=>m.dispose());geometries.forEach(g=>g.dispose());[albedo,normal,roughness].forEach(t=>t.dispose())}};
}
