// Parametric image-annotation driven reconstruction using existing reusable parts.
// Image-derived values are normalized 2D positions and sampled colors; metric depth
// and hidden surfaces are explicit authored priors, never fabricated measurements.
const boxOf=(spec,key)=>{
 const b=spec.visibleMeasurements?.[key]?.normalizedBox;
 if(!Array.isArray(b)||b.length!==4||b.some(v=>!Number.isFinite(v)||v<0||v>1)||b[0]>=b[2]||b[1]>=b[3])throw Error('Invalid reference annotation '+key);
 return b;
};
export function reconstructFacade(spec){
 const {facadeWidth:width,frontZ:z,baselineHeight:h,height}=spec.designPrior||{};
 if(![width,z,h,height].every(Number.isFinite)||width<=0||h<=0||height<=h)throw Error('Invalid design prior');
 const parts=[];
 const part=(id,objectId,position,scale,rotation=[0,0,0])=>parts.push({id:'ref-'+id,objectId,position,scale,rotation});
 const arch=boxOf(spec,'central-arch'),cx=(arch[0]+arch[2])/2;
 const towers=['central-spire','left-inner-spire','right-inner-spire','left-outer-spire','right-outer-spire','mid-left-spire','mid-right-spire'];
 for(const name of towers){
  const [l,t,r,b]=boxOf(spec,name),rawX=((l+r)/2-cx)*width/.82,x=name==='central-spire'?rawX:Math.sign(rawX)*Math.max(5.4,Math.abs(rawX));
  const dia=Math.max(4,Math.min(8,(r-l)*width/.82*1.1)),top=Math.min(height-1.25,h+(1-t)*17),roofH=Math.max(4,Math.min(12,(b-t)*height*1.1));
  const y=top-roofH,base=name==='central-spire'?h-1:.5,zz=z+(name.includes('outer')?6:2);
  part(name+'-shaft','arch-part-reference-tower',[x,base,zz],[dia,y-base,dia]);
  part(name+'-base-band','arch-part-reference-tower',[x,y-.55,zz],[dia*1.16,.65,dia*1.16]);
  part(name+'-roof','arch-part-reference-spire',[x,y,zz],[dia*1.22,roofH,dia*1.22]);
  part(name+'-finial','arch-part-royal-gilt',[x,top,zz],[.16,1.1,.16]);
  if(name!=='central-spire'){
   part(name+'-window','arch-part-glass-old',[x,base+(y-base)*.5,zz+dia/2+.08],[dia*.28,2,.15]);
   part(name+'-banner','arch-part-reference-banner',[x,Math.max(7,y-13),zz+dia/2+.14],[dia*.42,10,.12]);
   part(name+'-capital','arch-part-reference-tower',[x,y-.95,zz],[dia*1.24,.6,dia*1.24]);
  }
 }
 // Front window bands and monumental arched entrance are attached outside the actual front wall.
 for(const side of [-1,1])for(let i=0;i<3;i++){
  const x=side*(6+i*7.5);
  for(const y of [5.9,11,16,21,26])part('window-'+side+'-'+i+'-'+y,'arch-assembly-royal-window',[x,y,z+.32],[.8,.82,.65]);
 }
 for(let i=0;i<2;i++)part('central-arch-'+i,'arch-assembly-royal-arch',[0,i===0?.5:15.5,z+.7],[i===0?1.8:1.35,i===0?1.15:1.2,1]);
 // Visible central upper pavilion, layered wings and stone buttresses. Rear
 // facade is a clearly authored continuation, not a claim of photo measurement.
 part('upper-pavilion','arch-part-stone-limestone',[0,h,-22],[21,8,21]);
 part('upper-pavilion-roof','arch-part-reference-gable',[0,h+8,-22],[22,9,22]);
 for(const side of [-1,1]){
   part('upper-wing-'+side,'arch-part-stone-limestone',[side*20,h,-19],[13,4.3,23]);
   part('upper-wing-roof-'+side,'arch-part-reference-gable',[side*20,h+4.3,-19],[14,6,24],[0,90,0]);
   for(const depth of [-37,-12]){
     const x=side*27;
     part('side-tower-'+side+'-'+depth,'arch-part-reference-tower',[x,.5,depth],[6.5,34,6.5]);
     part('side-crown-'+side+'-'+depth,'arch-part-reference-tower',[x,34.5,depth],[7.7,.7,7.7]);
     part('side-roof-'+side+'-'+depth,'arch-part-reference-spire',[x,35.1,depth],[7.8,8.4,7.8]);
   }
   for(const yy of [6,15,24]){
     part('side-arch-'+side+'-'+yy,'arch-assembly-royal-window',[side*30.55,yy,-23],[1.25,1.1,.85],[0,side*90,0]);
     part('back-arch-'+side+'-'+yy,'arch-assembly-royal-window',[side*13,yy,-40.5],[1.3,1.15,.9],[0,180,0]);
   }
   for(const xx of [8,22]){
     part('front-buttress-'+side+'-'+xx,'arch-part-stone-limestone',[side*xx,.5,z+1],[1.25,29,2.1]);
   }
   part('pavilion-window-'+side,'arch-assembly-royal-window',[side*5,h+1,-11.4],[1.45,1.7,.8]);
 }
 // Low front stair/terrace, preserving the existing ground-level doorway.
 for(let i=0;i<5;i++)part('entry-step-'+i,'arch-part-stone-deck',[0,0,z+6.8-i*1.17],[7,(i+1)*.1,1.2]);
 return parts;
}
export function resizedAssembly(master,id,newId,dimensions){
 const source=master.objects.find(o=>o.id===id);
 if(!source||source.model?.type!=='building-assembly'||typeof newId!=='string'||!newId||master.objects.some(o=>o.id===newId))throw Error('Invalid assembly variant');
 const axes=['width','height','depth'],scale=axes.map(k=>{
  const n=dimensions[k]/source.dimensions[k];if(!Number.isFinite(n)||n<.25||n>4)throw Error('Assembly dimension out of range: '+k);return n;
 });
 const o=structuredClone(source);o.id=newId;o.name=source.name+'（寸法変更）';o.dimensions={...dimensions};
 o.design.dimensionScale=scale.map((n,i)=>n*(source.design.dimensionScale?.[i]??1));
 const remap=p=>p.startsWith(id+'/')?newId+p.slice(id.length):p;
 if(o.physics?.supportGroups)o.physics.supportGroups=o.physics.supportGroups.map(g=>({...g,faces:g.faces.map(f=>Array.isArray(f)?f.map(remap):remap(f)),dependents:g.dependents.map(remap)}));
 if(o.physics?.attachments)o.physics.attachments=o.physics.attachments.map(a=>({...a,support:remap(a.support),dependents:a.dependents.map(remap)}));
 o.provenance={...o.provenance,derivedFrom:id,verificationStatus:'unverified',qualityReportRef:null};
 delete o.physics?.estimatedVolumeM3;delete o.physics?.estimatedMassKg;
 return o;
}
