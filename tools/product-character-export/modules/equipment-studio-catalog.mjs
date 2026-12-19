import {REGENT_WEAPONS,REGENT_OUTFITS,REGENT_PARTS,REGENT_DEFAULT} from './regent-profile.mjs';
// Existing asset IDs remain stable. New equipment has independently authored GLBs.
export const ELEMENTS=Object.freeze({fire:'火',ice:'氷',lightning:'雷',water:'水',earth:'土',wind:'風',light:'光',dark:'闇'});
const attrs=(values=[])=>Object.freeze(Object.fromEntries(Object.keys(ELEMENTS).map((e,i)=>[e,values[i]??0])));
const sword=(label,attack,magic,element,weight,price,shape=null)=>({label,asset:label==='木製訓練剣'?'training_sword':'steel_sword',length:shape?.[0]*.715+.18||.895,attack,magic,element,weight,price,shape});
export const WEAPONS={none:{label:'なし',attack:8,magic:0,element:null,weight:0,price:0},
 steel_sword:sword('灰銀の片手剣',32,0,null,1.4,1200),
 training_sword:sword('木製訓練剣',8,0,null,.7,80),
 soldier_sword:sword('兵士の長剣',22,0,null,1.1,450,[.94,.94,.93,.88,0x9ea6ad,0x66666a,0x312a23]),
 iron_knight_sword:sword('鉄騎士剣',36,0,null,1.9,1700,[1.03,1.27,1.18,1.15,0x90979d,0x454b50,0x4b3123]),
 royal_guard_sword:sword('王国親衛剣',43,8,'light',1.5,3400,[1.07,.91,.92,1.18,0xd6dce0,0xd6a65c,0x451d24]),
 bastard_sword:sword('重装バスタードソード',49,0,null,2.7,4200,[1.16,1.42,1.25,1.30,0xaeb5ba,0x535b66,0x29292a]),
 duel_sword:sword('細身の決闘剣',29,10,'wind',.9,1900,[1.10,.66,.74,.72,0xc3ccd2,0x9a9ca0,0x282d39]),
 azure_sword:sword('蒼銀の騎士剣',39,18,'ice',1.4,3800,[1.04,1.03,1.02,1.10,0x7fa9d3,0xb8cfe4,0x1e3457]),
 fortress_sword:sword('城塞守備剣',34,10,'earth',1.8,2300,[.85,1.28,1.32,1.36,0x858b91,0x9a8066,0x433024]),
 relic_sword:sword('断刃の古剣',41,20,'dark',1.6,4300,[.97,1.10,1.13,.97,0x72737b,0x866b48,0x32262f]),
 holy_sword:sword('聖衛剣',45,26,'light',1.5,7200,[1.12,.86,.97,1.25,0xe1e3dd,0xd9b65c,0x4b3940]),
 silver_regalia:sword('灰銀の制式剣',52,14,'light',1.7,8600,[1.09,1.15,1.10,1.15,0xb6c1cc,0xbac0c5,0x202832])};
const slots=['chest','waist','shoulder','bracer','thigh','greave','boot','scabbard','gauntlet'];
const armor=(label,defense,magicDefense,weight,price,resist,style=null)=>({label,parts:[...slots],defense,magicDefense,weight,price,resist:attrs(resist),style});
export const OUTFITS={none:{label:'なし',parts:[],defense:0,magicDefense:0,weight:0,price:0,resist:attrs()},
 plate:armor('灰銀の剣士装甲',24,12,14,1800,[8,8,5,5,10,5,8,8]),
 leather:armor('革鎧',12,8,5,400,[5,8,14,5,5,10,3,3]),
 recruit_armor:armor('新兵軽装',9,5,4,250,[3,5,8,3,3,8,2,2],['leather',0x78604a,0x9b8063,.72,.78]),
 infantry_armor:armor('歩兵鎧',19,8,11,850,[8,5,4,5,12,4,3,3],['plate',0x8e949b,0x756650,.88,.88]),
 fortress_armor:armor('城兵防具',30,10,18,2200,[12,6,3,8,25,4,4,6],['plate',0x7b858c,0x595d61,1.12,1.0]),
 knight_armor:armor('騎士鎧',33,15,16,3200,[10,12,5,8,15,8,10,10],['plate',0xb5bec5,0x9b8761,1.05,.94]),
 royal_armor:armor('親衛隊鎧',37,23,15,5000,[15,12,10,10,14,12,25,16],['plate',0xc2c8d0,0xc49a51,.96,.91]),
 heavy_armor:armor('重装剣士鎧',48,12,24,5800,[18,10,4,10,30,5,8,10],['plate',0x515b66,0x888c91,1.24,1.0]),
 mobile_armor:armor('機動剣士装備',20,20,6,2600,[8,12,25,10,6,30,8,8],['leather',0x333d48,0x778e9a,.78,.72]),
 azure_armor:armor('蒼銀騎士鎧',35,30,13,5800,[10,40,15,25,10,15,12,12],['plate',0x7695b8,0xb1cce3,.92,.90]),
 ancient_armor:armor('古王国鎧',40,32,19,6800,[20,15,12,15,24,10,8,40],['plate',0x615b57,0xa78b54,1.15,.98]),
 silver_regalia_armor:armor('灰銀制式剣士鎧',43,38,17,9800,[22,22,20,20,24,20,35,30],['plate',0xb0bcc8,0xe1d6ba,1.09,.95])};
