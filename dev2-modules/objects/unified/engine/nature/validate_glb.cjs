/** Khronos validation of all three LODs, without granting visual approval. */
const fs=require('node:fs'),path=require('node:path'),validator=require('gltf-validator');
(async()=>{
 const root=process.argv[2],recipes=JSON.parse(fs.readFileSync(path.join(__dirname,'recipes.json'))).items;
 const selected=process.argv.slice(3);if(selected.some(k=>!recipes.some(r=>r.key===k))||new Set(selected).size!==selected.length)throw Error('unknown or duplicate recipe key');
 for(const {key} of recipes.filter(r=>!selected.length||selected.includes(r.key))){
  const folder=path.join(root,key),p=path.join(folder,'candidate.json'),meta=JSON.parse(fs.readFileSync(p)),results=[];
  for(const row of meta.models){
   const file=path.join(folder,row.file),bytes=fs.readFileSync(file);
   const result=await validator.validateBytes(new Uint8Array(bytes),{uri:row.file,maxIssues:100});
   const {numErrors:errors,numWarnings:warnings,messages}=result.issues;
   results.push({level:row.level,errors,warnings,messages});
   if(errors||warnings)console.error(key,row.level,JSON.stringify(result.issues));
  }
  meta.validation={errors:results.reduce((n,r)=>n+r.errors,0),warnings:results.reduce((n,r)=>n+r.warnings,0),levels:results};
  fs.writeFileSync(p,JSON.stringify(meta,null,2)+'\n');
  if(meta.validation.errors||meta.validation.warnings)process.exitCode=1;
 }
})().catch(e=>{console.error(e);process.exitCode=1});
