export const STRENGTH_LABELS=Object.freeze({weak:'弱',medium:'中',strong:'強'});
export const MAX_CHAIN=5;
// A completed command replaces its final ordinary strike with an existing full-body special clip.
export const COMBO_TECHNIQUES=Object.freeze([
 {id:'rising',name:'昇竜三連斬',strengths:['weak','medium','strong'],clip:'high_heavy',hitWindows:[[.40,.68]],multiplier:1.45,description:'弱・中・強から重い斬撃へ'},
 {id:'falling',name:'落月三連斬',strengths:['strong','medium','weak'],clip:'low_sweep',hitWindows:[[.40,.68]],multiplier:1.45,description:'強・中・弱から足払いへ'},
 {id:'cross',name:'十文字斬り',strengths:['medium','medium','strong'],clip:'double_slash',hitWindows:[[.26,.43],[.58,.78]],multiplier:1.35,description:'二方向から連続斬り、最後にダウン'},
 {id:'four',name:'四方連斬',strengths:['weak','strong','medium','weak'],clip:'circle_slash',hitWindows:[[.40,.68]],multiplier:1.65,description:'回転斬りで敵を吹き飛ばす'},
 {id:'five',name:'灰銀五連舞',strengths:['medium','weak','strong','medium','strong'],clip:'triple_slash',hitWindows:[[.23,.34],[.42,.54],[.71,.83]],multiplier:1.85,description:'連続斬撃の締めでダウン'},
 {id:'flurry',name:'乱舞連斬',strengths:['medium','strong','medium','weak'],clip:'triple_slash',hitWindows:[[.23,.34],[.42,.54],[.71,.83]],multiplier:1.7,description:'高速三連斬りを追加し最後に吹き飛ばす'},
 {id:'mighty',name:'渾身の一撃',strengths:['strong','strong','medium'],clip:'step_slash',hitWindows:[[.40,.68]],multiplier:3.2,description:'踏み込みから渾身の一撃、ガードを崩してダウン'}
].map(t=>Object.freeze({...t,strengths:Object.freeze(t.strengths),hitWindows:Object.freeze(t.hitWindows.map(Object.freeze))})));
export function recognizeTechnique(strengths){return COMBO_TECHNIQUES.find(t=>t.strengths.length===strengths.length&&t.strengths.every((x,i)=>x===strengths[i]))||null}
export function enqueueAttack(buffer,command,count){if(!STRENGTH_LABELS[command.strength]||count+buffer.length>=MAX_CHAIN)return false;buffer.push({...command,strong:false});return true}
export function techniqueDamage(base,technique){return Math.round(base*(technique?.multiplier??1))}
export function techniqueWindow(technique,phase){return technique?.hitWindows.findIndex(([a,b])=>phase>=a&&phase<=b)??-1}
export function techniqueImpact(technique,index){return {damage:techniqueDamage(index===technique.hitWindows.length-1?24:12,technique),knockdown:index===technique.hitWindows.length-1}}
