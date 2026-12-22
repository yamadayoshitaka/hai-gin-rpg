// Pure 2D-authoritative terrain editing; no GLB generation.
const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
export function applyHeightBrush(map,{x,z,radius=2,strength=1,mode='raise'}={}){
 if(!Number.isFinite(x)||!Number.isFinite(z)||!Number.isFinite(radius)||radius<1||radius>32||!Number.isFinite(strength)||strength<0||strength>100||!['raise','lower','smooth','flatten'].includes(mode))throw Error('invalid height brush');
 if(!Number.isInteger(map.width)||!Number.isInteger(map.height)||map.cells?.length!==map.width*map.height)throw Error('invalid map');
 const original=map.cells.map(c=>c.height),cells=map.cells.map(c=>({...c}));
 for(let j=0;j<map.height;j++)for(let i=0;i<map.width;i++){
  const distance=Math.hypot(i-x,j-z);if(distance>radius)continue;
  const index=j*map.width+i,weight=(1-distance/radius)**2,amount=strength*weight;
  let next=original[index];
  if(mode==='raise')next+=amount;
  else if(mode==='lower')next-=amount;
  else if(mode==='flatten')next+=(original[clamp(Math.round(z),0,map.height-1)*map.width+clamp(Math.round(x),0,map.width-1)]-next)*clamp(amount,0,1);
  else {
   let sum=0,count=0;for(let dz=-1;dz<=1;dz++)for(let dx=-1;dx<=1;dx++){const xx=i+dx,zz=j+dz;if(xx>=0&&xx<map.width&&zz>=0&&zz<map.height){sum+=original[zz*map.width+xx];count++;}}
   next+=(sum/count-next)*clamp(amount,0,1);
  }
  cells[index].height=Math.round(clamp(next,-20,100)*1000)/1000;
 }
 return {...map,cells};
}
