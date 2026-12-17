// Dimension-based candidate matching. Shape similarity is not yet implemented.
const axes=['width','depth','height'];
export function matchParts(target,records,{limit=5,maxScale=2}={}){
 if(!Number.isFinite(maxScale)||maxScale<1)throw Error('invalid scale limit');
 const known=axes.filter(a=>target.dimensions?.[a]!=null);
 if(!known.length||known.some(a=>!Number.isFinite(target.dimensions[a])||target.dimensions[a]<=0))throw Error('invalid target dimensions');
 return records.filter(r=>r.category===target.category&&r.type===target.type&&r.status==='approved').flatMap(r=>{
 if(axes.some(a=>!Number.isFinite(r.dimensions?.[a])||r.dimensions[a]<=0))return [];
 const scale=axes.map(a=>known.includes(a)?target.dimensions[a]/r.dimensions[a]:1);
 if(scale.some(s=>s>maxScale||s<1/maxScale))return [];
 const distance=Math.sqrt(known.reduce((sum,a)=>sum+Math.log(target.dimensions[a]/r.dimensions[a])**2,0)/known.length);
 return [{masterId:r.id,scale,dimensionDistance:distance,unobserved:axes.filter(a=>!known.includes(a)),status:'candidate'}];
 }).sort((a,b)=>a.dimensionDistance-b.dimensionDistance||a.masterId.localeCompare(b.masterId)).slice(0,limit);
}
export function fitAnchor(masterAnchor,targetAnchor,scale){
 const vectors=[masterAnchor,targetAnchor,scale];
 if(vectors.some(v=>!Array.isArray(v)||v.length!==3||!v.every(Number.isFinite))||scale.some(s=>s<=0))throw Error('invalid anchor or scale');
 return targetAnchor.map((x,i)=>x-masterAnchor[i]*scale[i]);
}
