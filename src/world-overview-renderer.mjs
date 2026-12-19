import {buildWorldOverviewTerrain} from './world-overview-terrain.mjs';
// Inject the existing Three.js namespace and renderer; no second WebGL context.
export function createWorldOverviewRenderer(THREE,renderer,terrain,{stride=1,tilt=Math.PI/3}={}){
 if(!Number.isFinite(tilt)||tilt<=0||tilt>=Math.PI/2)throw Error('Invalid camera tilt');
 const data=buildWorldOverviewTerrain(terrain,{stride}),scene=new THREE.Scene();
 scene.background=new THREE.Color(0x7299b4);
 const geometry=new THREE.BufferGeometry();
 geometry.setAttribute('position',new THREE.BufferAttribute(data.positions,3));
 geometry.setIndex(new THREE.BufferAttribute(data.indices,1));
 geometry.computeVertexNormals();
 const material=new THREE.MeshStandardMaterial({color:0x718c50,roughness:1});
 scene.add(new THREE.Mesh(geometry,material));
 scene.add(new THREE.HemisphereLight(0xffffff,0x59634c,2));
 const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(-500,1000,500);scene.add(light);
 const camera=new THREE.OrthographicCamera(-1,1,1,-1,1,20000);
 const b=terrain.bounds,cx=(b.minX+b.maxX)/2,cz=(b.minZ+b.maxZ)/2,span=Math.max(b.maxX-b.minX,b.maxZ-b.minZ);
 let disposed=false;
 function resize(width,height){if(!(width>0&&height>0))throw Error('Invalid viewport');const aspect=width/height,half=span*.65*Math.max(1,1/aspect);camera.left=-half*aspect;camera.right=half*aspect;camera.top=half;camera.bottom=-half;camera.updateProjectionMatrix();}
 function focus(x=cx,z=cz){if(!Number.isFinite(x)||!Number.isFinite(z))throw Error('Invalid focus');camera.position.set(x,span*2*Math.sin(tilt),z+span*2*Math.cos(tilt));camera.lookAt(x,0,z);}
 focus();resize(1,1);
 return {scene,camera,resize,focus,render(){if(!disposed)renderer.render(scene,camera);},stats(){return {terrainTriangles:data.triangleCount};},dispose(){if(disposed)return;disposed=true;geometry.dispose();material.dispose();scene.clear();}};
}
