"""Offline ONNX semantic model adapter, deliberately explicit about its model contract.
No model included. Only use models whose license and input/output contract are verified.
"""
from pathlib import Path
import hashlib
import numpy as np
from PIL import Image

def infer(rgb,contract,root):
    if contract.get('license',{}).get('commercial_approved') is not True:
        raise ValueError('semantic model license not approved')
    model=Path(root)/contract['path']
    if hashlib.sha256(model.read_bytes()).hexdigest()!=contract['sha256']:raise ValueError('model SHA mismatch')
    import onnxruntime as ort
    session=ort.InferenceSession(str(model),providers=['CPUExecutionProvider'])
    inputs=session.get_inputs();outputs=session.get_outputs()
    if len(inputs)!=1 or len(outputs)!=1:raise ValueError('expected one NCHW input/logit output')
    w,h=contract['input_size']
    if not (32<=w<=2048 and 32<=h<=2048):raise ValueError('unsupported semantic input size')
    arr=np.asarray(Image.fromarray(rgb).resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)/255
    arr=(arr-np.asarray(contract['mean'],np.float32))/np.asarray(contract['std'],np.float32)
    logits=session.run([outputs[0].name],{inputs[0].name:np.transpose(arr,(2,0,1))[None]})[0]
    names=contract['labels']
    if len(set(names))!=len(names) or not np.isfinite(logits).all() or logits.ndim!=4 or logits.shape[:2]!=(1,len(names)):raise ValueError('unexpected semantic output')
    logits=logits[0]; logits=logits-np.max(logits,axis=0);p=np.exp(logits);p/=p.sum(axis=0)
    labels=np.argmax(p,axis=0);confidence=np.max(p,axis=0);valid=confidence>=float(contract.get('min_probability',.75))
    masks={}
    for i,name in enumerate(names):
        mask=(labels==i)&valid
        masks[name]=np.asarray(Image.fromarray(mask.astype(np.uint8)*255).resize((rgb.shape[1],rgb.shape[0]),Image.Resampling.NEAREST))>0
    return masks
