// Build real THREE.AnimationClip keyframe tracks from animation-master candidate definitions.
// No GLB export, registry approval, or runtime assignment is performed here.
import {PHYSICS_MOTIONS,motionFactor,missingMotionBones} from './animation-master-physics.mjs';
export function buildCandidateClips(THREE,root,{fps=30}={}){
 if(!THREE?.AnimationClip||!THREE?.QuaternionKeyframeTrack||!THREE?.Euler||!root?.traverse||!Number.isFinite(fps)||fps<1||fps>120)throw Error('invalid animation clip builder input');
 const bones=new Map();
 root.traverse(obj=>{if(obj.isBone){if(!bones.has(obj.name))bones.set(obj.name,[]);bones.get(obj.name).push(obj)}});
 const result={clips:{},missing:{}};
 for(const [id,motion] of Object.entries(PHYSICS_MOTIONS)){
  const missing=missingMotionBones(id,new Set(bones.keys()));
  if(missing.length){result.missing[id]=missing;continue}
  const frames=Math.ceil(motion.duration*fps),times=Array.from({length:frames+1},(_,i)=>motion.duration*i/frames),tracks=[];
  for(const [name,angles] of Object.entries(motion.bones)){
   for(const bone of bones.get(name)){
    // UUID track targets the exact bone, avoiding ambiguity across 17 skins.
    const base=bone.quaternion.clone(),values=[];
    for(const t of times){
     const factor=motionFactor(id,t);
     const delta=new THREE.Quaternion().setFromEuler(new THREE.Euler(...angles.map(v=>v*factor)));
     const q=base.clone().multiply(delta).normalize();
     values.push(q.x,q.y,q.z,q.w);
    }
    tracks.push(new THREE.QuaternionKeyframeTrack(bone.uuid+'.quaternion',times,values));
   }
  }
  result.clips[id]=new THREE.AnimationClip(id,motion.duration,tracks);
 }
 return result;
}
