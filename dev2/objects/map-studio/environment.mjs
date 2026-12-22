// Shared world clock, weather and thermal model for editor, viewer and gameplay.
// Pure functions: no wall-clock dependency; callers persist world.minutes.
export const MINUTES_PER_DAY=1440;
export function normalizeWorld(world={}){
 const minutes=Number.isFinite(world.minutes)?Math.floor(world.minutes):720;
 return {minutes:((minutes%MINUTES_PER_DAY)+MINUTES_PER_DAY)%MINUTES_PER_DAY,
  day:Math.max(1,Math.floor(world.day||1)),season:['spring','summer','autumn','winter'].includes(world.season)?world.season:'summer',
  weather:['clear','rain','storm','snow'].includes(world.weather)?world.weather:'clear',
  baseTemperatureC:Number.isFinite(world.baseTemperatureC)?world.baseTemperatureC:20,
  minutesPerRealSecond:Number.isFinite(world.minutesPerRealSecond)?Math.max(0,Math.min(60,world.minutesPerRealSecond)):1};
}
export function advanceWorld(input,seconds=0){
 if(!Number.isFinite(seconds)||seconds<0||seconds>3600)throw Error('invalid elapsed time');
 const world=normalizeWorld(input),total=world.minutes+seconds*world.minutesPerRealSecond;
 const passed=Math.floor(total/MINUTES_PER_DAY);
 return {...world,minutes:total%MINUTES_PER_DAY,day:world.day+passed};
}
export function worldConditions(input){
 const world=normalizeWorld(input),hour=world.minutes/60;
 const daylight=Math.max(0,Math.sin(Math.PI*(hour-6)/12));
 const seasonal={spring:0,summer:7,autumn:-3,winter:-12}[world.season];
 const weatherDelta={clear:0,rain:-3,storm:-6,snow:-8}[world.weather];
 const temperatureC=Math.round((world.baseTemperatureC+seasonal+weatherDelta+(daylight-.5)*8)*10)/10;
 return {...world,hour,daylight,temperatureC,isNight:hour<6||hour>=18,isFreezing:temperatureC<=0,isRaining:world.weather==='rain'||world.weather==='storm'};
}
export function formatWorldTime(world){
 const m=Math.floor(normalizeWorld(world).minutes);
 return String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');
}
