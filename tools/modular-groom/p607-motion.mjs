// UV.v follows root-to-tip. Keep base and roots stationary.
export function addHairMotion(THREE,root,{amplitude=.006}={}){
 if(!Number.isFinite(amplitude)||amplitude<0||amplitude>.03)throw Error('Invalid hair amplitude');
 const tracks=[];
 for(const mesh of root.children){
  if(!mesh.isMesh||mesh.name==='Hair_base')continue;
  const g=mesh.geometry,p=g.getAttribute('position'),uv=g.getAttribute('uv');
  if(!p||!uv)continue;
  const targets=[];
  for(const axis of [0,2]){
   const delta=new Float32Array(p.count*3);
   for(let i=0;i<p.count;i++){
    const t=Math.max(0,Math.min(1,uv.getY(i))),w=t*t*(3-2*t);
    delta[i*3+axis]=amplitude*w;
   }
   targets.push(new THREE.BufferAttribute(delta,3));
  }
  g.morphTargetsRelative=true;g.morphAttributes.position=targets;mesh.updateMorphTargets();
  const phase=tracks.length*.37,values=[];
  for(let i=0;i<=16;i++){const a=i/16*Math.PI*2;values.push(Math.sin(a+phase),Math.cos(a+phase)*.5)}
  tracks.push(new THREE.NumberKeyframeTrack(mesh.name+'.morphTargetInfluences',Array.from({length:17},(_,i)=>i/8),values));
 }
 return new THREE.AnimationClip('HairSway',2,tracks);
}
