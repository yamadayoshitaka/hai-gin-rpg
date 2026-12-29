// Local face normals and deterministic orientations for objects whose local +Y points out of their mounting surface.
export const FACE_NORMALS=Object.freeze({
 top:[0,1,0],front:[0,0,1],right:[1,0,0],
 back:[0,0,-1],left:[-1,0,0],bottom:[0,-1,0]
});
export function faceNormal(face){
 const n=FACE_NORMALS[face];
 if(!n)throw Error('invalid terrain face');
 return [...n];
}
// Quaternion [x,y,z,w] rotating local +Y into the face's outward normal.
// For the top face this is identity, preserving the original asset orientation.
export function faceQuaternion(face){
 switch(face){
 case 'top':return [0,0,0,1];
 case 'front':return [Math.SQRT1_2,0,0,Math.SQRT1_2];
 case 'right':return [0,0,-Math.SQRT1_2,Math.SQRT1_2];
 case 'back':return [-Math.SQRT1_2,0,0,Math.SQRT1_2];
 case 'left':return [0,0,Math.SQRT1_2,Math.SQRT1_2];
 case 'bottom':return [1,0,0,0];
 default:throw Error('invalid terrain face');
 }
}
