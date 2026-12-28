const percent=['snow','wet','burn','destruction','regrowth','windStrength'];
export function effectState(input={}){
 const s={season:0,snow:0,wet:0,burn:0,destruction:0,regrowth:0,windStrength:0,windDirection:0,temperatureC:15,...input};
 if(!Number.isInteger(s.season)||s.season<0||s.season>3||percent.some(k=>!Number.isFinite(s[k])||s[k]<0||s[k]>100)||!Number.isFinite(s.windDirection)||s.windDirection<0||s.windDirection>360||!Number.isFinite(s.temperatureC))throw RangeError('effect state');
 return s;
}
export function effectProfile(input,lod){
 const s=effectState(input);if(!['near','adjacent','middle','far'].includes(lod))throw Error('lod');
 return {snowBlend:s.snow/100,wetBlend:s.wet/100,charBlend:s.burn/100,vegetationVisibility:(1-s.burn/100)*(1-s.destruction/100),particles:lod==='near'?1:lod==='adjacent'||lod==='middle'?0.25:0,windAnimation:lod!=='far'};
}
