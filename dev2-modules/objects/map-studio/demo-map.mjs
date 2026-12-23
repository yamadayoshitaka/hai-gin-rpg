// Legacy demo data deleted. Preserve the function contract for integration smoke tests only.
// This returns an empty map; it does not recreate any deleted 2D/3D terrain.
export function createTerrainShowcase(tiles){
 const width=96,height=72;
 const fallback=tiles instanceof Map&&tiles.has('grass')?'grass':(tiles instanceof Map?tiles.keys().next().value:'grass');
 return {version:1,width,height,cellSizeM:2,cells:[],walkCells:Array.from({length:width*height},()=>({tile:fallback,height:0,effect:'normal'})),instances:[],terrain:[],waterAssembly:null,world:{season:'summer',weather:'clear',minutes:720,temperatureC:20}};
}
