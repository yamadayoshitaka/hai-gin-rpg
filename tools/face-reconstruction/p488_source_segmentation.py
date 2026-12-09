"""P488 source RGB segmentation: preserve negative space, never fill holes."""
import numpy as np
from scipy import ndimage as ndi

def segment(panel):
    a=panel.astype(float);h,w=a.shape[:2]
    Y,X=np.indices((h,w));inter=(X>=6)&(X<w-6)&(Y>=4)&(Y<h-4)
    border=inter&((X<25)|(X>=w-25)|(Y>=h-12))
    chroma=a.max(2)-a.min(2)
    bg=border&(chroma<5)
    Z=np.stack([np.ones_like(X),X/w,Y/h],axis=-1)
    for _ in range(4):
        if bg.sum()<30:raise ValueError("insufficient neutral background support")
        coeff=np.linalg.lstsq(Z[bg],a[bg],rcond=None)[0]
        delta=np.linalg.norm(a-Z@coeff,axis=2)
        bg=border&(chroma<5)&(delta<7)
    lum=a.mean(2)
    std=np.sqrt(np.maximum(ndi.gaussian_filter(lum*lum,1.1)-ndi.gaussian_filter(lum,1.1)**2,0))
    warm=a[:,:,0]-a[:,:,2];blue=a[:,:,2]-a[:,:,0]
    neutral_bg=(delta<7)&(chroma<5)&(std<2.2)
    strong=inter&~neutral_bg&((delta>12)|(warm>5)|(blue>9))
    weak=inter&~neutral_bg&((delta>6)|(std>2.6)|(warm>3.5)|(blue>5))
    fg=strong|(weak&ndi.binary_dilation(strong,iterations=1))
    lab,n=ndi.label(fg);sizes=np.bincount(lab.ravel());keep=sizes>=5;keep[0]=False;fg=keep[lab]
    accessory=fg&(blue>8)&(a[:,:,2]-a[:,:,1]>3)
    accessory|=fg&(blue>3)&ndi.binary_dilation(accessory,iterations=2)
    hair=fg&~accessory
    assert not np.any(hair&accessory)
    assert not np.any(hair&neutral_bg)
    return hair,accessory,neutral_bg

def synthetic_test():
    # Ring with closed foreground and a neutral empty interior.
    p=np.full((128,128,3),177,np.uint8)
    y,x=np.indices(p.shape[:2]);r=np.hypot(x-64,y-64)
    p[(r>27)&(r<46)]=[112,103,97]
    p[98:108,58:70]=[41,56,87]
    h,a,b=segment(p)
    assert h[64,100] and not h[64,64] and not h[12,12]
    assert a[103,64] and not h[103,64]
    print("P488_NEGATIVE_SPACE_TEST_OK",flush=True)
