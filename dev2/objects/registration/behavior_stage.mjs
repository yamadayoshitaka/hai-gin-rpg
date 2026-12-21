import fs from 'node:fs';
import {planEffectBindings} from './effect_binding.mjs';
import {buildBehaviorPackage} from './behavior_package.mjs';
const p=JSON.parse(fs.readFileSync(0,'utf8'));
const effects=planEffectBindings({...p,objectId:p.structure.objectId});
const result=buildBehaviorPackage({...p,effects});
process.stdout.write(JSON.stringify(result));
