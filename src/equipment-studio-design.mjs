// Approved design baseline: before mesh generation. All swords in metres, armor fitted normalized anatomical segments.
 // blade stations: [fraction from guard to tip, half-width mm, half-thickness mm].
 // Cross-section types: diamond, hex, lenticular. Grip axis +Y; guard y=.075; existing hilt motion contract retained.
export const SWORD_DESIGNS=Object.freeze({
 soldier_sword:{form:'diamond',stations:[[0,24,6],[.14,28,6],[.72,23,5],[.92,13,3],[1,.6,.5]],guard:'straight',pommel:'disk',gripMm:130,fuller:1,ornament:0},
 iron_knight_sword:{form:'hex',stations:[[0,33,8],[.16,39,8],[.74,34,7],[.90,22,4],[1,.7,.5]],guard:'block',pommel:'hex',gripMm:140,fuller:1,ornament:1},
 royal_guard_sword:{form:'lenticular',stations:[[0,23,5],[.14,26,6],[.76,19,4],[.94,8,2],[1,.5,.4]],guard:'swept',pommel:'gem',gripMm:130,fuller:2,ornament:3},
 bastard_sword:{form:'hex',stations:[[0,37,9],[.15,44,10],[.66,39,8],[.88,26,5],[1,.8,.5]],guard:'wing',pommel:'octagon',gripMm:150,fuller:2,ornament:1},
 duel_sword:{form:'diamond',stations:[[0,17,5],[.12,20,5],[.70,13,3.6],[.92,6,2],[1,.45,.35]],guard:'basket',pommel:'pear',gripMm:120,fuller:0,ornament:1},
 azure_sword:{form:'lenticular',stations:[[0,26,6],[.12,31,7],[.65,25,6],[.88,17,4],[1,.5,.4]],guard:'swept',pommel:'pear',gripMm:135,fuller:1,ornament:2},
 fortress_sword:{form:'hex',stations:[[0,34,9],[.18,39,9],[.72,36,8],[.88,23,5],[1,.8,.5]],guard:'block',pommel:'disk',gripMm:140,fuller:1,ornament:0},
 relic_sword:{form:'diamond',stations:[[0,27,7],[.12,34,7],[.48,30,6],[.55,24,5],[.62,29,6],[.83,22,4],[1,.6,.5]],guard:'hooked',pommel:'ring',gripMm:135,fuller:1,ornament:2},
 holy_sword:{form:'lenticular',stations:[[0,22,6],[.15,28,6],[.64,23,5],[.87,15,3],[1,.5,.4]],guard:'cross',pommel:'gem',gripMm:135,fuller:2,ornament:4},
 silver_regalia:{form:'hex',stations:[[0,29,7],[.13,36,8],[.62,32,7],[.85,22,5],[.94,11,3],[1,.6,.4]],guard:'wing',pommel:'octagon',gripMm:140,fuller:2,ornament:4}
});
 // chest and waist reference fit profiles are the same anatomical envelopes as the original rig.
 // thickness is normalized radial thickness; arcs in radians; segment endpoints are y=0 proximal, y=-1 distal.
 // Distinct shell cuts, layered lames, shoulder silhouette, ridge, skirt and badge geometry.
