// Deterministic orthographic GLB triangle projection: z-buffer, triangle ID, barycentrics.
// No source-image or character-specific data. Positive z wins; pixel centers at n+0.5.
#include <algorithm>
#include <cmath>
#include <cstdint>
extern "C" void raster(const double* v,const int32_t* t,int nt,int w,int h,int mesh,
                      double* depth,int32_t* ids,int32_t* tri,float* uv,bool cull){
 for(int i=0;i<nt;i++){
  const double *a=v+3*t[3*i],*b=v+3*t[3*i+1],*c=v+3*t[3*i+2];
  double dx=b[0]-a[0],dy=b[1]-a[1],ex=c[0]-a[0],ey=c[1]-a[1],d=dx*ey-dy*ex;
  if(std::abs(d)<1e-12 || (cull&&d>0))continue;
  int x0=std::max(0,(int)std::floor(std::min({a[0],b[0],c[0]})));
  int x1=std::min(w-1,(int)std::ceil(std::max({a[0],b[0],c[0]})));
  int y0=std::max(0,(int)std::floor(std::min({a[1],b[1],c[1]})));
  int y1=std::min(h-1,(int)std::ceil(std::max({a[1],b[1],c[1]})));
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
   double px=x+.5-a[0],py=y+.5-a[1],u=(px*ey-py*ex)/d,q=(dx*py-dy*px)/d;
   if(u<-.00001||q<-.00001||u+q>1.00001)continue;
   double z=a[2]+u*(b[2]-a[2])+q*(c[2]-a[2]);int p=y*w+x;
   if(z>depth[p]){depth[p]=z;ids[p]=mesh;tri[p]=i;uv[2*p]=u;uv[2*p+1]=q;}
  }
 }
}
