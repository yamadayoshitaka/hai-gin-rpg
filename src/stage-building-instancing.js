/**
 * Share immutable baked shell, roof, floor, and furniture geometry across
 * repeated buildings. Each building keeps independent roof/cutaway state and
 * its own upper decks, stairs, loot, doors, and collision ownership.
 */
export function batchStaticBuildingShells(buildings, stageRoot, THREE, {sectorCells=64, cellSize=1}={}) {
  stageRoot.updateWorldMatrix(true,true);
  const rootInverse=stageRoot.matrixWorld.clone().invert();
  const groups=new Map();
  const instancesByBuilding=new Map();
  const shellInstancesByBuilding=new Map();
  const roofInstancesByBuilding=new Map();
  const detachedSourcesByBuilding=new Map();
  const hiddenBuildings=new Set();
  const hiddenRoofs=new Set();
  const originalShellState=new WeakMap();
  const transparentMaterials=new WeakMap();
  const layerNames=['walls','open_upper_floor_windows','architectural_details'];
  // Roofs are batched as well, but retain their own per-building visibility.
  // Ordinary interiors/floors are immutable and can share a draw call too.
  const roofLayer='removable_roof';
  const layersToBatch=[...layerNames,roofLayer,'interior_furniture','walkable_floor','grounded_foundation'];
  const cutawayMaterial=original=>{
    if(!original||typeof original.clone!=='function')return original;
    if(!transparentMaterials.has(original)){
      const translucent=original.clone();
      translucent.transparent=true;translucent.opacity=.13;
      translucent.depthWrite=false;
      transparentMaterials.set(original,translucent);
    }
    return transparentMaterials.get(original);
  };
  const applyShellTransparency=(mesh,enabled)=>{
    if(!originalShellState.has(mesh))originalShellState.set(mesh,{
      material:mesh.material,castShadow:mesh.castShadow,receiveShadow:mesh.receiveShadow
    });
    const original=originalShellState.get(mesh);
    mesh.material=enabled?(Array.isArray(original.material)
      ?original.material.map(cutawayMaterial):cutawayMaterial(original.material)):original.material;
    mesh.castShadow=enabled?false:original.castShadow;
    mesh.receiveShadow=enabled?false:original.receiveShadow;
  };
  for(const building of buildings){
    const model=building.model;
    const id=model.userData.catalogId;
    if(!id)continue;
    model.updateWorldMatrix(true,true);
    const sx=Math.floor(building.data.x/sectorCells),sz=Math.floor(building.data.z/sectorCells);
    for(const name of layersToBatch){
      const layer=model.getObjectByName(name);
      if(!layer||!layer.visible)continue;
      layer.traverse(node=>{
        if(!node.isMesh||node.isSkinnedMesh||!node.visible||!node.geometry||!node.material)return;
        const materials=Array.isArray(node.material)?node.material:[node.material];
        if(materials.some(mat=>mat.transparent)||node.userData.interactive_door||node.userData.dynamicCollision||/room_door|door_leaf/i.test(node.name))return;
        const key=[id,name,node.geometry.uuid,materials.map(mat=>mat.uuid).join('/'),sx,sz,
          Number(node.castShadow),Number(node.receiveShadow)].join(':');
        if(!groups.has(key))groups.set(key,{geometry:node.geometry,material:node.material,
          castShadow:node.castShadow,receiveShadow:node.receiveShadow,layerName:name,items:[]});
        groups.get(key).items.push({mesh:node,building:model,matrix:rootInverse.clone().multiply(node.matrixWorld)});
      });
    }
  }
  let sourceMeshes=0,batches=0,instances=0;
  for(const group of groups.values()){
    // A single building has nothing to gain from another scene object.
    if(group.items.length<2)continue;
    const mesh=new THREE.InstancedMesh(group.geometry,group.material,group.items.length);
    mesh.name='BatchedTownBuildingShell';
    mesh.castShadow=group.castShadow;mesh.receiveShadow=group.receiveShadow;
    // Structure damage can collapse one building without removing neighbouring
    // instances of the very same shell geometry.
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    group.items.forEach(({matrix,building},index)=>{
      mesh.setMatrixAt(index,matrix);
      if(!instancesByBuilding.has(building))instancesByBuilding.set(building,[]);
      const slot={mesh,index,matrix};
      instancesByBuilding.get(building).push(slot);
      const specific=group.layerName===roofLayer?roofInstancesByBuilding:
        layerNames.includes(group.layerName)?shellInstancesByBuilding:null;
      if(specific){
        if(!specific.has(building))specific.set(building,[]);
        specific.get(building).push(slot);
      }
    });
    mesh.instanceMatrix.needsUpdate=true;
    mesh.computeBoundingSphere();mesh.frustumCulled=true;
    stageRoot.add(mesh);
    for(const {mesh:source,building} of group.items){
      const parent=source.parent;
      if(layerNames.includes(group.layerName)){
        if(!detachedSourcesByBuilding.has(building))detachedSourcesByBuilding.set(building,[]);
        detachedSourcesByBuilding.get(building).push({source,parent});
      }
      // The floor and underpinning are themselves named logical meshes.
      // Keep their geometry/collision metadata discoverable by scene queries,
      // while leaving the GPU to draw only their shared instance.
      if((group.layerName==='walkable_floor'||group.layerName==='grounded_foundation')&&
          source.name===group.layerName)source.visible=false;
      else parent.remove(source);
    }
    sourceMeshes+=group.items.length;instances+=group.items.length;batches++;
  }
  const hideBuilding=model=>{
    if(hiddenBuildings.has(model))return false;
    hiddenBuildings.add(model);
    model.visible=false;
    const invisible=new THREE.Matrix4().makeScale(0,0,0);
    for(const {mesh,index} of instancesByBuilding.get(model)||[]){
      mesh.setMatrixAt(index,invisible);
      mesh.instanceMatrix.needsUpdate=true;
      mesh.computeBoundingSphere();
    }
    return true;
  };
  const cutawayBuildings=new Set();
  const setBuildingShellCutaway=(model,enabled)=>{
    if(hiddenBuildings.has(model)||cutawayBuildings.has(model)===enabled)return false;
    if(enabled)cutawayBuildings.add(model);else cutawayBuildings.delete(model);
    const invisible=new THREE.Matrix4().makeScale(0,0,0);
    const touched=new Set();
    for(const {mesh,index,matrix} of shellInstancesByBuilding.get(model)||[]){
      mesh.setMatrixAt(index,enabled?invisible:matrix);touched.add(mesh);
    }
    for(const mesh of touched){mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();}
    // Keep a faint façade instead of an abrupt hole. Reuse the original mesh
    // and geometry only while this particular house is near the camera.
    const detached=new Set();
    for(const {source,parent} of detachedSourcesByBuilding.get(model)||[]){
      detached.add(source);
      if(enabled){applyShellTransparency(source,true);parent.add(source)}
      else{parent.remove(source);applyShellTransparency(source,false)}
    }
    // Unique buildings (especially the castle) were not instanced, so their
    // walls must also fade independently, without mutating shared materials.
    for(const name of layerNames){
      model.getObjectByName(name)?.traverse(node=>{
        if(node.isMesh&&!detached.has(node))applyShellTransparency(node,enabled);
      });
    }
    return true;
  };
  const setBuildingRoofVisible=(model,visible)=>{
    if(hiddenBuildings.has(model)||hiddenRoofs.has(model)===!visible)return false;
    if(visible)hiddenRoofs.delete(model);else hiddenRoofs.add(model);
    const invisible=new THREE.Matrix4().makeScale(0,0,0);
    const touched=new Set();
    for(const {mesh,index,matrix} of roofInstancesByBuilding.get(model)||[]){
      mesh.setMatrixAt(index,visible?matrix:invisible);touched.add(mesh);
    }
    for(const mesh of touched){mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();}
    return true;
  };
  const stats={sourceMeshes,batches,instances};
  Object.defineProperty(stats,'hideBuilding',{value:hideBuilding});
  Object.defineProperty(stats,'setBuildingShellCutaway',{value:setBuildingShellCutaway});
  Object.defineProperty(stats,'setBuildingRoofVisible',{value:setBuildingRoofVisible});
  return stats;
}