export const ARMOR_DESIGNS=Object.freeze({
 recruit_armor:{construction:'leather',shell:[.12,.82],arc:1.32,thickness:.028,ridge:.025,lames:1,shoulder:'pad',skirt:'short',badge:'none',rivets:4,boot:'soft'},
 infantry_armor:{construction:'plate',shell:[.08,.80],arc:1.48,thickness:.045,ridge:.055,lames:2,shoulder:'round',skirt:'split',badge:'bar',rivets:6,boot:'segmented'},
 fortress_armor:{construction:'plate',shell:[.04,.90],arc:1.60,thickness:.080,ridge:.065,lames:4,shoulder:'square',skirt:'plate',badge:'tower',rivets:8,boot:'heavy'},
 knight_armor:{construction:'plate',shell:[.08,.88],arc:1.56,thickness:.060,ridge:.10,lames:3,shoulder:'wing',skirt:'split',badge:'cross',rivets:6,boot:'segmented'},
 royal_armor:{construction:'plate',shell:[.06,.85],arc:1.53,thickness:.052,ridge:.095,lames:3,shoulder:'wing',skirt:'long',badge:'crown',rivets:8,boot:'pointed'},
 heavy_armor:{construction:'plate',shell:[.02,.94],arc:1.68,thickness:.10,ridge:.13,lames:5,shoulder:'square',skirt:'plate',badge:'bar',rivets:10,boot:'heavy'},
 mobile_armor:{construction:'leather',shell:[.17,.71],arc:1.20,thickness:.035,ridge:.035,lames:2,shoulder:'pad',skirt:'short',badge:'wing',rivets:4,boot:'soft'},
 azure_armor:{construction:'plate',shell:[.09,.84],arc:1.50,thickness:.054,ridge:.09,lames:3,shoulder:'point',skirt:'split',badge:'crystal',rivets:6,boot:'pointed'},
 ancient_armor:{construction:'plate',shell:[.05,.92],arc:1.62,thickness:.075,ridge:.075,lames:4,shoulder:'round',skirt:'long',badge:'sun',rivets:10,boot:'heavy'},
 silver_regalia_armor:{construction:'plate',shell:[.06,.91],arc:1.57,thickness:.067,ridge:.12,lames:4,shoulder:'point',skirt:'long',badge:'wing',rivets:8,boot:'segmented'}
});
export const ARMOR_SLOTS=Object.freeze(['chest','waist','shoulder','bracer','thigh','greave','boot','gauntlet']);
export const MOUNT_CONTRACT=Object.freeze({chest:'spine_01',waist:'spine_03',shoulder:'upperarm_l/r',bracer:'lowerarm_l/r',thigh:'thigh_l/r',greave:'calf_l/r',boot:'foot_l/r',gauntlet:'hand_l/r',scabbard:'spine_03',weapon:'hand_l/r'});
export const FIT_PROFILES=Object.freeze({chest:[[0,.42,.64],[.08,.65,.78],[.19,.87,.94],[.32,.98,1.02],[.46,.96,1.06],[.60,.85,.97],[.78,.72,.81],[.91,.73,.79],[1,.80,.83]],waist:[[0,.78,.78],[.18,.86,.85],[.35,.93,.94],[.54,1,1],[.73,.99,.98],[1,.94,.96]],shoulder:[[0,.55,.58],[.20,.97,.98],[.52,1,1], [1,.78,.80]],bracer:[[0,.95,.95],[.2,1,1],[.65,.80,.82],[1,.66,.70]],thigh:[[0,.93,.94],[.2,1,1],[.65,.82,.86],[1,.68,.73]],greave:[[0,.82,.88],[.24,1,1],[.60,.77,.83],[1,.54,.66]],boot:[[0,.75,.80],[.24,1,1],[.64,.98,.88],[1,.80,.65]],gauntlet:[[0,.80,.79],[.25,1,.95],[.65,.97,.91],[1,.74,.69]]});

// Ornament budget: modest relief, no spikes, no change to combat stats. Each style is independent.
export const ARMOR_ORNAMENTS=Object.freeze({plate:{motif:'wing',level:3,metal:0xb7a17b,cloth:0x26364d},leather:{motif:'leaf',level:1,metal:0xa18a65,cloth:0x554333},recruit_armor:{motif:'leaf',level:1},infantry_armor:{motif:'bar',level:1},fortress_armor:{motif:'tower',level:2},knight_armor:{motif:'cross',level:2},royal_armor:{motif:'crown',level:3},heavy_armor:{motif:'bar',level:2},mobile_armor:{motif:'wing',level:1},azure_armor:{motif:'crystal',level:3},ancient_armor:{motif:'sun',level:3},silver_regalia_armor:{motif:'wing',level:3}});

// v7.7.7: measured foot and pelvis-fitted hanging panels, derived from the original silver plate rig.
// cloth length relative to neck-to-hip span, front/back/side; width factor; boot plate count.
export const LOWER_ARMOR=Object.freeze({
 plate:{lengths:[.86,1.22,1.12],width:1,plates:6,cloth:0x26364d,trim:0xb09b75},
 leather:{lengths:[.48,.64,.55],width:.77,plates:0,cloth:0x594437,trim:0xa98a64},
 recruit_armor:{lengths:[.43,.58,.42],width:.70,plates:0,cloth:0x685344,trim:0xb69b76},
 infantry_armor:{lengths:[.65,.85,.70],width:.84,plates:3,cloth:0x3b454d,trim:0x9b896c},
 fortress_armor:{lengths:[.67,.85,.64],width:.95,plates:5,cloth:0x384044,trim:0xa5a091},
 knight_armor:{lengths:[.85,1.05,.95],width:1,plates:5,cloth:0x253b55,trim:0xb49b71},
 royal_armor:{lengths:[1.05,1.25,1.13],width:1.05,plates:5,cloth:0x612d3a,trim:0xd7b76b},
 heavy_armor:{lengths:[.70,.88,.72],width:1,plates:6,cloth:0x333a43,trim:0x999da5},
 mobile_armor:{lengths:[.43,.58,.45],width:.68,plates:0,cloth:0x2f4450,trim:0x849ba7},
 azure_armor:{lengths:[.83,1.08,.93],width:.94,plates:5,cloth:0x284e78,trim:0xb1cce3},
 ancient_armor:{lengths:[1.00,1.22,1.08],width:1.04,plates:6,cloth:0x4a3430,trim:0xb69558},
 silver_regalia_armor:{lengths:[.98,1.22,1.12],width:1.06,plates:6,cloth:0x263449,trim:0xe1d6ba}
});

