// DEV2 provisional guardrail GLB fit. Normalize local footprint and bottom before terrain placement.
// This is a diagnostic-only visual fit; it does not certify dimensions or collision.
export function fitGuardrailTemplate(template,THREE,{pitchM=2.4,maxHeightM=3}={}){
 if(!template||!THREE?.Box3||!Number.isFinite(pitchM)||pitchM<=0||!Number.isFinite(maxHeightM)||maxHeightM<=0)throw Error('invalid GLB fit arguments');
 template.updateMatrixWorld(true);
 const box=new THREE.Box3().setFromObject(template);
 if(box.isEmpty())throw Error('guardrail GLB has empty bounds');
 const size=box.getSize(new THREE.Vector3()),center=box.getCenter(new THREE.Vector3());
 if(![size.x,size.y,size.z,center.x,center.y,center.z].every(Number.isFinite)||Math.max(size.x,size.z)<1e-6||size.y<1e-6)throw Error('invalid guardrail GLB bounds');
 // Prefer the longest horizontal axis as the authored rail span.
 const span=Math.max(size.x,size.z);
 const scale=Math.min(pitchM/span,maxHeightM/size.y);
 if(!Number.isFinite(scale)||scale<=0)throw Error('invalid guardrail scale');
 const wrapper=new THREE.Group();
 template.position.x-=center.x;template.position.z-=center.z;template.position.y-=box.min.y;
 wrapper.add(template);wrapper.scale.setScalar(scale);
 return {template:wrapper,scale,localSpanAxis:size.x>=size.z?'x':'z',estimatedHeightM:size.y*scale,estimatedSpanM:span*scale,provisional:true};
}
