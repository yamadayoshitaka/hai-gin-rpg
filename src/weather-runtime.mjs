export const WEATHER={clear:{rain:0,wind:0.2,wave:0.15,fog:0},cloudy:{rain:0,wind:0.4,wave:0.3,fog:.15},rain:{rain:.65,wind:.5,wave:.5,fog:.3},storm:{rain:1,wind:1,wave:1.8,fog:.55},snow:{rain:.5,wind:.4,wave:.4,fog:.35},fog:{rain:0,wind:.1,wave:.15,fog:.8}};
export function weatherFrame(type,t){const w=WEATHER[type]??WEATHER.clear;return {...w,lightning:type==='storm'&&Math.sin(t*1.7)>.99?1:0,precipitation:type==='snow'?'snow':'rain'};}
export function waveHeight(x,z,t,type){const w=WEATHER[type]??WEATHER.clear;return w.wave*(Math.sin(x*.22+t*1.4)+.45*Math.sin(z*.31-t*1.1));}
