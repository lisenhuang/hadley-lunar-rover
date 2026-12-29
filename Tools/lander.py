#!/usr/bin/env python3
"""Bake the static Falcon landmark. Run with Python 3, numpy and DracoPy.

Source: Apollo Lunar Module by NASA / Michael D. Carbajal
https://science.nasa.gov/3d-resources/apollo-lunar-module/
The NASA model is generic. The foil, panel colours, windows and markings
are our approximations. Supply an optional local path to the original GLB.
"""
from pathlib import Path
import hashlib
import json
import struct
import subprocess
import sys
import numpy as np
import DracoPy

URL = ("https://assets.science.nasa.gov/content/dam/science/cds/3d/"
       "resources/model/apollo-lunar-module/Apollo%20Lunar%20Module.glb")
DIGEST = "379101dfcee399267addf771709107c35e826b0b9e5233272f123e4c8a585c4e"

def components():
    data = (Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else
            subprocess.check_output(["curl", "-fsSL", URL]))
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Source GLB changed. Recheck primitive numbers and coordinates.")
    size, = struct.unpack_from('<I', data, 12)
    doc = json.loads(data[20:20+size])
    binary = data[28+size:]
    for i, mesh in enumerate(doc['meshes']):
        # Exclude sub-centimetre fasteners and textured decal planes.
        if i in {42,43,44,*range(47,54),*range(59,63),64,66,67,68,69,126,127,128}:
            continue
        for p in mesh["primitives"]:
            index = p["extensions"]["KHR_draco_mesh_compression"]["bufferView"]
            view = doc["bufferViews"][index]
            start = view.get("byteOffset", 0)
            obj = DracoPy.decode(binary[start:start+view["byteLength"]])
            yield i, p["material"], obj.points, obj.normals, obj.faces

def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-8)

