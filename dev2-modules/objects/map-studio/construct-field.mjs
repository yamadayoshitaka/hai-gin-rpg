/** No output layout besides the one selected in the canonical screen/world hierarchy. */
import {readFileSync,writeFileSync,renameSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {planStatus,materializeField} from './field-construction.mjs';
const read=u=>JSON.parse(readFileSync(u,'utf8'));
const hierarchy=read(new URL('./world-hierarchy.json',import.meta.url));
const layouts=hierarchy.nodes.filter(x=>x.layoutPath).map(x=>x.layoutPath);
if(layouts.length!==1||!/^[-\w]+\.json$/.test(layouts[0]))throw Error('single canonical layout required');
const path=new URL('./'+layouts[0],import.meta.url),layout=read(path),registry=read(new URL('../registry.json',import.meta.url));
const {planned,resolution,...report}=planStatus(layout,registry);
console.log(JSON.stringify(report,null,2));
const automatic=process.argv.includes('--apply-if-ready');
if(automatic&&(!report.ready||layout.placements.length||layout.constructionStatus!=='waiting-for-visual-approval')){
 console.log('Canonical placements unchanged: incomplete approvals or existing user placements.');
}
if(process.argv.includes('--apply')||(automatic&&report.ready&&layout.placements.length===0&&layout.constructionStatus==='waiting-for-visual-approval')){
 const result=materializeField(layout,registry); // no file mutation until all approvals and compile pass
 const filename=fileURLToPath(path),tmp=filename+'.construct.tmp';
 writeFileSync(tmp,JSON.stringify(result,null,2)+'\n');renameSync(tmp,filename);
 console.log('Persisted canonical approved 2D placements: '+result.placements.length);
}
