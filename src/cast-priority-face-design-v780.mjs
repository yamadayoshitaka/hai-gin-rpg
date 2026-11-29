// First-priority six, approved concept portraits 2026-11-30.
// The portraits are slightly three-quarter, not calibrated orthographic scans.
// These are authored local anatomical adjustments in metres in v121 donor space;
// depth and hidden anatomy are inferred, and require visual comparison.
export const PRIORITY_SIX=Object.freeze({
 'commander-female':{label:'女性主人公',jaw:-.012,cheek:.0025,nose:-.0015,noseWidth:-.06,lip:.0009,mouthWidth:-.02,chin:-.001,brow:-.0006,eyeTilt:.012,age:0,skin:0xf0d1bd,hair:0xa68d66,hairStyle:2,browColor:0x68533e,iris:'blue-gray',sex:'female'},
 'commander-male':{label:'男性主人公',jaw:.075,cheek:-.0015,nose:.0018,noseWidth:.04,lip:-.0007,mouthWidth:.035,chin:-.003,brow:.0018,eyeTilt:-.014,age:0,skin:0xe3bfa3,hair:0xab936c,hairStyle:2,browColor:0x6b5843,iris:'steel-blue',sex:'male'},
 lucia:{label:'リュシア',jaw:-.037,cheek:.0018,nose:.0008,noseWidth:-.08,lip:.0004,mouthWidth:-.025,chin:-.001,brow:.0001,eyeTilt:.022,age:.13,skin:0xe8c6b6,hair:0xa6a1a1,hairStyle:4,browColor:0x6b6261,iris:'blue-gray',sex:'female'},
 garan:{label:'ガラン',jaw:.13,cheek:-.004,nose:.0037,noseWidth:.11,lip:-.0011,mouthWidth:.07,chin:-.005,brow:.003,eyeTilt:-.012,age:.72,skin:0xcaa486,hair:0xaaa7a1,hairStyle:7,browColor:0x77716c,iris:'gray-blue',sex:'male'},
 iris:{label:'イリス',jaw:-.022,cheek:.0032,nose:-.0017,noseWidth:-.035,lip:.0011,mouthWidth:.025,chin:.0013,brow:-.0008,eyeTilt:.004,age:0,skin:0xe9c3aa,hair:0x90704d,hairStyle:3,browColor:0x624a35,iris:'hazel-green',sex:'female'},
 shion:{label:'シオン',jaw:.035,cheek:-.0021,nose:.0018,noseWidth:-.055,lip:-.0008,mouthWidth:-.045,chin:-.003,brow:.0021,eyeTilt:.035,age:0,skin:0xcaa991,hair:0x252327,hairStyle:10,browColor:0x352b28,iris:'gray-brown',sex:'male'}
});
export const STAGE1_SOURCE='./assets/generated/neutral-face-v121.glb';
export const STAGE1_VERSION='P1-v121-v28';
export const STAGE1_MORPH_NAMES=Object.freeze({blink:'blink',smile:'emotionJoy',laugh:'emotionFun',angry:'emotionAnger',sad:'emotionSad',mouthOpen:'jawOpen',vowelA:'viseme_A',vowelI:'viseme_I',vowelU:'viseme_U',vowelE:'viseme_E',vowelO:'viseme_O'});
export const STAGE1_REFERENCE_RULE='Approved 2D concept images guide appearance, not certified 3D scan. Preserve E106 local asset; v121 v28 rebuild is a separate candidate.';
