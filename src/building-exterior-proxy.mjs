// Explicit exterior tags take precedence. Unknown meshes require review.
export function exteriorMeshRole(node){
 for(let p=node;p;p=p.parent){
  if(p.userData?.exteriorProxy===false)return 'interior';
  if(p.userData?.exteriorProxy===true)return 'exterior';
  const n=p.name??'';
  if(/interior|furniture|tower_decor|stair|lift|basement|tower_deck|tower_landing|tower_floor_rail/i.test(n))return 'interior';
  if(/tower_wall|tower_conical_roof|tower_roof_cornice|skybridge|exterior|outer_wall|facade|battlement|spire|roof/i.test(n))return 'exterior';
 }
 return 'unknown';
}
export function extractBuildingExterior(THREE,source){
 source.updateWorldMatrix(true,true);
 const root=new THREE.Group(),inverse=source.matrixWorld.clone().invert(),unknown=[];
 root.name=source.name+'_exterior_proxy';
 source.traverse(o=>{
  if(!o.isMesh||!o.geometry)return;
  const role=exteriorMeshRole(o);
  if(role==='unknown'){unknown.push(o.name);return;}
  if(role!=='exterior')return;
  const geometry=o.geometry.clone();
  geometry.applyMatrix4(inverse.clone().multiply(o.matrixWorld));
  const mesh=new THREE.Mesh(geometry,o.material);
  mesh.name=o.name;mesh.castShadow=false;mesh.receiveShadow=false;root.add(mesh);
 });
 return {root,unknown};
}
