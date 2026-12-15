import * as T from 'three';
import {elevation,coastDistance,waterSample,CHUNK} from './world-heightfield.mjs';
const fract=x=>x-Math.floor(x),rand=(x,z,k)=>fract(Math.sin(x*127.1+z*311.7+k*74.7)*43758.5453);
export function forestPlacements(layout,cx,cz,craters=[]){
 const out=[];
 for(let j=0;j<16;j++)for(let i=0;i<16;i++){
 const gx=cx*16+i,gz=cz*16+j,x=gx*8+rand(gx,gz,1)*8,z=gz*8+rand(gx,gz,2)*8,y=elevation(layout,x,z,craters);
 const slope=Math.hypot(elevation(layout,x+1,z,craters)-elevation(layout,x-1,z,craters),elevation(layout,x,z+1,craters)-elevation(layout,x,z-1,craters))/2;
 if(waterSample(layout,x,z).depth>0||coastDistance(layout,x,z)>.93||y<3||slope>.85||Math.abs(x)<12&&Math.abs(z)<710||Math.hypot(x,z+25)<85||craters.some(c=>Math.hypot(x-c.x,z-c.z)<c.radius))continue;
 const density=.25+.55*(.5+.5*Math.sin(x/78)*Math.cos(z/115));
 if(rand(gx,gz,3)>density)continue;
 out.push({id:gx+':'+gz,x,y,z,scale:.75+rand(gx,gz,4)*.7,yaw:rand(gx,gz,5)*Math.PI*2,type:y>32||rand(gx,gz,6)>.6?'pine':'oak'});
 }return out;
}
export function makeForestRenderer(scene){
 const trunkGeo=new T.CylinderGeometry(.12,.22,1,8),oakGeo=new T.IcosahedronGeometry(1,1),pineGeo=new T.ConeGeometry(1,1,9),farOak=new T.IcosahedronGeometry(1,0),farPine=new T.ConeGeometry(1,1,5);
 const bark=new T.MeshStandardMaterial({color:0x63472c,roughness:1}),leaf=new T.MeshStandardMaterial({color:0x42652c,roughness:.95}),pine=new T.MeshStandardMaterial({color:0x304e32,roughness:.95});
 const dummy=new T.Object3D(),mats=[leaf,pine],geos=[oakGeo,pineGeo];
 const windUniform={value:0},timeUniform={value:0};
 for(const mat of mats){mat.onBeforeCompile=shader=>{shader.uniforms.forestWind=windUniform;shader.uniforms.forestTime=timeUniform;shader.vertexShader='uniform float forestWind; uniform float forestTime;\n'+shader.vertexShader;shader.vertexShader=shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n#ifdef USE_INSTANCING\nfloat phase=instanceMatrix[3].x*.09+instanceMatrix[3].z*.13;transformed.x+=forestWind*.10*sin(forestTime*2.1+phase)*(position.y+.6);transformed.z+=forestWind*.05*cos(forestTime*1.7+phase);\n#endif');};mat.customProgramCacheKey=()=> 'world-forest-wind-v1';}

 function batch(geo,mat,items){if(!items.length)return null;const m=new T.InstancedMesh(geo,mat,items.length);for(let i=0;i<items.length;i++){const [x,y,z,sx,sy,sz,yaw,tilt=0,tint=0xffffff]=items[i];dummy.position.set(x,y,z);dummy.scale.set(sx,sy,sz);dummy.rotation.set(0,yaw,tilt,'YXZ');dummy.updateMatrix();m.setMatrixAt(i,dummy.matrix);m.setColorAt(i,new T.Color(tint));}m.computeBoundingSphere();scene.add(m);return m;}
 return {wind(t,w){timeUniform.value=t;windUniform.value=w;},build(trees,far=false){if(!far&&trees.length){const cells=new Map();for(const t of trees){const key=Math.floor(t.x/32)+','+Math.floor(t.z/32);if(!cells.has(key))cells.set(key,[]);cells.get(key).push(t);}return [...cells.values()].flatMap(group=>this.buildCell(group,false));}return this.buildCell(trees,far);},buildCell(trees,far=false){const trunk=[],crowns=[[],[]];for(const t of trees){const {x,y,z,scale:s,yaw,type}=t;const h=(type==='pine'?7:5)*s;const tint=t.frozen?0xb4ddff:t.charred||t.scorched?0x51473e:t.burning?0xc27840:0xffffff;if(t.fallen){trunk.push([x,y+.2*s,z,s,.4*s,s,yaw,0,tint]);const len=h*.76;trunk.push([x-Math.cos(yaw)*len*.5,y+.25*s,z+Math.sin(yaw)*len*.5,s,len,s,yaw,Math.PI/2,tint]);continue;}trunk.push([x,y+h*.32,z,s,h*.64,s,yaw,0,tint]);if(type==='pine'){for(let i=0;i<(far?2:3);i++)crowns[1].push([x,y+h*(.48+i*.18),z,(1.7-i*.4)*s,h*.42,(1.7-i*.4)*s,yaw,0,tint]);}else{for(let i=0;i<(far?1:3);i++)crowns[0].push([x+Math.cos(yaw+i*2.1)*s*.65,y+h*.72+i*s*.25,z+Math.sin(yaw+i*2.1)*s*.65,s*1.35,s*1.25,s*1.35,yaw,0,tint]);}}return [batch(trunkGeo,bark,trunk),...crowns.map((a,i)=>batch(far?[farOak,farPine][i]:geos[i],mats[i],a))].filter(Boolean);},remove(meshes){for(const m of meshes){scene.remove(m);m.dispose();}},season(name,snow){leaf.color.setHex(({spring:0x86a34a,summer:0x42652c,autumn:0xb27936,winter:0x687360})[name]??0x42652c).lerp(new T.Color(0xc9d5d9),snow*.45);pine.color.setHex(0x304e32).lerp(new T.Color(0xc9d5d9),snow*.35);}};
}
