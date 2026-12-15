import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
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
 out.push({id:gx+':'+gz,x,y,z,scale:.75+rand(gx,gz,4)*.7,yaw:rand(gx,gz,5)*Math.PI*2,type:y>32?(rand(gx,gz,6)>.42?'pine':'cedar'):['oak','oak','birch','willow','pine','cedar'][Math.floor(rand(gx,gz,6)*6)]});
 }return out;
}
// Shared textured branch/leaf geometry for the mid-distance LOD; no cone crowns.
function foliageMap(pine){
 const canvas=document.createElement('canvas');canvas.width=canvas.height=256;const ctx=canvas.getContext('2d');let seed=pine?381:219;const rng=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
 ctx.clearRect(0,0,256,256);ctx.lineCap='round';
 for(let i=0;i<(pine?220:92);i++){const a=rng()*Math.PI*2,rr=Math.sqrt(rng()),x=128+Math.cos(a)*rr*113,y=128+Math.sin(a)*rr*98,light=120+Math.floor(rng()*130);
 ctx.save();ctx.translate(x,y);ctx.rotate(a+(rng()-.5)*1.6);ctx.fillStyle='rgb('+light+','+light+','+light+')';ctx.strokeStyle=ctx.fillStyle;
 if(pine){ctx.lineWidth=1.8+rng()*1.8;ctx.beginPath();ctx.moveTo(-5,0);ctx.lineTo(10+rng()*13,(-1+2*rng())*9);ctx.stroke();}
 else {const l=6+rng()*13,w=l*(.3+rng()*.2);ctx.beginPath();ctx.moveTo(-l,0);ctx.quadraticCurveTo(-l*.1,-w*1.4,l,0);ctx.quadraticCurveTo(0,w*1.4,-l,0);ctx.fill();}
 ctx.restore();}
 const tex=new T.CanvasTexture(canvas);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=2;return tex;
}
function branchTree(pine){
 const wood=[],leaves=[],V=(x,y,z)=>new T.Vector3(x,y,z);
 function limb(a,b,r0,r1){const d=b.clone().sub(a),g=new T.CylinderGeometry(r1,r0,d.length(),4,1,false);g.rotateX(0);g.applyQuaternion(new T.Quaternion().setFromUnitVectors(V(0,1,0),d.clone().normalize()));g.translate(...a.clone().add(b).multiplyScalar(.5).toArray());wood.push(g);}
 function spray(pos,w,h,angle,tilt){const g=new T.PlaneGeometry(w,h);g.rotateX(tilt);g.rotateY(angle);g.translate(...pos.toArray());leaves.push(g);}
 let prev=V(0,0,0);for(let i=1;i<=6;i++){const t=i/6,next=V(Math.sin(t*6)*.012*t,t,Math.sin(t*4)*.011*t);limb(prev,next,.034*Math.pow(1-(i-1)/6,.8)+.003,.034*Math.pow(1-t,.8)+.002);prev=next;}
 const n=pine?17:12;
 for(let i=0;i<n;i++){const t=i/(n-1),a=i*2.399963,base=pine?.19+t*.72:.36+t*.49,r=(pine?.32*(1-t)+.035:.27*(.65+.35*Math.sin(t*Math.PI))*(1-.44*t)),root=V(0,base,0),tip=V(Math.cos(a)*r,base+(pine?.025:.15),Math.sin(a)*r);limb(root,tip,.009*(1-.55*t),.002);
 for(let j=0;j<2;j++){const u=.55+j*.32,angle=a+(j%2?-.9:.7),start=root.clone().lerp(tip,u),end=start.clone().add(V(Math.cos(angle)*(pine?.075:.09),pine?.025:.065,Math.sin(angle)*(pine?.075:.09)));limb(start,end,.003,.001);
 for(let k=0;k<2;k++)spray(end.clone().add(V(Math.cos(a+k*2.1)*.025,(k-1)*.021,Math.sin(a+k*2.1)*.025)),pine?.19:.20,pine?.12:.19,angle+k*2.094,(k===1?.6:k===2?-1.1:.12));
 }
 }
 for(let k=0;k<4;k++)spray(V(0,.94,0),.16,.13,k*Math.PI/2,k%2?.5:-.5);
 function merge(list){const g=mergeGeometries(list,false);for(const x of list)x.dispose();g.computeBoundingSphere();return g;}
 return {wood:merge(wood),leaves:merge(leaves)};
}
export function makeForestRenderer(scene){
 const trunkGeo=new T.CylinderGeometry(.12,.22,1,8),oakGeo=new T.IcosahedronGeometry(1,1),pineGeo=new T.ConeGeometry(1,1,9),farOak=new T.IcosahedronGeometry(1,0),farPine=new T.ConeGeometry(1,1,5);
 const bark=new T.MeshStandardMaterial({color:0x63472c,roughness:1}),leaf=new T.MeshStandardMaterial({color:0x42652c,roughness:.95}),pine=new T.MeshStandardMaterial({color:0x304e32,roughness:.95});
 let activeSeason='spring';const dummy=new T.Object3D(),mats=[leaf,pine],geos=[oakGeo,pineGeo],branchModels=[branchTree(false),branchTree(true)],branchLeaf=[new T.MeshStandardMaterial({color:0x527839,roughness:.92,map:foliageMap(false),alphaTest:.42,side:T.DoubleSide}),new T.MeshStandardMaterial({color:0x3d5a37,roughness:.95,map:foliageMap(true),alphaTest:.4,side:T.DoubleSide})];
 const windUniform={value:0},timeUniform={value:0};
 for(const mat of [...mats,...branchLeaf]){mat.onBeforeCompile=shader=>{shader.uniforms.forestWind=windUniform;shader.uniforms.forestTime=timeUniform;shader.vertexShader='uniform float forestWind; uniform float forestTime;\n'+shader.vertexShader;shader.vertexShader=shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n#ifdef USE_INSTANCING\nfloat phase=instanceMatrix[3].x*.09+instanceMatrix[3].z*.13;transformed.x+=forestWind*.10*sin(forestTime*2.1+phase)*(position.y+.6);transformed.z+=forestWind*.05*cos(forestTime*1.7+phase);\n#endif');};mat.customProgramCacheKey=()=> 'world-forest-wind-v1';}

 function batch(geo,mat,items){if(!items.length)return null;const m=new T.InstancedMesh(geo,mat,items.length);for(let i=0;i<items.length;i++){const [x,y,z,sx,sy,sz,yaw,tilt=0,tint=0xffffff]=items[i];dummy.position.set(x,y,z);dummy.scale.set(sx,sy,sz);dummy.rotation.set(0,yaw,tilt,'YXZ');dummy.updateMatrix();m.setMatrixAt(i,dummy.matrix);m.setColorAt(i,new T.Color(tint));}m.userData.seasonLeaf=mat===leaf||mat===branchLeaf[0];m.visible=!(activeSeason==='winter'&&m.userData.seasonLeaf);m.computeBoundingSphere();scene.add(m);return m;}
 return {wind(t,w){timeUniform.value=t;windUniform.value=w;},build(trees,far=false){if(!far&&trees.length){const cells=new Map();for(const t of trees){const key=Math.floor(t.x/32)+','+Math.floor(t.z/32);if(!cells.has(key))cells.set(key,[]);cells.get(key).push(t);}return [...cells.values()].flatMap(group=>this.buildCell(group,false));}return this.buildCell(trees,far);},buildCell(trees,far=false){const trunk=[],crowns=[[],[]],detailed=[[],[]];for(const t of trees){const {x,y,z,scale:s,yaw,type}=t;const conifer=type==='pine'||type==='cedar',h=({oak:5.8,pine:8.5,birch:7,cedar:9,willow:5.2}[type]??5)*s;const tint=t.frozen?0xb4ddff:t.charred||t.scorched?0x51473e:t.burning?0xc27840:[0xffffff,0xe1ecd7,0xc8d7ba,0xf3e7ce][Math.floor(rand(x,z,9)*4)];if(t.fallen){trunk.push([x,y+.2*s,z,s,.4*s,s,yaw,0,tint]);const len=h*.76;trunk.push([x-Math.cos(yaw)*len*.5,y+.25*s,z+Math.sin(yaw)*len*.5,s,len,s,yaw,Math.PI/2,tint]);continue;}if(!far){detailed[conifer?1:0].push([x,y,z,h,h,h,yaw,0,tint]);continue;}trunk.push([x,y+h*.32,z,s,h*.64,s,yaw,0,tint]);if(conifer){for(let i=0;i<(far?2:3);i++)crowns[1].push([x,y+h*(.48+i*.18),z,(1.7-i*.4)*s,h*.42,(1.7-i*.4)*s,yaw,0,tint]);}else{for(let i=0;i<(far?1:3);i++)crowns[0].push([x+Math.cos(yaw+i*2.1)*s*.65,y+h*.72+i*s*.25,z+Math.sin(yaw+i*2.1)*s*.65,s*1.35,s*1.25,s*1.35,yaw,0,tint]);}}return [batch(trunkGeo,bark,trunk),...crowns.map((a,i)=>batch(far?[farOak,farPine][i]:geos[i],mats[i],a)),...detailed.flatMap((a,i)=>[batch(branchModels[i].wood,bark,a),batch(branchModels[i].leaves,branchLeaf[i],a)])].filter(Boolean);},remove(meshes){for(const m of meshes){scene.remove(m);m.dispose();}},season(name,snow){activeSeason=name;leaf.color.setHex(({spring:0x86a34a,summer:0x42652c,autumn:0xb27936,winter:0x687360})[name]??0x42652c).lerp(new T.Color(0xc9d5d9),snow*.45);pine.color.setHex(0x304e32).lerp(new T.Color(0xc9d5d9),snow*.35);branchLeaf[0].color.copy(leaf.color);branchLeaf[1].color.copy(pine.color);for(const m of scene.children)if(m.userData.seasonLeaf)m.visible=name!=='winter';}};
}