def build():
    rng = np.random.default_rng(150731)
    vertices, indices = [], []
    vertex_count = 0

    def add(points, normals, colours, faces):
        nonlocal vertex_count
        count = len(points)
        vertices.append(np.column_stack((points, unit(np.broadcast_to(normals,(count,3))),
                                         np.broadcast_to(colours,(count,4)))))
        indices.append(np.asarray(faces, dtype=np.int32) + vertex_count)
        vertex_count += count

    def patch(points, colour, outward):
        pts = np.asarray(points)
        n = np.cross(pts[1]-pts[0], pts[2]-pts[0])
        if n @ outward < 0:
            pts = pts[::-1]
            n = -n
        add(pts, n, colour, [(0,j,j+1) for j in range(1,len(pts)-1)])

    gold = [.94,.61,.19,.69]
    ivory = [.88,.88,.85,.24]
    graphite = [.10,.104,.113,.18]
    steel = [.69,.69,.67,.55]
    palette = [gold, ivory, [.28,.265,.24,.55], [.30,.31,.31,.42], graphite,
               [.80,.802,.78,.30], [.68,.37,.081,.61], steel,
               [.94,.93,.89,.20], ivory, ivory, [1.,.88,.48,.35]]

    for i, material, v, n, f in components():
        col = np.tile(palette[material],(len(v),1))
        if i == 110:
            # Keep top and underside of the descent stage. Rebuild walls below.
            f = f[np.ptp(v[f,1],axis=1)<.01]
        if i == 104:
            col[:] = [.54,.54,.51,.24]
        if i == 103:
            col[:] = graphite if material == 3 else ivory
        if i in {108,118}:
            col[:] = [.56,.565,.52,.40]
        if i in {23,24} and material == 0:
            col[:,:3] *= rng.uniform(.68,1.07,(len(v),1))
            n += rng.normal(0,.155,n.shape)
        if i == 123:
            # Use flat facets on the asymmetrical pressure cabin. Add graphite
            # thermal insulation around the forward windows and side panels.
            pts = v[f]
            centres = pts.mean(1)
            x,y,z = centres.T
            a = np.abs(x-.033)
            mask = ((y>3.52)&(a>.235)&(z>.92)) | ((a>.79)&(y>3.53)&(z>.35))
            mask |= (a>.55)&(y<2.95)&(z>.53)
            mask |= (a>.94)&(z<.30)&(z>-.46)&(y>3.5)
            cols = np.tile(palette[material],(len(pts),1))
            cols[mask] = graphite
            cols[:,:3] *= rng.uniform(.90,1.055,(len(pts),1))
            norm = np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
            norm[(norm*n[f].mean(1)).sum(1)<0] *= -1
            valid = np.linalg.norm(norm,axis=1)>1e-8
            add(pts[valid].reshape(-1,3), norm[valid].repeat(3,axis=0),
                cols[valid].repeat(3,axis=0), np.arange(valid.sum()*3).reshape(-1,3))
            continue
        add(v,n,col,f)

    # The GLB contains blank window panels. Add trim and glazing on both sides.
    for sign in (-1,1):
        pts = np.array([[.244,4.037,1.537],[.607,3.974,1.226],[.318,3.653,1.272]])
        if sign < 0:
            pts[:,0] = .066 - pts[:,0]
        for scale, offset, colour in [(1,.0,steel),(.94,.004,graphite),
                                      (.84,.008,[.29,.36,.38,.8])]:
            centre = pts.mean(0)
            patch(centre+(pts-centre)*scale+[0,0,offset],colour,[0,0,1])

    # Crumpled thermal blankets modeled as irregular triangulated strips.
    # The pattern is pinned to the eight edges of the descent stage.
    for side in range(8):
        angle = side * np.pi/4
        out = np.array([np.sin(angle),0,np.cos(angle)])
        right = np.array([out[2],0,-out[0]])
        up = np.array([0,1,0])
        rows, columns = 40,36
        y,u = np.mgrid[0:rows+1,0:columns+1]
        mod = np.minimum.reduce((y,rows-y,u,columns-u)).clip(0,1)
        jitter = lambda: rng.uniform(-1,1,mod.shape)*mod
        sx = (u+jitter()*.32)/columns*1.249-.6245
        sy = (y+jitter()*.32)/rows*1.35675+1.06665
        wave = .009*np.cos(21*sx+np.sin(sy*17))+.007*np.sin(32*sy-4*sx)
        depth = 1.5075 + mod*(.014+wave+.009*jitter())
        pts = sx[...,None]*right+sy[...,None]*up+depth[...,None]*out
        normals = out + rng.normal(0,.36,pts.shape)
        normals += .21*np.sin(21*sx+np.sin(sy*17))[...,None]*right
        cols = np.tile(gold, (*mod.shape,1))
        tint = rng.uniform(.52,1.27,mod.shape)
        tint[(y%10 == 0)|(u%18 == 0)] *= .70
        cols[:,:,:3] *= tint[...,None]
        cols[:,:,2] += np.clip(tint-1,0,1)*.82
        cols[y>=37] = graphite
        if side in (1,7):
            cols[(y>=27)&(y<37)] = graphite
        a = (y[:-1,:-1]*(columns+1)+u[:-1,:-1]).ravel()
        b,c,d = a+1,a+columns+1,a+columns+2
        faces = np.stack((a,b,c,c,b,d),axis=1)
        alternate = rng.random(len(a))>.5
        faces[alternate] = np.stack((a,b,d,a,d,c),axis=1)[alternate]
        add(pts.reshape(-1,3),normals.reshape(-1,3),cols.reshape(-1,4),
            faces.reshape(-1,3))

        # Recreate the original marking planes as geometry so the runtime
        # needs neither texture sampling nor a separate font.
        def panel(x,y,w,h,col,layer=0):
            origin = out*(1.55+.0015*layer) + right*x + up*y
            patch([origin,origin+right*w,origin+right*w+up*h,origin+up*h],col,out)

        if side == 1:
            width, step = .53, .53/1.9/13
            red = [.77,.114,.12,.05]
            for row in range(13):
                panel(-width/2,1.49+row*step,width,step,red if row%2==0 else ivory)
            panel(-width/2,1.49+6*step,.4*width,7*step,[.08,.15,.33,.05],1)
            for row in range(9):
                for column in range(6-row%2):
                    panel(-width/2+(.5+row%2*.5+column)*.4*width/6-.004,
                          1.49+(6.4+row*.77)*step-.004,.008,.008,ivory,2)
        if side == 7:
            panel(-.265,1.49,.53,.28,graphite)
            panel(-.259,1.496,.518,.268,ivory,1)
            font = {'U':[17,17,17,17,17,17,14],'N':[17,25,25,21,19,19,17],
                    'I':[14,4,4,4,4,4,14],'T':[31,4,4,4,4,4,4],
                    'E':[31,16,16,30,16,16,31],'D':[30,17,17,17,17,17,30],
                    'S':[15,16,16,14,1,1,30],'A':[14,17,17,31,17,17,17]}
            for line,word in enumerate(['UNITED','STATES']):
                for k,letter in enumerate(word):
                    for j,bits in enumerate(font[letter]):
                        for h in range(5):
                            if bits & (16 >> h):
                                panel(-.2275+.013*(6*k+h),1.712-.12*line-.014*j,
                                      .0131,.0141,graphite,2)

    # Match the deployed span, pad to pad, and turn the ladder toward -Z.
    vertices = np.vstack(vertices)
    faces = np.vstack(indices)
    vertices[:,1] -= vertices[:,1].min()
    vertices[:,:3] *= 9.4/np.ptp(vertices[:,0])
    vertices[:,[0,2,3,5]] *= -1
    vertices[:,6:] = vertices[:,6:].clip(0,1)
    # Draco quantization collapses some very small faces. Check winding
    # after rounding to the precision the GPU actually receives.
    vertices = vertices.astype('<f4')
    a,b,c = vertices[faces,:3].transpose(1,0,2)
    area = np.cross(b-a,c-a)
    flip = (area*vertices[faces,3:6].mean(1)).sum(1) < 0
    faces[flip] = faces[flip,::-1]
    faces = faces[np.linalg.norm(area,axis=1)>1e-9]
    used, remap = np.unique(faces.ravel(),return_inverse=True)
    vertices, faces = vertices[used], remap.reshape(-1,3)
    assert np.isfinite(vertices).all()
    assert np.allclose(np.linalg.norm(vertices[:,3:6],axis=1),1,atol=1e-5)
    assert faces.min() >= 0 and faces.max() < len(vertices)
    assert len(faces) <= 110_000
    target = Path(__file__).resolve().parents[1]/"Resources"/"Falcon.bin"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(struct.pack('<II',len(vertices),faces.size) +
                       vertices.astype('<f4').tobytes() + faces.astype('<u4').tobytes())
    print(target.name,len(vertices),"vertices,",len(faces),"triangles, span",
          np.ptp(vertices[:,:3],axis=0),"m")

if __name__ == '__main__':
    build()
