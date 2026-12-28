export const TIME_SCALE=60;
export function worldClock(elapsedRealSeconds,initialGameSeconds=0){
 if(!Number.isFinite(elapsedRealSeconds)||elapsedRealSeconds<0||!Number.isFinite(initialGameSeconds)||initialGameSeconds<0)throw RangeError('clock');
 const total=initialGameSeconds+elapsedRealSeconds*TIME_SCALE;
 const day=Math.floor(total/86400),hour=(total%86400)/3600;
 return {totalGameSeconds:total,day,hour,season:Math.floor(day%360/90),moonPhase:(day+hour/24)%29.53059/29.53059};
}
export function skyState(clock,latitudeDeg=40){
 if(!Number.isFinite(latitudeDeg)||Math.abs(latitudeDeg)>90)throw RangeError('latitude');
 const rad=Math.PI/180,lat=latitudeDeg*rad,dec=23.44*rad*Math.sin(2*Math.PI*(clock.day-80)/360),h=(clock.hour-12)*15*rad;
 const altitude=Math.asin(Math.max(-1,Math.min(1,Math.sin(lat)*Math.sin(dec)+Math.cos(lat)*Math.cos(dec)*Math.cos(h))));
 return {sunAltitudeDeg:altitude/rad,sunAzimuthDeg:(Math.atan2(Math.sin(h),Math.cos(h)*Math.sin(lat)-Math.tan(dec)*Math.cos(lat))/rad+180)%360,moonPhase:clock.moonPhase,starRotationDeg:(clock.hour*15+clock.day*360/360)%360};
}
