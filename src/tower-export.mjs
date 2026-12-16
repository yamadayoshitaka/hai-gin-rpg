import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {createCatalogObject} from './object-catalog.js';
export async function exportTwinTowerGLB(){
 const root=createCatalogObject('tower_twin_complex_001');
 root.updateMatrixWorld(true);
 const data=await new GLTFExporter().parseAsync(root,{binary:true,onlyVisible:false});
 if(!(data instanceof ArrayBuffer))throw Error('Expected binary GLB');
 return data;
}
