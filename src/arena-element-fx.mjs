import * as T from 'three';
// Shared geometry and motion profiles, used by individual and instanced crowd combat.
export const ELEMENT_FX=Object.freeze({
 arcane:{color:0x9bdcff,shape:'orb',scale:[1,1,1.8],gravity:0,life:.50},
 fire:{color:0xff6127,shape:'flame',scale:[1,2,1],gravity:-2,life:.65},
 ice:{color:0xa9edff,shape:'crystal',scale:[.65,.65,3.2],gravity:5,life:.70},
 lightning:{color:0xc4a0ff,shape:'zigzag',scale:[1,1,2.5],gravity:0,life:.27},
 wind:{color:0xb1ffde,shape:'spiral',scale:[2,2,.65],gravity:0,life:.65},
 earth:{color:0xac8554,shape:'rock',scale:[1.4,1.2,1.4],gravity:8,life:.85},
 water:{color:0x47bfff,shape:'droplet',scale:[.9,1.8,1.1],gravity:5,life:.70},
 light:{color:0xffedb1,shape:'ray',scale:[.55,.55,3.5],gravity:-.5,life:.55},
 dark:{color:0x7850cb,shape:'void',scale:[1.6,1.6,1.6],gravity:0,life:.75},
 recovery:{color:0x8fffc3,shape:'cross',scale:[1,1,1],gravity:-1,life:.85}
});
export const fxKey=t=>t?.kind==='heal'||t?.status==='cleanse'?'recovery':ELEMENT_FX[t?.element]?t.element:'arcane';
export function elementGeometry(key){switch(key){
 case 'fire':return new T.ConeGeometry(.12,.42,7);
 case 'ice':return new T.OctahedronGeometry(.16);
 case 'lightning':{const p=[[-.10,0,-.30],[.09,.04,-.13],[-.06,-.02,.02],[.12,.02,.17],[0,0,.32]].map(a=>new T.Vector3(...a));return new T.TubeGeometry(new T.CatmullRomCurve3(p,false,'centripetal'),12,.021,4,false)}
 case 'wind':return new T.TorusGeometry(.19,.027,5,22,Math.PI*1.65);
 case 'earth':return new T.DodecahedronGeometry(.17,0);
 case 'water':return new T.SphereGeometry(.13,8,5);
 case 'light':return new T.CylinderGeometry(.025,.065,.48,6).rotateX(Math.PI/2);
 case 'dark':return new T.IcosahedronGeometry(.17,0);
 case 'recovery':{const shape=new T.Shape();shape.moveTo(-.045,.16);for(const [x,y] of [[.045,.16],[.045,.045],[.16,.045],[.16,-.045],[.045,-.045],[.045,-.16],[-.045,-.16],[-.045,-.045],[-.16,-.045],[-.16,.045],[-.045,.045]])shape.lineTo(x,y);shape.closePath();return new T.ShapeGeometry(shape)}
 default:return new T.IcosahedronGeometry(.13,1)
}}
export function elementVelocity(key,i,spread){const a=i*2.399963,k=.6+(i%7)*.16;let x=Math.cos(a)*spread*k,z=Math.sin(a)*spread*k,y=.5+(i%6)*.55;if(key==='fire'||key==='recovery'){x*=.45;z*=.45;y*=1.5}else if(key==='wind'){y*=.35;x*=1.5;z*=1.5}else if(key==='earth'){y*=1.4}else if(key==='dark'){x*=.6;z*=.6;y*=.3}else if(key==='lightning'){y*=.2;x*=1.6;z*=1.6}return new T.Vector3(x,y,z)}

export const FX_IMPACT=Object.freeze({fire:[2.7,1.15,1.1],ice:[2.0,.85,1.3],lightning:[1.6,1.5,.55],wind:[3.0,.55,1.2],earth:[2.8,.60,1.3],water:[2.5,.50,1.15],light:[2.0,2.2,1.0],dark:[2.4,1.1,1.2],arcane:[1.8,.8,.85],recovery:[1.5,1.8,1.25]});
export function glowTexture(){const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d'),g=x.createRadialGradient(32,32,0,32,32,32);g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(.18,'rgba(255,255,255,.8)');g.addColorStop(.48,'rgba(255,255,255,.25)');g.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=g;x.fillRect(0,0,64,64);return new T.CanvasTexture(c)}
