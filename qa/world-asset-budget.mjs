// Static release gate: canonical GLB catalog, actual scene instances and shared render categories.
import fs from 'node:fs';
import path from 'node:path';
import {castleLodDetail} from '../src/world-render-policy.mjs';
const [mode,dir,out,baseline]=process.argv.slice(2);
const root=path.resolve(dir),stage=path.join(root,'stage-output');
const master=JSON.parse(fs.readFileSync(path.join(stage,'object-master.json')));
function inspect(file){
 const fd=fs.openSync(file,'r');
 try{
  const head=Buffer.alloc(20);fs.readSync(fd,head,0,20,0);
  if(head.toString('ascii',0,4)!=='glTF'||head.readUInt32LE(4)!==2||head.readUInt32LE(8)!==fs.fstatSync(fd).size)throw Error('Invalid GLB '+file);
  const b=Buffer.alloc(head.readUInt32LE(12));fs.readSync(fd,b,0,b.length,20);const d=JSON.parse(b.toString());
  const mesh=d.meshes??[],nodes=d.nodes??[],acc=d.accessors??[],mat=d.materials??[];
  const tiers=Array.from({length:3},()=>({draws:0,triangles:0,vertices:0,textureBindings:0}));
  function textureCount(m){let n=0;function visit(x){if(!x||typeof x!=='object')return;for(const [k,v] of Object.entries(x)){if(k.endsWith('Texture')&&v&&Number.isInteger(v.index))n++;else visit(v);}}visit(m);return n;}
  function walk(i,stack=new Set()){
   if(stack.has(i))throw Error('Node cycle');const n=nodes[i];if(!n)return;stack.add(i);
   if(Number.isInteger(n.mesh)){const m=mesh[n.mesh],category=castleLodDetail(n.name??m.name??''),inst=n.extensions?.EXT_mesh_gpu_instancing?.attributes??{},copies=acc[Object.values(inst)[0]]?.count??1;
    for(const p of m.primitives??[]){const v=acc[p.attributes?.POSITION]?.count??0,count=acc[p.indices]?.count??v,primitiveMode=p.mode??4,t=primitiveMode===4?Math.floor(count/3):primitiveMode===5||primitiveMode===6?Math.max(0,count-2):0;
     for(let band=0;band<3;band++)if(category+band<=2){tiers[band].draws++;tiers[band].triangles+=t*copies;tiers[band].vertices+=v*copies;tiers[band].textureBindings+=textureCount(mat[p.material]);}
    }
   }
   for(const child of n.children??[])walk(child,stack);stack.delete(i);
  }
  const scene=d.scenes?.[d.scene??0];if(!scene)throw Error('Missing scene '+file);for(const i of scene.nodes??[])walk(i);
  // Decoded GPU texture size: read headers, not compressed GLB byte size.
  let imagePixels=0,unknownImages=0;
  const binStart=28+b.length;
  for(const im of d.images??[]){
   let data;
   if(im.bufferView!==undefined){const v=d.bufferViews[im.bufferView];const size=Math.min(v.byteLength,65536);data=Buffer.alloc(size);fs.readSync(fd,data,0,size,binStart+(v.byteOffset??0));}
   else if(im.uri&&!im.uri.startsWith('data:')){const p=path.resolve(path.dirname(file),decodeURIComponent(im.uri));if(!p.startsWith(root+path.sep))throw Error('Image path escape');const f=fs.openSync(p,'r');try{data=Buffer.alloc(Math.min(fs.fstatSync(f).size,65536));fs.readSync(f,data,0,data.length,0);}finally{fs.closeSync(f);}}
   else if(im.uri?.startsWith('data:'))data=Buffer.from(im.uri.split(',')[1]??'','base64');
   let w=0,h=0;
   if(data?.length>=24&&data.toString('hex',0,8)==='89504e470d0a1a0a'){w=data.readUInt32BE(16);h=data.readUInt32BE(20);}
   else if(data?.[0]===255&&data?.[1]===216){let i=2;while(i+8<data.length){if(data[i++]!==255)continue;while(data[i]===255)i++;const marker=data[i++];if(marker===216||marker===217)continue;if(i+2>data.length)break;const len=data.readUInt16BE(i);if(len<2)break;if([192,193,194,195,197,198,199,201,202,203,205,206,207].includes(marker)){h=data.readUInt16BE(i+3);w=data.readUInt16BE(i+5);break;}i+=len;}}
   else if(data?.length>=30&&data.toString('ascii',12,16)==='VP8X'){w=1+data.readUIntLE(24,3);h=1+data.readUIntLE(27,3);}
   if(w&&h)imagePixels+=w*h;else unknownImages++;
  }
  return {tiers,materials:mat.length,images:(d.images??[]).length,imagePixels,unknownImages,geometryBytes:(d.bufferViews??[]).filter(v=>v.target===34962||v.target===34963).reduce((a,v)=>a+v.byteLength,0),fileBytes:fs.fstatSync(fd).size};
 }finally{fs.closeSync(fd);}
}
const files={},entries={};
for(const row of master.models){
 if(!row.available||!row.url)continue;
 const variants={base:row.url,...Object.fromEntries(Object.entries(row.lod_variants??{}).map(([k,v])=>['lod:'+k,v])),...Object.fromEntries(Object.entries(row.state_variants??{}).map(([k,v])=>['state:'+k,v]))};
 const refs={};
 for(const [key,rel] of Object.entries(variants)){
  const f=path.resolve(stage,decodeURIComponent(rel.split('?')[0]));if(!f.startsWith(root+path.sep))throw Error('Asset path escape '+rel);
  if(!f.endsWith('.glb'))continue;
  const id=path.relative(root,f);if(!files[id])files[id]=inspect(f);refs[key]=id;
 }
 entries[row.id]={category:row.category,refs};
}
const current={schema:1,entries,files,policy:'castleLodDetail + existing near/mid/far tiers; geometry and render cost estimates, not actual device FPS'};
const violations=[],newEntries=[];
if(mode==='gate'){
 const old=JSON.parse(fs.readFileSync(baseline));
 for(const [id,entry] of Object.entries(old.entries)){
  const next=entries[id];if(!next){violations.push({id,metric:'missing registered asset'});continue;}
  for(const [key,oldFile] of Object.entries(entry.refs)){
   const newFile=next.refs[key];if(!newFile){violations.push({id,key,metric:'missing LOD/state'});continue;}
   const a=old.files[oldFile],b=files[newFile];
   if(!a||!b)throw Error('Missing metrics');
   for(const metric of ['materials','images','imagePixels','unknownImages','geometryBytes'])if(b[metric]>a[metric])violations.push({id,key,metric,before:a[metric],after:b[metric]});
   for(let band=0;band<3;band++)for(const metric of ['draws','triangles','vertices','textureBindings'])if(b.tiers[band][metric]>a.tiers[band][metric])violations.push({id,key,band,metric,before:a.tiers[band][metric],after:b.tiers[band][metric]});
  }
 }
 for(const id of Object.keys(entries))if(!old.entries[id])newEntries.push(id);
 // New items remain catalog-only unless explicitly integrated and measured; report their coverage.
 current.newEntries=newEntries;current.violations=violations;current.passed=violations.length===0;
}
fs.writeFileSync(out,JSON.stringify(current,null,2));console.log(JSON.stringify({mode,assets:Object.keys(entries).length,files:Object.keys(files).length,newEntries,violations:violations.slice(0,30),violationCount:violations.length}));
if(violations.length)process.exitCode=1;
