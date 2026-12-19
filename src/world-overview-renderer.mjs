import {buildWorldOverviewTerrain} from './world-overview-terrain.mjs';
// Inject the existing Three.js namespace and renderer; no second WebGL context.
export function createWorldOverviewRenderer(THREE,renderer,terrain,{stride=1,tilt=Math.PI/3,viewWidth=180}={}){
 if(!Number.isFinite(tilt)||tilt<=0||tilt>=Math.PI/2)throw Error('Invalid camera tilt');
 const data=buildWorldOverviewTerrain(terrain,{stride}),scene=new THREE.Scene();
 scene.background=new THREE.Color(0x7299b4);
 const geometry=new THREE.BufferGeometry();
 geometry.setAttribute('position',new THREE.BufferAttribute(data.positions,3));
 geometry.setIndex(new THREE.BufferAttribute(data.indices,1));
 geometry.computeVertexNormals();
 const colors=new Float32Array(data.positions.length),color=new THREE.Color();
 for(let i=0;i<data.positions.length;i+=3){const h=data.positions[i+1];color.set(h<0?0x467d9d:h<3?0xc3b18a:h<45?0x718c50:h<100?0x66784e:h<180?0x77766b:0xc7c9c7);colors[i]=color.r;colors[i+1]=color.g;colors[i+2]=color.b;}
 geometry.setAttribute('color',new THREE.BufferAttribute(colors,3));
 const material=new THREE.MeshStandardMaterial({vertexColors:true,roughness:1});
 scene.add(new THREE.Mesh(geometry,material));
 scene.add(new THREE.HemisphereLight(0xffffff,0x59634c,2));
 const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(-500,1000,500);scene.add(light);
 const bounds=terrain.bounds,waterGeometry=new THREE.PlaneGeometry(bounds.maxX-bounds.minX,bounds.maxZ-bounds.minZ),waterMaterial=new THREE.MeshStandardMaterial({color:0x467d9d,roughness:.65});
 const water=new THREE.Mesh(waterGeometry,waterMaterial);water.rotation.x=-Math.PI/2;water.position.set((bounds.minX+bounds.maxX)/2,0,(bounds.minZ+bounds.maxZ)/2);scene.add(water);
 const g=terrain.grid;
 function elevation(x,z){const u=Math.max(0,Math.min(g.columns-1,(x-g.origin[0])/g.stepX)),v=Math.max(0,Math.min(g.rows-1,(z-g.origin[1])/g.stepZ)),i=Math.floor(u),j=Math.floor(v),i1=Math.min(i+1,g.columns-1),j1=Math.min(j+1,g.rows-1),a=u-i,b=v-j;return ((g.heightRows[j][i]*(1-a)+g.heightRows[j][i1]*a)*(1-b)+(g.heightRows[j1][i]*(1-a)+g.heightRows[j1][i1]*a)*b)/10;}
 const overlays=[];
 function addPaths(paths,color){const vertices=[];for(const path of paths??[])for(let i=1;i<path.points.length;i++){const a=path.points[i-1],b=path.points[i],n=Math.max(1,Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1])/5));for(let j=0;j<n;j++)for(const t of [j/n,(j+1)/n]){const x=a[0]+(b[0]-a[0])*t,z=a[1]+(b[1]-a[1])*t;vertices.push(x,Math.max(0,elevation(x,z))+2,z);}}const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));const mat=new THREE.LineBasicMaterial({color});scene.add(new THREE.LineSegments(geo,mat));overlays.push([geo,mat]);}
 addPaths(terrain.rivers,0x397da8);addPaths(terrain.roads,0xd8c49a);
 const lakeMaterial=new THREE.MeshBasicMaterial({color:0x467d9d});
 for(const lake of terrain.lakes??[]){const [x,z]=lake.center,[rx,rz]=lake.radiusMeters;const geo=new THREE.CircleGeometry(1,32);geo.rotateX(-Math.PI/2);geo.scale(rx,1,rz);const mesh=new THREE.Mesh(geo,lakeMaterial);mesh.position.set(x,Math.max(0,elevation(x,z))+2,z);scene.add(mesh);overlays.push([geo,null]);}
 // Overview symbols only; full-quality assets are loaded by the destination area.
 const siteStyles={capital:[22,30,0xd6c6a5],town:[14,12,0xc7a37d],castle:[18,26,0xaeb3ba],tower:[7,25,0xb4b7c0],cave:[9,6,0x51483f],dungeon:[10,8,0x75665c]};
 const siteMarkers=[];
 for(const [type,[width,height,color]] of Object.entries(siteStyles)){
  const locations=(terrain.locations??[]).filter(l=>l.type===type);if(!locations.length)continue;
  const geo=new THREE.BoxGeometry(width,height,width),mat=new THREE.MeshStandardMaterial({color,roughness:1}),mesh=new THREE.InstancedMesh(geo,mat,locations.length),matrix=new THREE.Matrix4();
  locations.forEach((l,i)=>{const [x,z]=l.position;matrix.makeTranslation(x,Math.max(0,elevation(x,z))+height/2,z);mesh.setMatrixAt(i,matrix);siteMarkers.push(Object.freeze({areaId:'eryndor:'+l.id,position:Object.freeze([x,z]),type,name:l.name??l.id}));});
  mesh.instanceMatrix.needsUpdate=true;scene.add(mesh);overlays.push([geo,mat]);
 }
 const actor=new THREE.Group();
 const actorMaterial=new THREE.MeshStandardMaterial({color:0x344c85,roughness:.8}),skin=new THREE.MeshStandardMaterial({color:0xf0c6a1}),hair=new THREE.MeshStandardMaterial({color:0xdce3ed});
 function part(geo,mat,x,y,z){const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);actor.add(m);overlays.push([geo,mat]);}
 part(new THREE.CapsuleGeometry(2.3,4,4,8),actorMaterial,0,7,0);part(new THREE.SphereGeometry(2,10,8),skin,0,12,0);part(new THREE.SphereGeometry(2.1,10,8,0,Math.PI*2,0,Math.PI/2),hair,0,12.5,0);for(const side of [-1,1]){part(new THREE.CapsuleGeometry(.8,3,4,6),actorMaterial,side*3,7,0);part(new THREE.CapsuleGeometry(1,3,4,6),actorMaterial,side*1.2,2.5,0);}
 actor.visible=false;scene.add(actor);
 function setActorPosition(position,{follow=false}={}){const [x,z]=position;if(!Number.isFinite(x)||!Number.isFinite(z))throw Error('Invalid actor position');actor.position.set(x,Math.max(0,elevation(x,z)),z);actor.visible=true;if(follow)focus(x,z);}
 const camera=new THREE.OrthographicCamera(-1,1,1,-1,1,20000);
 const b=terrain.bounds,cx=(b.minX+b.maxX)/2,cz=(b.minZ+b.maxZ)/2,span=Math.max(b.maxX-b.minX,b.maxZ-b.minZ);
 let disposed=false;
 function resize(width,height){if(!(width>0&&height>0))throw Error('Invalid viewport');const aspect=width/height,half=viewWidth/(2*Math.min(1,aspect));camera.left=-half*aspect;camera.right=half*aspect;camera.top=half;camera.bottom=-half;camera.updateProjectionMatrix();}
 function focus(x=cx,z=cz){if(!Number.isFinite(x)||!Number.isFinite(z))throw Error('Invalid focus');camera.position.set(x,span*2*Math.sin(tilt),z+span*2*Math.cos(tilt));const y=Math.max(0,elevation(x,z));camera.position.y+=y;camera.lookAt(x,y,z);}
 focus();resize(1,1);
 return {scene,camera,resize,focus,setActorPosition,sites:Object.freeze(siteMarkers),render(){if(!disposed)renderer.render(scene,camera);},stats(){return {terrainTriangles:data.triangleCount};},dispose(){if(disposed)return;disposed=true;geometry.dispose();material.dispose();waterGeometry.dispose();waterMaterial.dispose();for(const [g,m] of overlays){g.dispose();m?.dispose();}lakeMaterial.dispose();scene.clear();}};
}
