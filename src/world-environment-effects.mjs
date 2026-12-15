import * as T from 'three';
// Fixed particle budget; no per-frame mesh creation.
export function makeEnvironmentEffects(scene){
 const cap=1200,particles=[],pos=new Float32Array(cap*3),col=new Float32Array(cap*3),size=new Float32Array(cap),opacity=new Float32Array(cap);
 const geo=new T.BufferGeometry();
 for(const [name,a,n] of [['position',pos,3],['effectColor',col,3],['effectSize',size,1],['effectOpacity',opacity,1]])geo.setAttribute(name,new T.BufferAttribute(a,n).setUsage(T.DynamicDrawUsage));
 const mat=new T.ShaderMaterial({transparent:true,depthWrite:false,vertexShader:`
 attribute vec3 effectColor;attribute float effectSize,effectOpacity;varying vec3 vColor;varying float vAlpha;
 void main(){vec4 p=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*p;gl_PointSize=clamp(effectSize*160./max(1.,-p.z),1.,64.);vColor=effectColor;vAlpha=effectOpacity;}`,fragmentShader:`
 varying vec3 vColor;varying float vAlpha;
 void main(){float d=length(gl_PointCoord-.5)*2.;float a=(1.-smoothstep(.25,1.,d))*vAlpha;if(a<.01)discard;gl_FragColor=vec4(vColor,a);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`});
 const points=new T.Points(geo,mat);points.frustumCulled=false;scene.add(points);
 function emit(x,y,z,kind,count){for(let i=0;i<count&&particles.length<cap;i++){const a=Math.random()*Math.PI*2,s=Math.random(),fire=kind==='fire',smoke=kind==='smoke',ice=kind==='ice';const life=smoke?2.8+s*1.5:fire?.5+s*.65: .4+s*.9;
 particles.push({x:x+Math.cos(a)*s*.5,y:y+s*.4,z:z+Math.sin(a)*s*.5,vx:Math.cos(a)*s*(fire||smoke?.6:5),vy:fire||smoke?1+s*2:2+s*5,vz:Math.sin(a)*s*(fire||smoke?.6:5),life,max:life,kind,color:fire?[1,.25+s*.5,.03]:smoke?[.24,.25,.26]:ice?[.5,.8,1]:[.46,.31,.18],size:smoke?1.5:fire?.55:.18+s*.3});}}
 let accumulator=0;const falls=new Map(),trunkGeo=new T.CylinderGeometry(.1,.25,1,10),trunkMat=new T.MeshStandardMaterial({color:0x62432c}),crownGeo=new T.IcosahedronGeometry(1,1),crownMat=new T.MeshStandardMaterial({color:0x42652c});
 return {isFalling(id){return falls.has(id);},fall(tree,onDone){if(falls.has(tree.id)||falls.size>=12)return false;const g=new T.Group(),h=(tree.type==='pine'?7:5)*tree.scale;g.position.set(tree.x,tree.y+.25,tree.z);g.rotation.y=tree.yaw;const log=new T.Mesh(trunkGeo,trunkMat);log.scale.set(tree.scale,h*.76,tree.scale);log.position.y=h*.38;g.add(log);const crown=new T.Mesh(crownGeo,crownMat);crown.position.y=h*.72;crown.scale.set(1.6*tree.scale,1.8*tree.scale,1.6*tree.scale);g.add(crown);scene.add(g);falls.set(tree.id,{g,age:0,onDone});return true;},burst(x,y,z,element='physical'){emit(x,y,z,element==='ice'?'ice':'debris',36);if(element==='fire')emit(x,y,z,'fire',18);},update(dt,wind,burning,camera){
 for(const [id,f] of falls){f.age+=dt;const t=Math.min(1,f.age/1.25);f.g.rotation.z=t*t*Math.PI/2;if(t===1){scene.remove(f.g);falls.delete(id);f.onDone?.();}}accumulator+=dt;if(accumulator>=.12){accumulator=0;for(const t of burning.slice(0,20)){if(Math.hypot(t.x-camera.x,t.z-camera.z)>100)continue;emit(t.x,t.y+1.4,t.z,'fire',5);emit(t.x,t.y+2.1,t.z,'smoke',2);}}
 let n=0;for(let i=particles.length-1;i>=0;i--){const p=particles[i];p.life-=dt;if(p.life<=0){particles[i]=particles[particles.length-1];particles.pop();continue;}p.vy+=dt*(p.kind==='fire'||p.kind==='smoke'?.15:-9.8);p.x+=(p.vx+wind*.8)*dt;p.y+=p.vy*dt;p.z+=p.vz*dt;pos.set([p.x,p.y,p.z],n*3);col.set(p.color,n*3);size[n]=p.size*(p.kind==='smoke'?1+(1-p.life/p.max):1);opacity[n]=Math.min(1,p.life/p.max)*(p.kind==='smoke'?.42:.9);n++;}
 geo.setDrawRange(0,n);for(const a of Object.values(geo.attributes))a.needsUpdate=true;
 }};
}
