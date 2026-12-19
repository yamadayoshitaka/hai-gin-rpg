export const LEVEL_LABELS=Object.freeze({low:'下段',mid:'中段',high:'上段'});
export const MAX_CHAIN=5;
// A completed command replaces its final ordinary strike with an existing full-body special clip.
export const COMBO_TECHNIQUES=Object.freeze([
 {id:'rising',name:'昇竜三連斬',levels:['low','mid','high'],clip:'high_heavy',hitWindows:[[.40,.68]],multiplier:1.45,description:'下から斬り上げ、重い上段斬りでダウン'},
 {id:'falling',name:'落月三連斬',levels:['high','mid','low'],clip:'low_sweep',hitWindows:[[.40,.68]],multiplier:1.45,description:'下段の足払いでダウン'},
 {id:'cross',name:'十文字斬り',levels:['mid','mid','high'],clip:'double_slash',hitWindows:[[.26,.43],[.58,.78]],multiplier:1.35,description:'二方向から連続斬り、最後にダウン'},
 {id:'four',name:'四方連斬',levels:['low','high','mid','low'],clip:'circle_slash',hitWindows:[[.40,.68]],multiplier:1.65,description:'回転斬りで敵を吹き飛ばす'},
 {id:'five',name:'灰銀五連舞',levels:['mid','low','high','mid','high'],clip:'triple_slash',hitWindows:[[.23,.34],[.42,.54],[.71,.83]],multiplier:1.85,description:'連続斬撃の締めでダウン'},
 {id:'flurry',name:'乱舞連斬',levels:['mid','high','mid','low'],clip:'triple_slash',hitWindows:[[.23,.34],[.42,.54],[.71,.83]],multiplier:1.7,description:'高速三連斬りを追加し最後に吹き飛ばす'},
 {id:'mighty',name:'渾身の一撃',levels:['high','high','mid'],clip:'step_slash',hitWindows:[[.40,.68]],multiplier:3.2,description:'踏み込みから渾身の一撃、ガードを崩してダウン'}
].map(t=>Object.freeze({...t,levels:Object.freeze(t.levels),hitWindows:Object.freeze(t.hitWindows.map(Object.freeze))})));
export function recognizeTechnique(levels){return COMBO_TECHNIQUES.find(t=>t.levels.length===levels.length&&t.levels.every((x,i)=>x===levels[i]))||null}
export function enqueueAttack(buffer,command,count){if(!LEVEL_LABELS[command.level]||count+buffer.length>=MAX_CHAIN)return false;buffer.push({...command,strong:false});return true}
export function techniqueDamage(base,technique){return Math.round(base*(technique?.multiplier??1))}
export function techniqueWindow(technique,phase){return technique?.hitWindows.findIndex(([a,b])=>phase>=a&&phase<=b)??-1}
export function techniqueImpact(technique,index){return {damage:techniqueDamage(index===technique.hitWindows.length-1?24:12,technique),knockdown:index===technique.hitWindows.length-1}}
