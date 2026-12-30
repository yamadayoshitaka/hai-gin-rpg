// Shared 2D -> 3D canonical revision contract. A missing expectation supports direct diagnostic entry.
export function verifyCanonicalRevision(expected,actual){
 if(typeof actual!=='string'||!/^[a-f0-9]{64}$/.test(actual))throw Error('invalid canonical base revision');
 if(expected===null||expected===undefined)return true;
 if(typeof expected!=='string'||!/^[a-f0-9]{64}$/.test(expected)||expected!==actual)throw Error('2Dと3Dの地形正本が一致しません。2Dマップを再読込してください');
 return true;
}