// v7.7.8 cast wardrobe design ledger. Story identities from STORY_KEY_PEOPLE;
// commander identities and six established demographics from CHARACTER_CAST_V46.
// Other demographics, costume cuts and accessories are proposed designs, not approved portrait measurements.
// Each entry: id, label, gender, age, build, height cm, existing armor/weapon,
// garment cut, cloth/trim colors, shoulder drape, hem length / torso span, accessory.
// Never replace the approved face/hair masters or imply visual-reference parity.
const castWardrobeRows=[
 ['asshi','あっしー・モブ','male','forties','normal',170,'none','none','simple',0x796a59,0xbbac91,'none',.90,'none'],
 ['commander-male','男性主人公・軍師','male','twenties','normal',178,'silver_regalia_armor','silver_regalia','military',0x24364d,0xc4b18c,'half',.94,'command'],
 ['commander-female','女性主人公・軍師','female','twenties','ultraThin',166,'plate','steel_sword','military',0x263958,0xc9cbd3,'none',.86,'command'],
 ['lucia','リュシア・摂政','female','thirties','ultraThin',168,'none','none','regal',0x34435e,0xd6c0a0,'full',1.65,'scepter'],
 ['garan','ガラン・老騎士','male','seventies','normal',174,'knight_armor','iron_knight_sword','military',0x3a3c47,0x9b8a6e,'half',.85,'shield'],
 ['iris','イリス・治癒師','female','twenties','normal',160,'none','none','robe',0xe0ded4,0x708e9a,'mantle',1.42,'heal_staff'],
 ['shion','シオン・忍び頭','male','twenties','normal',174,'mobile_armor','none','scout',0x262a35,0x727c89,'none',.45,'daggers'],
 ['kai','カイ・盗賊・斥候','male','twenties','thin',172,'leather','none','scout',0x675042,0xb89a6e,'half',.55,'dagger'],
 ['leon','レオン・傭兵隊長','male','forties','normal',185,'heavy_armor','bastard_sword','military',0x513d35,0xa99a84,'half',.68,'belt'],
 ['fio','フィオ・工兵長','female','twenties','normal',162,'none','none','work',0x77604b,0xb8a37b,'none',.60,'tool'],
 ['edo','エド・元騎士・記録官','male','thirties','normal',175,'infantry_armor','soldier_sword','scribe',0x49515b,0xa89979,'half',.75,'book'],
 ['mina','ミナ・避難民の少女','female','under10','ultraThin',122,'none','none','simple',0x796a59,0xbbac91,'none',.90,'satchel'],
 ['noel','ノエル・森守・使節','female','twenties','thin',165,'none','none','forest',0x385746,0xb7a56d,'mantle',1.18,'staff'],
 ['raizen','ライゼン・国境将軍','male','forties','normal',185,'fortress_armor','iron_knight_sword','military',0x682d30,0xbfa174,'half',.82,'shield'],
 ['vald','ヴァルド・皇帝','male','sixties','normal',181,'royal_armor','royal_guard_sword','regal',0x6f2833,0xd6ad55,'full',1.28,'crown'],
 ['selika','セリカ・皇女','female','twenties','thin',163,'none','none','regal',0x7a394c,0xdab983,'full',1.52,'circlet'],
 ['zahar','ザハル・宰相','male','fifties','normal',175,'none','none','scribe',0x452f43,0xb89964,'mantle',1.36,'book'],
 ['grad','グラド・重装将軍','male','forties','normal',193,'heavy_armor','bastard_sword','military',0x4a292b,0x9f8b74,'half',.72,'shield'],
 ['altea','アルテア・女王','female','forties','thin',174,'none','none','regal',0x335b45,0xd2c393,'full',1.72,'scepter'],
 ['orphe','オルフェ・艦隊司令','male','forties','normal',184,'fortress_armor','fortress_sword','military',0x294b56,0xa9b6b9,'half',.76,'command'],
 ['meve','メーヴ・密偵長','female','thirties','thin',168,'mobile_armor','none','scout',0x253f37,0x879b85,'half',.48,'daggers'],
 ['elne','エルネ・最後の鐘守','female','thirties','thin',170,'none','none','robe',0x777c86,0xc6c1ad,'mantle',1.58,'staff'],
 ['vess','ヴェス・記録院長','male','seventies','normal',180,'ancient_armor','relic_sword','scribe',0x343139,0xa99a7e,'mantle',1.20,'book']
];
export const CAST_WARDROBES=Object.freeze(Object.fromEntries(castWardrobeRows.map(([id,label,sex,age,build,height,armor,weapon,cut,cloth,trim,drape,hem,accessory])=>[id,Object.freeze({id,label,sex,age,build,height,armor,weapon,cut,cloth,trim,drape,hem,accessory,reference:id==='commander-female'?'assets/story/characters/commander/female-master.webp':id==='commander-male'?'assets/story/panels/c01-s01-m01.webp':id==='lucia'?'assets/story/characters/lucia/master.webp':'assets/story-cinema/cast/'+id+'.webp',review:'proposed-costume; face and portrait fidelity unverified'})])));
