// DEV2 animation-master candidate poses. These are NOT approved or automatically bound.
// Pure numeric definitions shared by studio preview and later reviewed runtime integration.
export const PHYSICS_MOTIONS=Object.freeze({
 fall:{duration:.8,loop:false,bones:{spine03:[.16,0,0],spine04:[.12,0,0],upperarm01L:[-.35,0,.20],upperarm01R:[-.35,0,-.20],upperleg01L:[.10,0,0],upperleg01R:[-.08,0,0]}},
 land:{duration:.6,loop:false,bones:{spine03:[.26,0,0],spine04:[.12,0,0],upperleg01L:[-.30,0,0],upperleg01R:[-.30,0,0],lowerleg01L:[.45,0,0],lowerleg01R:[.45,0,0]}},
 swim:{duration:1.2,loop:true,bones:{spine03:[.12,0,0],upperarm01L:[-.6,0,0],upperarm01R:[.6,0,0],upperleg01L:[.25,0,0],upperleg01R:[-.25,0,0]}},
 swim_tread:{duration:1.4,loop:true,bones:{spine03:[.06,0,0],upperarm01L:[-.3,0,.18],upperarm01R:[-.3,0,-.18],upperleg01L:[.18,0,0],upperleg01R:[-.18,0,0],lowerleg01L:[-.22,0,0],lowerleg01R:[.22,0,0]}},
 dive:{duration:1.2,loop:true,bones:{spine03:[.14,0,0],spine04:[.07,0,0],upperarm01L:[-.65,0,0],upperarm01R:[.65,0,0],upperleg01L:[.35,0,0],upperleg01R:[-.35,0,0],lowerleg01L:[-.25,0,0],lowerleg01R:[.25,0,0]}},
 slash_down:{duration:.85,loop:false,bones:{spine03:[-.12,0,0],spine04:[-.2,0,0],upperarm01L:[-.35,0,.15],upperarm01R:[-1.1,0,-.25],lowerarm01R:[-.45,0,0],upperleg01L:[.2,0,0]}},
 slash_diag:{duration:.9,loop:false,bones:{spine03:[-.15,.1,0],spine04:[-.25,.1,0],upperarm01L:[-.25,0,.15],upperarm01R:[-.85,.15,-.35],lowerarm01R:[-.35,0,0],upperleg01R:[.2,0,0]}},
 thrust:{duration:.75,loop:false,bones:{spine03:[-.1,0,0],spine04:[-.12,0,0],upperarm01L:[-.25,0,.1],upperarm01R:[-.95,0,0],lowerarm01R:[-.15,0,0],upperleg01L:[.25,0,0]}},
 drown:{duration:1.5,loop:false,bones:{spine03:[.34,0,.10],spine04:[.18,0,0],upperarm01L:[-.70,0,.28],upperarm01R:[-.70,0,-.28],upperleg01L:[.12,0,0],upperleg01R:[-.12,0,0]}}
});
export function motionFactor(id,elapsed){
 const motion=PHYSICS_MOTIONS[id];
 if(!motion||!Number.isFinite(elapsed)||elapsed<0)throw Error('invalid animation master motion');
 const t=motion.loop?(elapsed%motion.duration)/motion.duration:Math.min(1,elapsed/motion.duration);
 if(id==='swim'||id==='swim_tread'||id==='dive')return Math.sin(2*Math.PI*t);
 if(id==='fall')return .35+.65*Math.sin(Math.PI*t);
 if(id==='drown')return Math.min(1,t*2.5)*(.75+.25*Math.sin(5*Math.PI*t));
 return Math.sin(Math.PI*t);
}
export function missingMotionBones(id,boneNames){
 if(!PHYSICS_MOTIONS[id]||!boneNames||typeof boneNames.has!=='function')throw Error('invalid motion bones');
 return Object.keys(PHYSICS_MOTIONS[id].bones).filter(name=>!boneNames.has(name));
}
