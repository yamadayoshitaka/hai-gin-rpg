export function auditGroom(groups,base){
 const expected=['base','fringe','antenna_L','antenna_R','side_L','side_R','rear'],parts={...groups,base},report={parts:{},errors:[]};
 for(const id of expected){
 const g=parts[id];if(!g){report.errors.push(id+': missing');continue}
 const n=g.position.length/3,errors=[];
 if(!Number.isInteger(n)||n===0)errors.push('empty or invalid vertices');
 if(g.color.length!==n*3||g.uv.length!==n*2)errors.push('attribute length mismatch');
 if(g.index.length%3||!g.index.length)errors.push('invalid triangles');
 for(const a of [g.position,g.color,g.uv])if(!a.every(Number.isFinite))errors.push('nonfinite attribute');
 if(!g.index.every(i=>Number.isInteger(i)&&i>=0&&i<n))errors.push('index out of range');
 if(!g.uv.every(v=>v>=0&&v<=1))errors.push('UV out of range');
 report.parts[id]={vertices:n,triangles:g.index.length/3,errors};
 report.errors.push(...errors.map(e=>id+': '+e));
 }
 report.pass=report.errors.length===0;return report;
}
