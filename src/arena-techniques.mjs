export const LEVEL_LABELS=Object.freeze({low:'下段',mid:'中段',high:'上段'});
export const MAX_CHAIN=5;
export const COMBO_TECHNIQUES=Object.freeze([
 {id:'rising',name:'昇竜三連斬',levels:['low','mid','high'],multiplier:1.45,description:'下から上へ斬り上げる三連撃'},
 {id:'falling',name:'落月三連斬',levels:['high','mid','low'],multiplier:1.45,description:'上から下へ崩す三連撃'},
 {id:'cross',name:'十文字斬り',levels:['mid','mid','high'],multiplier:1.35,description:'横斬り二回から上段へ'},
 {id:'four',name:'四方連斬',levels:['low','high','mid','low'],multiplier:1.65,description:'上下を切り替える四連撃'},
 {id:'five',name:'灰銀五連舞',levels:['mid','low','high','mid','high'],multiplier:1.85,description:'五連撃の最後に強化斬撃'}
].map(t=>Object.freeze({...t,levels:Object.freeze(t.levels)})));
export function recognizeTechnique(levels){return COMBO_TECHNIQUES.find(t=>t.levels.length===levels.length&&t.levels.every((x,i)=>x===levels[i]))||null}
export function enqueueAttack(buffer,command,count){if(!LEVEL_LABELS[command.level]||count+buffer.length>=MAX_CHAIN||buffer.some(c=>c.strong))return false;buffer.push({...command});return true}
export function techniqueDamage(base,technique){return Math.round(base*(technique?.multiplier??1))}
