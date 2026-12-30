// DEV2 walking-viewer provisional stage selector; authoritative stage IDs take precedence.
export function chooseWalkStage({stageId=null,season,weather,surfaceId='' }={}){
 if(typeof stageId==='string'&&stageId.length)return stageId;
 if(season==='winter'||weather==='snow')return 'ERINDOR_SNOW';
 if(/COAST|BEACH|SHORE|SAND|海岸|砂浜/i.test(String(surfaceId)))return 'ERINDOR_COAST';
 return 'ERINDOR_FIELD';
}
