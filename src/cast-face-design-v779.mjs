// Design first. All values are authored candidate sculpt targets, not measurements
// inferred from unavailable portraits. Preserve canonical black-haired male commander,
// blonde long-haired female commander, and silver-haired Lucia. No overwrite of E-series.
const rows=[
['commander-male',2,0x282523,0x51616a,0xd9af94,.18,.07,.12,-.12,.02,.10,.04,.04],
['commander-female',2,0xd7b58b,0x719ac1,0xedcbbf,-.24,.19,-.12,-.19,-.13,-.17,.05,-.08],
['lucia',4,0xbfc5ce,0x687c97,0xe4c5b6,-.15,-.06,.06,-.15,-.02,.05,.15,.04],
['garan',7,0xb8b8b0,0x7c8175,0xc7a38a,.40,-.28,.26,.20,.16,.16,.28,.17],
['iris',3,0xd8d0bd,0x7a9283,0xe8c4af,-.10,.25,-.15,-.12,.04,-.10,-.10,-.12],
['shion',10,0x262427,0x3c454c,0xc9a38f,-.17,-.16,.21,-.22,-.18,.09,.27,.19],
['kai',5,0x79573e,0x8b744e,0xdcb38f,-.06,.08,-.15,.06,.21,-.10,.13,.07],
['leon',8,0x514137,0x706854,0xb99377,.43,-.05,.25,.23,.22,.18,.13,.24],
['fio',7,0x8a5638,0x927949,0xe4bda2,-.03,.16,-.20,.01,.16,-.14,-.04,-.05],
['edo',3,0x493930,0x536a6a,0xd0ab93,.12,-.06,.11,.12,-.04,.12,.07,.13],
['mina',6,0x75513b,0x806443,0xe9c5ac,-.30,.36,-.28,-.18,-.18,-.28,-.14,-.19],
['noel',9,0x604b39,0x66805e,0xdbc0a4,-.12,.12,-.08,-.07,.09,.01,-.08,-.06],
['raizen',1,0x332b2a,0x5c5045,0xc3a089,.29,-.19,.23,.13,.12,.23,.24,.16],
['vald',11,0x9d9a95,0x777b7b,0xc7a38c,.35,-.21,.32,.11,-.05,.26,.28,.28],
['selika',5,0xa77b4d,0x657b99,0xecc9b5,-.22,.09,-.04,-.16,-.03,-.04,.04,-.11],
['zahar',4,0x766b65,0x514d46,0xcba891,.02,-.32,.31,-.07,-.18,.16,.19,.22],
['grad',6,0x392b28,0x6b5d48,0xba9277,.49,.02,.14,.31,.26,.28,.33,.33],
['altea',10,0xb09b70,0x6b8d74,0xe0bda5,-.11,-.09,.15,-.12,.03,.04,.20,.07],
['orphe',9,0x493b32,0x526e80,0xc9a78e,.23,-.10,.17,.07,.12,.19,.15,.09],
['meve',8,0x2f302f,0x607b65,0xd7b6a0,-.24,-.12,.12,-.21,-.09,.09,.21,.12],
['elne',11,0xb9b7b1,0x8d8fa0,0xe3c8bc,-.08,.12,-.04,-.11,-.15,-.05,-.13,-.02],
['vess',12,0xc9c8c2,0x727b82,0xc8a78e,.16,-.35,.35,.12,-.08,.23,.23,.29]
];
// id, same-sex hair catalog index, hair/iris/skin pigment, seven sculpt weights,
// brow angle, face identity profile. Real donor topology and independent hair meshes.
export const CAST_FACE_DESIGNS=Object.freeze(Object.fromEntries(rows.map(([id,hair,hairColor,iris,skin,jaw,cheek,nose,noseWidth,mouth,chin,brow,eyeTilt])=>[id,Object.freeze({id,hair,hairColor,iris,skin,shape:Object.freeze({JawWidth:jaw,CheekVolume:cheek,NoseProjection:nose,NoseWidth:noseWidth,MouthWidth:mouth,ChinLength:chin,BrowArc:brow}),eyeTilt,review:'candidate; not portrait-measured or approved'})])));
export const CAST_FACE_SOURCE='./assets/master-sources/blender/realistic-head-animation.glb';
export const CAST_FACE_MORPHS=Object.freeze(['emotionJoy','emotionAnger','emotionSad','emotionFun','surprised','blink_L','blink_R','viseme_A','viseme_I','viseme_U','viseme_E','viseme_O','jawOpen']);
