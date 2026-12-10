"""Execute actual rounding function on a synthetic mesh before Blender run."""
import ast
from pathlib import Path
import numpy as np
p=Path(__file__).with_name("p522_carve.py")
tree=ast.parse(p.read_text())
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="round_hair")
scope={"np":np}
exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),"exec"),scope)
v=np.array([[.02,.02,.02],[.024,.02,.02],[.024,.024,.02],[.02,.024,.02]],np.float32)
f=np.array([[0,1,2,3]],np.int32)
occ=np.zeros((30,30,30),bool);occ[10,:,:]=True
q,a=scope["round_hair"](v,f,occ,np.zeros(3),.002)
assert q.shape==v.shape and np.isfinite(q).all()
assert a["new_cavity_vertices"]==0 and a["max_displacement"]<=.006001
print("P522_ROUNDING_SMOKE_OK",a)
