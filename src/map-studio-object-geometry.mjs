// Geometry descriptors in metres; shared by catalog and map baking.
export function objectGeometry(def){
 const {width:w,height:h,depth:d}=def.dimensions;
 const parts=[];
 const box=(x,y,z,width,height,depth)=>parts.push({type:'box',position:[x,y,z],size:[width,height,depth]});
 switch(def.id){
 case 'guardrail-wood':
 for(const x of [-w/2+.1,0,w/2-.1])box(x,h/2,0,.18,h,d);
 for(const y of [h*.4,h*.8])box(0,y,0,w,.12,d*.65);
 break;
 case 'guardrail-stone':
 box(0,h*.45,0,w,h*.9,d);box(0,h*.95,0,w,h*.1,d*1.1);break;
 case 'stairs-stone':{
 const n=Math.ceil(h/.2);for(let i=0;i<n;i++)box(0,h*(i+1)/(2*n),-d/2+d*(i+.5)/n,w,h*(i+1)/n,d/n);break;}
 case 'slope-gentle':case 'slope-steep':
 parts.push({type:'wedge',vertices:[[-w/2,0,-d/2],[w/2,0,-d/2],[-w/2,0,d/2],[w/2,0,d/2],[-w/2,h,d/2],[w/2,h,d/2]],indices:[0,1,3,0,3,2,0,4,5,0,5,1,0,2,4,1,5,3,2,3,5,2,5,4]});break;
 case 'step-stone':case 'cliff-rock':box(0,h/2,0,w,h,d);break;
 default:throw Error('Unknown object '+def.id);
 }
 return {id:def.id,material:def.material,parts};
}
