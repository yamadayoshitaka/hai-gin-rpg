// Camera-relative spatial audio adapter. Coordinates use world units.
export function createSpatialAudioAdapter(context,{destination=context.destination}={}){
 const nodes=new WeakMap();
 function attach(audio){
  if(nodes.has(audio))return nodes.get(audio);
  const source=context.createMediaElementSource(audio);
  const panner=context.createPanner();
  panner.panningModel='HRTF';panner.distanceModel='inverse';
  // Distance attenuation is handled by the shared audio engine.
  panner.rolloffFactor=0;
  source.connect(panner);panner.connect(destination);
  nodes.set(audio,panner);return panner;
 }
 function position(node,p){
  const t=context.currentTime;
  node.positionX.setValueAtTime(p.x,t);node.positionY.setValueAtTime(p.y,t);node.positionZ.setValueAtTime(p.z,t);
 }
 function updateListener(p,forward,up={x:0,y:1,z:0}){
  const l=context.listener,t=context.currentTime;
  position(l,p);
  for(const axis of ['X','Y','Z']){
   l['forward'+axis].setValueAtTime(forward[axis.toLowerCase()],t);
   l['up'+axis].setValueAtTime(up[axis.toLowerCase()],t);
  }
 }
 return {attach,updateListener,updateEmitter:(audio,p)=>position(attach(audio),p),resume:()=>context.resume()};
}
