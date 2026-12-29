"""Bake basalt fragments into one mesh using the bilinear playable height field."""
import numpy as np
from scipy.spatial import ConvexHull
from scipy.ndimage import map_coordinates
import struct
rng=np.random.default_rng(7115)
h=np.fromfile("Resources/Height.raw",'<f4').reshape(481,481)
def base(x,z):
    return map_coordinates(h,[[240+z],[240+x]],order=1)[0]
v=[]; idx=[]
templates=[]
for n in range(21):
    d=rng.normal(size=(9+n%7,3))
    d/=np.linalg.norm(d,axis=-1)[:,None]
    d*=rng.uniform(.68,1.3,size=(len(d),1))
    d[:,1]=np.minimum(d[:,1]+.16,.80)
    faces=ConvexHull(d).simplices
    templates.append(d[faces])
def rock(x,z,r):
    if np.hypot(x-26,z+18)<1.95 or np.hypot(x,z)<5: return
    tri=templates[rng.integers(len(templates))]*[r,r*rng.uniform(.46,1.05),r*rng.uniform(.5,1.3)]
    a,b,c=tri.transpose(1,0,2)
    normal=np.cross(b-a,c-a)
    normal*=np.sign(np.sum(normal*a,axis=1))[:,None]/np.linalg.norm(normal,axis=1)[:,None]
    fn=np.repeat(normal,3,axis=0)
    p=tri.reshape(-1,3)
    sn=p/np.linalg.norm(p,axis=-1)[:,None]
    norm=fn+sn*.45
    norm/=np.linalg.norm(norm,axis=-1)[:,None]
    rgb=(rng.uniform(.37,.69)+np.repeat(rng.normal(size=len(tri))*.026,3)[:,None]+(p[:,1:2]/r-.5)*.15)*[1.01,1,.98]
    v.append(np.hstack([p+[x,base(x,z)-.012,z],norm,rgb,np.full((len(p),1),.0)]))
# Sub-pixel fragments are visual detail only. No invented metre-scale boulders.
for n,a,b in [(1050,30,.018),(1300,105,.038),(3000,196,.048)]:
    for x,z in rng.uniform(-a,a,(n,2)):
        rock(x,z,min(.145,b*(1+rng.pareto(1.85))))
v=np.concatenate(v).astype('<f4')
with open('Resources/Basalt.bin','wb') as f:
    f.write(struct.pack('<II',len(v),len(v)));v.tofile(f);np.arange(len(v),dtype='<u4').tofile(f)
