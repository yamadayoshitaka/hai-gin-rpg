"""Approximate manual contours from P528 source review, mapped into native PNG.
No claim that upsampling supplies additional source detail."""
import numpy as np,cv2
from scipy.interpolate import PchipInterpolator
# Left/right, upper outer/inner, lower inner/outer, nose base, visible chin.
# Coordinates on 1536-wide review: each tile 307.2 pixels, source y=19..326.
TRACE={
"A":(91,216,[188,151,131,121,117,122,132,151,188],[188,164,149,143,143,145,152,166,188],[188,201,211,217,220,216,209,201,188],[188,223,244,254,256,252,241,219,188],91,321),
"I":(83,239,[171,160,153,145,142,147,154,163,171],[171,167,162,158,158,159,163,167,171],[171,176,179,181,181,181,179,176,171],[171,184,196,205,208,204,196,183,171],118,291),
"U":(74,251,[181,174,156,141,137,143,157,172,181],[181,181,181,178,176,178,181,181,181],[181,182,184,186,188,186,184,182,181],[181,195,215,230,235,229,214,196,181],105,None),
"E":(83,231,[179,162,151,145,143,148,153,165,179],[179,174,167,165,165,166,169,174,179],[179,187,196,201,202,199,195,187,179],[179,200,216,230,235,230,216,201,179],119,305),
"O":(96,225,[183,156,134,124,121,125,136,158,183],[183,172,159,151,151,153,160,172,183],[183,190,201,207,209,206,200,191,183],[183,221,243,253,256,250,241,220,183],94,None)}
def traced_native(name,seed):
    t=TRACE[name];a=np.asarray(seed,float);mid=(a[0]+a[1])*.5
    half=max(5.,float(np.ptp(a[:,0])))*1.25
    x0,y0=int(mid[0]-half),int(mid[1]-half)
    sx=(int(mid[0]+half)-x0)/307.2
    sy=(int(mid[1]+half)-y0)/307.2
    x=np.linspace(t[0],t[1],9)*sx+x0
    rows=y0+(np.array(t[2:6],float)-19)*sy
    return {"x":x.tolist(),"rows":rows.tolist(),"nose_y":float(y0+(t[6]-19)*sy),"chin_y":None if t[7] is None else float(y0+(t[7]-19)*sy),"trace_kind":"manual approximate source review mapped to native PNG"}
def sample_band(rgb,trace,upper,width=2048,height=512):
    x=np.array(trace["x"]);r=np.array(trace["rows"])
    xx=np.linspace(x[0],x[-1],width)
    outer=PchipInterpolator(x,r[0 if upper else 3])(xx)
    inner=PchipInterpolator(x,r[1 if upper else 2])(xx)
    f=np.linspace(.08,.92,height)[:,None]
    yy=inner[None,:]*(1-f)+outer[None,:]*f
    mx=np.broadcast_to(xx[None,:],yy.shape).astype(np.float32)
    return cv2.remap(rgb,mx,yy.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
