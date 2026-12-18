// Extract normalized silhouette from an explicitly supplied binary foreground mask.
export function extractTreeOutline(mask,width,height){
 if(!Number.isInteger(width)||!Number.isInteger(height)||width<2||height<2||mask.length!==width*height)throw Error('Invalid mask dimensions');
 const rows=[];let minX=width,maxX=-1,minY=height,maxY=-1;
 for(let y=0;y<height;y++){let left=width,right=-1;for(let x=0;x<width;x++)if(mask[y*width+x]){left=Math.min(left,x);right=x;}if(right<0)continue;rows.push({y,left,right});minX=Math.min(minX,left);maxX=Math.max(maxX,right);minY=Math.min(minY,y);maxY=y;}
 if(maxX<=minX||maxY<=minY)throw Error('Empty or degenerate silhouette');
 const point=(x,y)=>[x/(width-1),y/(height-1)];
 return {bounds:{minX,minY,maxX,maxY},outline:[...rows.map(r=>point(r.left,r.y)),...rows.slice().reverse().map(r=>point(r.right,r.y))],sections:rows.map(r=>({y:r.y/(height-1),width:(r.right-r.left+1)/width})),method:'binary-mask-row-envelope'};
}
