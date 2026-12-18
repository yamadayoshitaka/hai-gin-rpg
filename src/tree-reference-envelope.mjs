// Approximate crown volume from aligned orthographic silhouette sections.
// Elliptical cross sections are inferred, not measured internal geometry.
export function reconstructTreeEnvelope(front,side,{height,width,depth,segments=16}){
 if(![height,width,depth].every(v=>Number.isFinite(v)&&v>0)||!Number.isInteger(segments)||segments<8||segments>64)throw Error('Invalid scale');
 const profile=v=>{const b=v.bounds;const rows=v.sections;if(!b||!rows?.length)throw Error('Missing sections');const first=rows[0].y,last=rows.at(-1).y,max=Math.max(...rows.map(r=>r.width));if(!(last>first&&max>0))throw Error('Degenerate sections');return t=>{const y=first+(last-first)*t;let i=rows.findIndex(r=>r.y>=y);if(i<=0)return rows[i<0?rows.length-1:0].width/max;const a=rows[i-1],b=rows[i];return (a.width+(b.width-a.width)*(y-a.y)/(b.y-a.y))/max;};};
 const f=profile(front),s=profile(side),positions=[],indices=[],rings=64;
 for(let j=0;j<=rings;j++){const t=j/rings;for(let i=0;i<segments;i++){const a=i/segments*Math.PI*2;positions.push(Math.cos(a)*width*f(1-t)/2,t*height,Math.sin(a)*depth*s(1-t)/2);}}
 for(let j=0;j<rings;j++)for(let i=0;i<segments;i++){const a=j*segments+i,b=j*segments+(i+1)%segments;indices.push(a,a+segments,b,b,a+segments,b+segments);}
 return {positions,indices,method:'inferred-elliptical-envelope',status:'candidate',limitations:['not branch reconstruction','open ends','requires aligned views and calibrated scale']};
}
