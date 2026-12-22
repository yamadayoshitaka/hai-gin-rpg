export function sculpt(map,x,z,{radius=5,amount=4,mode='raise'}={}){
 if(!Number.isFinite(radius)||radius<1||radius>32||!Number.isFinite(amount)||amount<0||amount>100||!['raise','lower','smooth'].includes(mode))throw Error('invalid brush');
 const old=map.cells.map(c=>c.height);
 for(let j=0;j<map.height;j++)for(let i=0;i<map.width;i++){const d=Math.hypot(i-x,j-z);if(d>=radius)continue;const k=j*map.width+i,w=(1-d/radius)**2;let h=old[k];if(mode==='smooth'){let sum=0,n=0;for(let b=Math.max(0,j-1);b<=Math.min(map.height-1,j+1);b++)for(let a=Math.max(0,i-1);a<=Math.min(map.width-1,i+1);a++){sum+=old[b*map.width+a];n++;}h+=(sum/n-h)*w;}else h+=(mode==='raise'?1:-1)*amount*w;map.cells[k].height=Math.max(-20,Math.min(100,Math.round(h*100)/100));}
 return map;
}
