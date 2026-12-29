// Technical asset conversion: fixed 3x3 source atlas, periodic edge blending,
// approximate normal/roughness from luminance. Not scanned physical PBR.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),sharp=require('sharp');
const [source,out]=process.argv.slice(2);if(!source||!out)throw Error('usage: source-atlas.png output-directory');
const materials=[['cliff_slope',.88,1.4],['coast_inland',.88,.65],['forest_grass',.93,.75],['grass_rock',.84,.65],['mountain_pass',.9,1.15],['plateau',.9,.65],['road_gravel',.87,.75],['snow_rock',.68,.5],['riverbed',.48,1.05]];
const N=512,band=32;
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const at=(x,y,c)=>((y+N)%N*N+(x+N)%N)*3+c;
function tileable(data){
 let a=Float32Array.from(data);
 for(const axis of [0,1]){
 const b=a.slice();
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){
 const v=axis?y:x,d=Math.min(v,N-1-v);if(d>=band)continue;
 const t=.5*(1+Math.cos(Math.PI*d/band))*.5;
 for(let c=0;c<3;c++){const i=at(x,y,c),j=axis?at(x,N-1-y,c):at(N-1-x,y,c);b[i]=a[i]*(1-t)+a[j]*t;}
 }a=b;
 }return Buffer.from(a.map(Math.round));
}
const stats=(data)=>{let max=0,sum=0,n=0;for(let i=0;i<N;i++)for(let c=0;c<3;c++)for(const [a,b] of [[at(0,i,c),at(N-1,i,c)],[at(i,0,c),at(i,N-1,c)]]){const d=Math.abs(data[a]-data[b]);max=Math.max(max,d);sum+=d;n++;}return {max,mean:sum/n};};
(async()=>{
 fs.mkdirSync(out,{recursive:true});const m=await sharp(source).metadata();if(m.width!==m.height||m.width%3)throw Error('expected square 3x3 atlas');
 const size=m.width/3,records=[];
 for(let i=0;i<materials.length;i++){
 const [id,rough,strength]=materials[i],g=await sharp(source).extract({left:(i%3)*size+2,top:Math.floor(i/3)*size+2,width:size-4,height:size-4}).resize(N,N).removeAlpha().toColourspace('srgb').raw().toBuffer();
 const base=tileable(g),lum=new Float32Array(N*N);
 for(let j=0;j<lum.length;j++)lum[j]=(.2126*base[j*3]+.7152*base[j*3+1]+.0722*base[j*3+2])/255;
 const L=(x,y)=>lum[((y+N)%N)*N+(x+N)%N];
 const normal=Buffer.alloc(base.length),r=Buffer.alloc(base.length);
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){
 const dx=(L(x+1,y)-L(x-1,y))*strength,dy=(L(x,y+1)-L(x,y-1))*strength,len=Math.hypot(dx,dy,1);
 const k=at(x,y,0);normal[k]=Math.round(127.5*(1-dx/len));normal[k+1]=Math.round(127.5*(1+dy/len));normal[k+2]=Math.round(127.5*(1+1/len));r.fill(Math.round(255*clamp(rough+(L(x,y)-.5)*.18,.15,.99)),k,k+3);
 }
 const maps={},qa={};for(const [key,data] of [['albedo',base],['normal',tileable(normal)],['roughness',tileable(r)]]){
 const file=id+'_'+key+'.webp';let b=await sharp(data,{raw:{width:N,height:N,channels:3}}).webp({quality:key==='albedo'?90:86}).toBuffer();let q=stats(await sharp(b).removeAlpha().raw().toBuffer());if(q.mean>3||q.max>20)b=await sharp(data,{raw:{width:N,height:N,channels:3}}).webp({lossless:true}).toBuffer();fs.writeFileSync(path.join(out,file),b);
 const decoded=await sharp(b).removeAlpha().raw().toBuffer();maps[key]={file,sha256:sha(b),bytes:b.length};qa[key]=stats(decoded);
 if(qa[key].mean>3||qa[key].max>20)throw Error('seam tolerance '+id+' '+key+' '+JSON.stringify(qa[key]));
 }
 records.push({id,maps,qa});}
 fs.writeFileSync(path.join(out,'manifest.json'),JSON.stringify({source:'ChatGPT ImageGen 3x3 generated terrain texture atlas',sourceSha256:sha(fs.readFileSync(source)),resolution:N,normalRoughness:'approximate derived, not measured',materials:records},null,2)+'\n');
})().catch(e=>{console.error(e);process.exitCode=1});
