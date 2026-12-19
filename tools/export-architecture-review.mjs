import fs from 'node:fs';
import {compileBuilding} from '../src/building-compiler.mjs';
const master=JSON.parse(fs.readFileSync('data/map-studio/objects.json'));
const ids=['royal-castle','house','house-garden','church','dam','bridge','tower','clock-tower','guardrail-wood','guardrail-stone','capital-iron-fence'];
const models=ids.map(id=>{const c=compileBuilding(master,'arch-assembly-'+id);return {id,bounds:c.bounds,leaves:c.leaves.map(({shape,material,matrix,path})=>({shape,material,matrix,path})),lights:c.lights,stats:c.stats,mapFeatures:c.mapFeatures};});
fs.mkdirSync('qa-reports/dev-architecture',{recursive:true});
fs.writeFileSync('qa-reports/dev-architecture/compiled-models.json',JSON.stringify({materials:master.architectureMaterials,models}));
fs.writeFileSync('qa-reports/dev-architecture/report.json',JSON.stringify({version:1,geometrySource:'compileBuilding (runtime matrices)',source:'architecture-references.json',verificationStatus:'candidate',models:models.map(({id,bounds,stats,lights,mapFeatures})=>({id,bounds,stats,lights:lights.length,features:mapFeatures.length}))},null,2)+'\n');