const swordIds=Object.keys(WEAPONS).filter(k=>k!=='none'),armorIds=Object.keys(OUTFITS).filter(k=>k!=='none');for(const [id,w] of Object.entries(WEAPONS))if(w.shape)w.asset=id;Object.assign(WEAPONS,REGENT_WEAPONS);Object.assign(OUTFITS,REGENT_OUTFITS);
export function partAsset(outfit,part,weapon='none'){if(OUTFITS[outfit]?.procedural)return outfit+'__'+part;if(part==='scabbard')return WEAPONS[weapon]?.shape?weapon+'_scabbard':part;return OUTFITS[outfit]?.style?outfit+'_'+part:part}
export const ornamentAsset=(outfit,part)=>['plate','leather'].includes(outfit)&&part!=='scabbard'&&Object.hasOwn(PARTS,part)?outfit+'_ornament_'+part:null;
export const JOBS=Object.freeze({swordsman:{label:'剣士',weapons:swordIds,outfits:armorIds},regent:{label:'宮廷魔導士（リュシア）',weapons:Object.keys(REGENT_WEAPONS),outfits:Object.keys(REGENT_OUTFITS)},shield:{label:'盾騎士'},knight:{label:'騎士'},thief:{label:'シーフ'},ninja:{label:'忍者'},monk:{label:'格闘家'},mage:{label:'魔法使い'},priest:{label:'僧侶'},archer:{label:'弓使い'},summoner:{label:'召喚士'}});
export const COVERAGE=Object.freeze({chest:.27,waist:.12,shoulder:.12,bracer:.09,thigh:.12,greave:.10,boot:.08,gauntlet:.10,regent_bodice:.27,regent_collar:.07,regent_sleeves:.12,regent_cape:.12,regent_fur:.06,regent_belt:.08,regent_skirt:.16,regent_boots:.08,regent_jewel:.04});
export function equipmentStats(selection={}){
 const state=normalize(selection),w=WEAPONS[state.weapon],a=OUTFITS[state.outfit],coverage=a.parts.reduce((n,p)=>n+(state.hidden.includes(p)?0:COVERAGE[p]||0),0);
 const resist=Object.fromEntries(Object.keys(ELEMENTS).map(e=>[e,Math.round(a.resist[e]*coverage)]));
 const weight=+(w.weight+a.weight*coverage).toFixed(1);
 return {weapon:state.weapon,outfit:state.outfit,attack:w.attack,magicAttack:w.magic,element:w.element,defense:Math.round(a.defense*coverage),magicDefense:Math.round(a.magicDefense*coverage),resist,weight,coverage,price:w.price+a.price,moveFactor:Math.max(.78,Math.min(1.12,1-(weight-15.4)*.012)),spFactor:Math.max(.85,Math.min(1.25,1+(weight-15.4)*.015))};
}
export function equipmentDamage(base,attacker,defender,element=null){
 const raw=Math.max(0,Number(base)||0),physical=raw*(attacker?attacker.attack/32:1)*(defender?124/(100+defender.defense):1);
 const e=element??attacker?.element,magic=attacker?.magicAttack||0;
 const elemental=e?raw*magic/32*(defender?112/(100+defender.magicDefense)*(1-(defender.resist[e]||0)/100):1):0;
 return physical+elemental;
}
export function equipmentSummary(state){const s=equipmentStats(state);return '攻撃 '+s.attack+' / 属性攻撃 '+s.magicAttack+(s.element?'（'+ELEMENTS[s.element]+'）':'')+' / 物理防御 '+s.defense+' / 魔法防御 '+s.magicDefense+' / 重量 '+s.weight+'kg / 価格 '+s.price+'G｜属性防御 '+Object.entries(ELEMENTS).map(([k,v])=>v+' '+s.resist[k]+'%').join('・')}
export const PARTS={chest:'胸甲',waist:'腰甲',shoulder:'肩甲（左右）',bracer:'前腕甲（左右）',thigh:'大腿甲（左右）',greave:'すね甲（左右）',boot:'足甲（左右）',scabbard:'剣の鞘',gauntlet:'手甲・指装甲（左右）'};
export const partsForJob=job=>job==='regent'?REGENT_PARTS:PARTS;
export const defaultForJob=job=>job==='regent'?{...REGENT_DEFAULT,hidden:[]}:{job,weapon:'none',outfit:'none',hand:'r',hidden:[]};
export const assetUrl=id=>'./assets/product-game/intake/equipment/'+(WEAPONS[id]?.asset||id)+'.glb?v=7.7.6-ornament1';
export const DEFAULT={job:'swordsman',weapon:'none',outfit:'none',hand:'r',hidden:[]};
export const KEY='hai-gin-equipment-studio-v1';
export function normalize(x={}){const job=Object.hasOwn(JOBS,x.job)?x.job:'swordsman',j=JOBS[job];return {job,weapon:j.weapons?.includes(x.weapon)?x.weapon:'none',outfit:j.outfits?.includes(x.outfit)?x.outfit:'none',hand:x.hand==='l'?'l':'r',hidden:Array.isArray(x.hidden)?x.hidden.filter(k=>Object.hasOwn(partsForJob(job),k)):[]}}
export function readSelection(){try{return normalize(JSON.parse(localStorage.getItem(KEY)||'{}'))}catch{return {...DEFAULT,hidden:[]}}}
export function saveSelection(x){const v=normalize(x);localStorage.setItem(KEY,JSON.stringify(v));return v}
export function fillChoices(job,weapon,outfit,state){job.replaceChildren(...Object.entries(JOBS).map(([id,j])=>new Option(j.label+(j.weapons?'':'（準備中）'),id)));job.value=state.job;const j=JOBS[state.job];weapon.replaceChildren(...['none',...(j.weapons||[])].map(id=>new Option(WEAPONS[id].label,id)));outfit.replaceChildren(...['none',...(j.outfits||[])].map(id=>new Option(OUTFITS[id].label,id)));weapon.value=state.weapon;outfit.value=state.outfit}
