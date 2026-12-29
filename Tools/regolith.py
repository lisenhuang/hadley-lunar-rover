"""Tiling material for detail smaller than an LROC narrow-angle camera pixel."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
out=Path("Resources")
rng=np.random.default_rng(19710731)
# Tileable grain and normal map, plus tiny impact pits. One repeating patch is 6 m square.
n = 1536
def octaves(scale):
    a = rng.standard_normal((n,n))
    a = gaussian_filter(a,scale,mode='wrap')
    return a/a.std()
y = np.zeros((n,n))
value = np.zeros_like(y)
for s in [1,2,4,8,16,32,64,112]:
    f = octaves(s)
    y += f*s**.82
    value += f*.022
for _ in range(2700):
    i,j = rng.integers(0,n,2)
    a = min(48,2+rng.exponential(5))
    t = np.arange(-int(1.65*a),int(1.65*a)+1)
    d = np.hypot(t[:,None],t[None,:])/a
    q=np.ix_((t+i)%n,(t+j)%n)
    y[q] += a*(.65*np.exp(-((d-1)/.21)**2) - 2*np.maximum(1-d**2,0)**1.75)
    value[q] += .06*np.exp(-((d-1)/.27)**2)-.06*np.maximum(1-d**2,0)
dy,dx=np.gradient(y)
fine = rng.standard_normal(y.shape)
tex = np.stack([.5-dx*.111,.5-dy*.111,.52+value+fine*.056,.5+fine*.155],-1)
(tex.clip(0,1)*255).astype('u1').tofile(out/'Dust.raw')
