"""Deterministic pixel-space features. Features are NOT anatomical landmarks."""
import numpy as np
from scipy import ndimage as ndi
from PIL import Image

def extract(rgb,mask):
    # Structure tensor at two scales: ridge tangents, coherence and corners.
    luminance=(rgb.astype(np.float32)/255) @ np.array([.2126,.7152,.0722],np.float32)
    interior=ndi.binary_erosion(mask,iterations=2)
    feature=[]
    dense={}
    for sigma in (1.,2.5):
        dx=ndi.gaussian_filter(luminance,sigma,order=(0,1))
        dy=ndi.gaussian_filter(luminance,sigma,order=(1,0))
        xx=ndi.gaussian_filter(dx*dx,2*sigma);yy=ndi.gaussian_filter(dy*dy,2*sigma);xy=ndi.gaussian_filter(dx*dy,2*sigma)
        discriminant=np.sqrt((xx-yy)**2+4*xy**2)
        coherence=discriminant/(xx+yy+1e-12)
        tangent=(.5*np.arctan2(2*xy,xx-yy)+np.pi/2)%np.pi
        response=(xx*yy-xy**2)-.04*(xx+yy)**2
        positive=response[interior]
        if len(positive):
            threshold=max(float(np.quantile(positive,.95)),1e-10)
            maxima=(response==ndi.maximum_filter(response,size=7))&(response>threshold)&interior
            y,x=np.where(maxima);order=np.argsort(-response[y,x],kind='stable')[:1024]
            feature.extend([[int(x[i]),int(y[i]),float(response[y[i],x[i]]),sigma] for i in order])
        dense[f'tangent_{sigma}']=np.where(interior,tangent,np.nan).astype(np.float16)
        dense[f'coherence_{sigma}']=np.where(interior,coherence,np.nan).astype(np.float16)
    return feature,dense
