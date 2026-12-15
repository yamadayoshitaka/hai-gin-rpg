import * as T from 'three';
import {CHUNK,waterSample} from './world-heightfield.mjs';
export function createWaterRenderer(scene){
 let templates=null;const uniforms={waterMap:{value:null},riverMap:{value:null},hasMaps:{value:0},time:{value:0},wind:{value:.2},wave:{value:.15},sky:{value:new T.Color(0x9cc9e4)},sun:{value:new T.Vector3(0,1,0)},light:{value:1},fogNear:{value:80},fogFar:{value:280}};
 const material=new T.ShaderMaterial({uniforms,side:T.FrontSide,vertexShader:`
 uniform float time,wind,wave;attribute float depthAtRest,flowRate;varying vec3 vWorld;varying float vDepth,vFlow;
 void main(){vec3 p=(modelMatrix*vec4(position,1.0)).xyz;vDepth=depthAtRest;vFlow=flowRate;
 float fade=smoothstep(0.0,2.0,vDepth)*mix(1.0,.22,step(.1,vFlow));p.y+=fade*wave*.16*(sin(p.x*.19+time*1.4)+.5*cos(p.z*.31-time*1.1));
 vWorld=p;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.0);}`,
 fragmentShader:`
 uniform sampler2D waterMap,riverMap;uniform float hasMaps;uniform float time,wind,wave,light,fogNear,fogFar;uniform vec3 sky,sun;varying vec3 vWorld;varying float vDepth,vFlow;
 void main(){if(vDepth<.015)discard;vec3 v=normalize(cameraPosition-vWorld);
 float a=vWorld.x*.19+time*1.4,b=vWorld.z*.31-time*(1.1+vFlow*1.8);
 vec3 n=normalize(vec3(-cos(a)*wave*.035,1.0,sin(b)*wave*.035));
 n=normalize(n+vec3(sin(vWorld.x*2.4+time*2.0)*.035*wind,0.0,cos(vWorld.z*2.1-time)*.04*wind));
 float fresnel=.035+.965*pow(1.0-max(0.0,dot(n,v)),5.0);
 vec3 shallow=vec3(.045,.30,.24),deep=vec3(.008,.045,.095);
 vec3 c=mix(shallow,deep,smoothstep(.2,12.0,vDepth))*(.19+.81*light);
 if(hasMaps>.5){vec2 uv=vWorld.xz*.18+vec2(time*.025,-time*.035);vec3 authored=mix(texture2D(waterMap,uv).rgb,texture2D(riverMap,uv).rgb,step(.1,vFlow));c=mix(c,authored*(.3+.7*light),.45);}c=mix(c,sky,fresnel*.82);float spec=pow(max(0.0,dot(reflect(-normalize(sun),n),v)),90.0)*light;
 c+=vec3(1.,.86,.65)*spec*.85;
 float foam=(1.0-smoothstep(.1,1.3,vDepth))*smoothstep(.35,.83,sin(vWorld.x*.7+vWorld.z*.45+time*1.5)*.5+.5);
 foam+=smoothstep(.86,.99,sin(a)*.5+.5)*wind*.12*smoothstep(.5,1.6,wave);
 foam+=step(.1,vFlow)*smoothstep(.55,.9,sin(vWorld.z*1.8-time*vFlow*5.0)*.5+.5)*min(.65,vFlow*.15);
 c=mix(c,vec3(.76,.87,.87)*(.35+.65*light),clamp(foam,0.,.85));
 c=mix(c,sky,smoothstep(fogNear,fogFar,length(cameraPosition-vWorld)));gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`});
 return {setTemplates(m){templates=m;const sea=m.get('tile-sea')?.water[0]?.mat?.map,river=m.get('tile-river')?.water[0]?.mat?.map;if(sea&&river){uniforms.waterMap.value=sea;uniforms.riverMap.value=river;uniforms.hasMaps.value=1;}},build(layout,cx,cz){const src=templates?.get('tile-sea')?.water[0];let geo;if(src){geo=src.geo.clone();geo.computeBoundingBox();const b=geo.boundingBox,size=b.getSize(new T.Vector3()),p=geo.attributes.position;for(let i=0;i<p.count;i++)p.setXYZ(i,(p.getX(i)-b.min.x)/size.x*CHUNK-CHUNK/2,0,(p.getZ(i)-b.min.z)/size.z*CHUNK-CHUNK/2);p.needsUpdate=true;geo.morphAttributes={};}else{geo=new T.PlaneGeometry(CHUNK,CHUNK,64,64);geo.rotateX(-Math.PI/2);}const pos=geo.attributes.position,d=new Float32Array(pos.count),flow=new Float32Array(pos.count);for(let i=0;i<pos.count;i++){const x=pos.getX(i)+(cx+.5)*CHUNK,z=pos.getZ(i)+(cz+.5)*CHUNK,s=waterSample(layout,x,z);d[i]=s.depth;flow[i]=s.flow;pos.setY(i,s.height);}if(!d.some(v=>v>0)){geo.dispose();return null;}geo.setAttribute('depthAtRest',new T.BufferAttribute(d,1));geo.setAttribute('flowRate',new T.BufferAttribute(flow,1));geo.computeBoundingSphere();const mesh=new T.Mesh(geo,material);mesh.position.set((cx+.5)*CHUNK,0,(cz+.5)*CHUNK);mesh.frustumCulled=false;scene.add(mesh);return mesh;},remove(mesh){if(mesh){scene.remove(mesh);mesh.geometry.dispose();}},update({time,wind,wave,sky,sun,light,fogNear,fogFar}){Object.assign(uniforms.time,{value:time});uniforms.wind.value=wind;uniforms.wave.value=wave;uniforms.sky.value.copy(sky);uniforms.sun.value.copy(sun).normalize();uniforms.light.value=light;uniforms.fogNear.value=fogNear;uniforms.fogFar.value=fogFar;}};
}
