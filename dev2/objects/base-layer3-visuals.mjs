// The existing registered lightweight foliage visual profiles, shared per sector.
// Atlas generation is reused from DEV2's registered walker, not new placement data.
import * as THREE from 'three';
const proceduralFoliageVisuals=new Map();
function profileVisual(item){
 let visual=proceduralFoliageVisuals.get(item.renderProfile);
 if(item.renderProfile==='lowpoly_rock_instanced_v1'){
   if(!visual){
    const geometry=new THREE.IcosahedronGeometry(.65,0);
    geometry.scale(1,.58,.85);
    // One tiny shared stone albedo with mineral grain; vertex tint varies
    // per instance, without extra geometry, materials or draw calls.
    const stoneCanvas=document.createElement('canvas');
    stoneCanvas.width=stoneCanvas.height=128;
    const stone=stoneCanvas.getContext('2d'),image=stone.createImageData(128,128);
    let stoneSeed=0x7a3d8e19;
    const stoneRand=()=>((stoneSeed=(Math.imul(stoneSeed,1664525)+1013904223)>>>0)/4294967296);
    for(let p=0;p<128*128;p++){
     const x=p%128,y=(p/128)|0;
     const grain=(stoneRand()-.5)*39,vein=Math.sin(x*.16+y*.07)*7+Math.sin(x*.047-y*.13)*5;
     const shade=114+grain+vein;
     image.data[p*4]=Math.max(0,Math.min(255,shade+3));
     image.data[p*4+1]=Math.max(0,Math.min(255,shade+2));
     image.data[p*4+2]=Math.max(0,Math.min(255,shade-8));
     image.data[p*4+3]=255;
    }
    stone.putImageData(image,0,0);
    const stoneTexture=new THREE.CanvasTexture(stoneCanvas);
    stoneTexture.colorSpace=THREE.SRGBColorSpace;
    stoneTexture.generateMipmaps=true;stoneTexture.minFilter=THREE.LinearMipmapLinearFilter;
    const material=new THREE.MeshStandardMaterial({map:stoneTexture,color:0xffffff,roughness:.97,metalness:0,flatShading:true});
    visual={geometry,material};
    proceduralFoliageVisuals.set(item.renderProfile,visual);
   }

 }else if(item.renderProfile?.startsWith('crossed_alpha_')&&item.renderProfile.endsWith('_instanced_v1')){
   if(!visual){
    const isGrass=item.renderProfile.includes('grass'),isFlower=item.renderProfile.includes('flower'),isShrub=item.renderProfile.includes('shrub');
    const isTree=!isGrass&&!isFlower&&!isShrub;
    const side=isTree?512:256,foliageCanvas=document.createElement('canvas');
    foliageCanvas.width=side;foliageCanvas.height=side;
    const ctx=foliageCanvas.getContext('2d');ctx.clearRect(0,0,side,side);
    // Deterministic leaf silhouette atlas: shaded leaf clusters, thin woody twigs,
    // irregular canopy edge and clear alpha gaps. Texel detail replaces polygons.
    let seed=0x9e3779b9;
    const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
    ctx.save();ctx.scale(side/512,side/512);
    if(isTree){
     ctx.strokeStyle='rgba(60,44,29,.84)';ctx.lineCap='round';
     for(let b=0;b<38;b++){
      const x=256+(rand()-.5)*190,y=385-rand()*220;
      ctx.lineWidth=1.3+rand()*3;ctx.beginPath();ctx.moveTo(256,494);
      ctx.quadraticCurveTo(255+(x-256)*.35,345,x,y);ctx.stroke();
     }
    }
    const palette=isFlower?['#6a8d47','#829b51','#56783a','#a0a96a']:isGrass?['#385e30','#587b3c','#86a253','#a8b36b','#486a35','#9fae67']:isShrub?['#254b2d','#3d6036','#537647','#718e55','#294d30','#8a9d62']:['#203e26','#315332','#3d673e','#50774a','#668b56','#8da66e','#2a512d'];
    const count=isTree?1000:isGrass?420:isFlower?170:330;
    for(let k=0;k<count;k++){
     // Three overlapping canopy lobes produce a nonrectangular outline;
     // near silhouettes stay detailed without alpha-blended foliage sorting.
     const lobe=k%3;
     const centerX=isTree?[192,266,327][lobe]:256;
     const centerY=isTree?[239,187,254][lobe]:275;
     const radiusX=isTree?[117,142,113][lobe]:160;
     const radiusY=isTree?[139,146,126][lobe]:177;
     const a=rand()*Math.PI*2,r=Math.sqrt(rand());
     const px=centerX+Math.cos(a)*radiusX*r,py=centerY+Math.sin(a)*radiusY*r;
     const leafLength=isTree?6+rand()*10:isGrass?15+rand()*23:isShrub?5+rand()*10:6+rand()*8;
     const leafWidth=isTree?2.8+rand()*5.2:isGrass?1.4+rand()*2.5:3+rand()*4;
     ctx.save();ctx.translate(px,py);ctx.rotate(a+rand()*2.2-1.1);
     const leafColor=palette[Math.floor(rand()*palette.length)];
     ctx.fillStyle=leafColor;
     ctx.beginPath();ctx.moveTo(-leafLength*.72,0);
     ctx.quadraticCurveTo(-leafLength*.15,-leafWidth*1.45,leafLength*.82,-leafWidth*.14);
     ctx.quadraticCurveTo(leafLength*.9,leafWidth*.43,leafLength*.66,leafWidth*.59);
     ctx.quadraticCurveTo(-leafLength*.1,leafWidth*1.27,-leafLength*.72,0);ctx.fill();
     // Bake directional micro-shading and fine midrib detail into the same
     // alpha-cutout texture. No new transparent planes or material passes.
     ctx.save();ctx.clip();
     const shade=ctx.createLinearGradient(-leafLength*.5,-leafWidth,leafLength*.8,leafWidth);
     shade.addColorStop(0,'rgba(8,24,8,.34)');
     shade.addColorStop(.48,'rgba(255,249,196,.12)');
     shade.addColorStop(1,'rgba(7,24,11,.24)');
     ctx.fillStyle=shade;ctx.fillRect(-leafLength,-leafWidth*2,leafLength*2.2,leafWidth*4);
     if(k%3===0){
      ctx.strokeStyle='rgba(221,226,165,.42)';ctx.lineWidth=.65;
      ctx.beginPath();ctx.moveTo(-leafLength*.48,.1);ctx.quadraticCurveTo(0,-leafWidth*.2,leafLength*.55,0);ctx.stroke();
     }
     ctx.restore();
     ctx.restore();
    }
    if(isFlower){
     // Flower heads sit on fine stems; avoid rectangular blobs of leaves.
     // All detail is baked into one 256px alpha-tested atlas per master.
     const blossomColors=['#f8e8ef','#f2d47e','#e4b8e2','#f9f4e5','#bfa9e5'];
     for(let bloom=0;bloom<42;bloom++){
      const cx=42+rand()*428,cy=70+rand()*280,r=5+rand()*5;
      const stemEnd=475+rand()*28;
      ctx.strokeStyle=['#426b3a','#668448','#526f38'][bloom%3];
      ctx.lineWidth=1.4+rand()*1.3;
      ctx.beginPath();ctx.moveTo(cx,cy+3);
      ctx.quadraticCurveTo(cx+(rand()-.5)*38,(cy+stemEnd)*.5,cx+(rand()-.5)*18,stemEnd);ctx.stroke();
      ctx.fillStyle=blossomColors[bloom%blossomColors.length];
      for(let petal=0;petal<5;petal++){
       const a=petal*Math.PI*2/5;
       ctx.beginPath();ctx.ellipse(cx+Math.cos(a)*r*.9,cy+Math.sin(a)*r*.9,r*.78,r*.57,a,0,Math.PI*2);ctx.fill();
      }
      ctx.fillStyle='#dfb24d';ctx.beginPath();ctx.arc(cx,cy,r*.36,0,Math.PI*2);ctx.fill();
     }
    }
    ctx.restore();
    const foliageTexture=new THREE.CanvasTexture(foliageCanvas);
    foliageTexture.colorSpace=THREE.SRGBColorSpace;
    foliageTexture.anisotropy=2;
    foliageTexture.generateMipmaps=true;foliageTexture.minFilter=THREE.LinearMipmapLinearFilter;
    const foliageMaterial=new THREE.MeshStandardMaterial({
     map:foliageTexture,alphaTest:.43,side:THREE.DoubleSide,
     depthWrite:true,roughness:.87,metalness:0
    });
    // Single tiny reusable bark albedo. Longitudinal grooves replace a flat
    // brown cylinder; no external downloads, per-tree texture, or draw calls.
    const barkCanvas=document.createElement('canvas');
    barkCanvas.width=128;barkCanvas.height=256;
    const bark=barkCanvas.getContext('2d');
    bark.fillStyle='#574635';bark.fillRect(0,0,128,256);
    let barkSeed=0x12f8a0;
    const barkRand=()=>((barkSeed=(Math.imul(barkSeed,1664525)+1013904223)>>>0)/4294967296);
    for(let i=0;i<390;i++){
     const bx=barkRand()*128,by=barkRand()*256,thick=.3+barkRand()*2;
     bark.strokeStyle=['#382e29','#75624b','#46362d','#847052','#594b3c'][i%5];
     bark.lineWidth=thick;bark.beginPath();bark.moveTo(bx,by);
     bark.bezierCurveTo(bx-4+barkRand()*8,by+9,bx-4+barkRand()*8,by+24,bx+(barkRand()-.5)*8,by+38);
     bark.stroke();
    }
    const barkTexture=new THREE.CanvasTexture(barkCanvas);barkTexture.colorSpace=THREE.SRGBColorSpace;
    barkTexture.generateMipmaps=true;barkTexture.minFilter=THREE.LinearMipmapLinearFilter;
    barkTexture.anisotropy=2;
    const trunkMaterial=new THREE.MeshStandardMaterial({map:barkTexture,roughness:.98,metalness:0});
    const crown=new THREE.PlaneGeometry(isGrass?.55:isFlower?.85:isShrub?2.2:7,isGrass?.8:isFlower?1.05:isShrub?2.4:9);
    crown.translate(0,isGrass?.4:isFlower?.53:isShrub?1.3:7.5,0);
    // Low-poly tapered trunk: 6 radial sides instead of flat blocky 3 sides.
    const trunk=new THREE.CylinderGeometry(isShrub?.08:.15,isShrub?.14:.32,isShrub?1.2:5,6);
    trunk.translate(0,isShrub?.6:2.5,0);
    visual={foliageMaterial,trunkMaterial,crown,trunk,planes:isGrass||isFlower?3:4};
    proceduralFoliageVisuals.set(item.renderProfile,visual);

   }

 }
 return visual;
}
const stableIndex=(ref,n)=>{let h=2166136261;for(const c of JSON.stringify(ref)){h=Math.imul(h^c.charCodeAt(0),16777619);}return(h>>>0)%n;};
function siteVariation(item,site){
 const list=item.visualVariants;
 return Array.isArray(list)&&list.length?list[stableIndex(site.placementRef,list.length)]:{};
}
// Sector-scale review LOD: preserve the primary alpha plane and all trunks;
// hide only redundant crossed foliage planes at larger camera distances.
export function updateProceduralLod(meshes,distance){
 if(!Array.isArray(meshes)||!Number.isFinite(distance)||distance<0)throw Error('INVALID_LAYER3_LOD');
 const tier=distance<180?0:distance<480?1:2;
 for(const mesh of meshes){
  mesh.visible=mesh.userData.layer3LodPlane===0||mesh.userData.layer3LodPlane===3||
   (tier===0||tier===1&&mesh.userData.layer3LodPlane===1);
 }
 return tier;
}
export function addProceduralInstances(scene,item,batch,height,lodMeshes){
 if(lodMeshes!==undefined&&!Array.isArray(lodMeshes))throw Error('INVALID_LAYER3_LOD_TARGET');
 if(!Array.isArray(batch)||typeof height!=='function')throw Error('INVALID_LAYER3_BATCH');
 if(batch.length===0)return true;
 // Reject invalid placement data before allocating GPU instance buffers.
 const siteHeights=new Float64Array(batch.length);
 const siteVariants=new Array(batch.length);
 const siteFactors=new Float32Array(batch.length);
 for(let siteIndex=0;siteIndex<batch.length;siteIndex++){
  const site=batch[siteIndex];
  if(!site||![site.x,site.z,site.scale,site.rotationY].every(Number.isFinite)||site.scale<=0)throw Error('INVALID_LAYER3_SITE');
  const y=height(site.x,site.z);
  if(!Number.isFinite(y))throw Error('INVALID_LAYER3_TERRAIN_HEIGHT');
  siteHeights[siteIndex]=y;
  const variant=siteVariation(item,site);
  siteVariants[siteIndex]=variant;
  siteFactors[siteIndex]=site.scale*(Number.isFinite(variant.scale)&&variant.scale>0?variant.scale:1);
 }
 const visual=profileVisual(item);if(!visual)return false;
 const matrix=new THREE.Matrix4(),rotation=new THREE.Quaternion(),position=new THREE.Vector3(),scale=new THREE.Vector3(),up=new THREE.Vector3(0,1,0);
 const rock=item.renderProfile==='lowpoly_rock_instanced_v1';
 const num=rock?1:visual.planes;
 for(let plane=0;plane<num;plane++){
  const mesh=new THREE.InstancedMesh(rock?visual.geometry:plane===3?visual.trunk:visual.crown,rock?visual.material:plane===3?visual.trunkMaterial:visual.foliageMaterial,batch.length);
  mesh.name='registered-layer3-'+item.id;
  mesh.userData.layer3LodPlane=rock?0:plane;
  for(let i=0;i<batch.length;i++){
   const site=batch[i],v=siteVariants[i],factor=siteFactors[i];
   position.set(site.x,siteHeights[i]+(rock?.26*factor:0),site.z);
   rotation.setFromAxisAngle(up,site.rotationY+(plane===3?0:plane*Math.PI/3)+(Number.isFinite(v.rotationY)?v.rotationY:0));scale.setScalar(factor);
   matrix.compose(position,rotation,scale);mesh.setMatrixAt(i,matrix);
   if(typeof v.color==='string'&&/^#[0-9a-f]{6}$/i.test(v.color))mesh.setColorAt(i,new THREE.Color(v.color));
   else if(rock){const tint=.78+((i*37%29)/29)*.35;mesh.setColorAt(i,new THREE.Color().setRGB(tint,tint*.99,tint*.94));}
  }
  if(mesh.instanceColor)mesh.instanceColor.needsUpdate=true;
  mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();scene.add(mesh);if(lodMeshes)lodMeshes.push(mesh);
 }
 return true;
}
