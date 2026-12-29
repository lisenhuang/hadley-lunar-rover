#!/usr/bin/env python3
"""Generate the Apollo-style LRV geometry. Python 3, no dependencies.

Meters, +Y up, forward -Z. Packed vertex color is sRGB, plus metal fraction.
Dimensions follow NASA's LRV overview and the Mobility Test Best Practices
table on p.48. Detail placement approximates the deployed mission equipment
in AS15-88-11901 and the LRV Payload Composite View.
https://nssdc.gsfc.nasa.gov/planetary/lunar/apollo_lrv.html
https://ntrs.nasa.gov/citations/20250003470
https://www.apollomaniacs.com/apollo/lrve.htm
"""
import math
import random
import struct
from pathlib import Path
from math import pi, sin, cos, sqrt

out = Path(__file__).resolve().parent.parent / 'Resources'
out.mkdir(exist_ok=True)
rng = random.Random(15)
X, Y, Z = (1,0,0), (0,1,0), (0,0,1)
def add(a,b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def sub(a,b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def mul(a,s): return (a[0]*s, a[1]*s, a[2]*s)
def off(a,b,s): return (a[0]+b[0]*s, a[1]+b[1]*s, a[2]+b[2]*s)
def cross(a,b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def dot(a,b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def norm(a): return mul(a,1/sqrt(dot(a,a)))
def axes(n):
    u = norm(cross(n,X if abs(n[0])<0.85 else Y))
    return u,cross(n,u)
def col(hexcode, metal=0):
    return tuple(((hexcode >> shift) & 255)/255 for shift in (16,8,0)) + (metal,)
def tint(c,f): return tuple(min(1,x*f) for x in c[:3])+(c[3],)

silver=col(0xc3c3ba,.75)
alloy=col(0x95948e,.78)
steel=col(0x666a6d,.7)
wire=col(0x434446,.5)
black=col(0x222228,.2)
rubber=col(0x242221)
white=col(0xeae7dd,.1)
cloth=col(0xdad3bd)
orange=col(0xd46327,.24)
amber=col(0xffb649,.2)
red=col(0xae301b)
gold=col(0xe4a048,.77)
blue=col(0x25457e,.3)

verts = []
indices = []
def save(name):
    print(f'{name:<10} {len(verts):6d} vertices {len(indices)//3:6d} triangles')
    with (out/(name+'.bin')).open('wb') as f:
        f.write(struct.pack('<II',len(verts),len(indices)))
        for v in verts:
            f.write(struct.pack('<10f',*v))
        f.write(struct.pack(f'<{len(indices)}I',*indices))
    verts.clear()
    indices.clear()

def vertex(p,n,c):
    verts.append(p+n+c)
    return len(verts)-1

def face(a,b,c,d,color,n=None):
    if n is None: n=norm(cross(sub(b,a),sub(d,a)))
    i=len(verts)
    for p in (a,b,c,d): vertex(p,n,color)
    if dot(n,cross(sub(b,a),sub(d,a)))>0:
        indices.extend((i,i+1,i+2,i,i+2,i+3))
    else:
        indices.extend((i,i+2,i+1,i,i+3,i+2))

def box(p,size,c,basis=(X,Y,Z)):
    axes3=[mul(v,r/2) for v,r in zip(basis,size)]
    for i in range(3):
        u,v,w=axes3[i],axes3[(i+1)%3],axes3[(i+2)%3]
        for side in (-1,1):
            start=off(p,u,side)
            face(sub(sub(start,v),w), sub(add(start,v),w), add(add(start,v),w),
                 add(sub(start,v),w),c,mul(basis[i],side))

def tube(a,b,r,c,n=8,cap=True,r2=None):
    if r2 is None: r2=r
    mid=sub(b,a)
    axis=norm(mid)
    u,v=axes(axis)
    if cap:
        ca=vertex(a,mul(axis,-1),c)
        cb=vertex(b,axis,c)
    base=len(verts)
    stride=4 if cap else 2
    slope=(r-r2)/math.sqrt(dot(mid,mid))
    for i in range(n):
        ang=i*2*pi/n
        d=off(mul(u,cos(ang)),v,sin(ang))
        na=norm(off(d,axis,slope)) if slope else d
        pa,pb=off(a,d,r),off(b,d,r2)
        ia=vertex(pa,na,c)
        ib=vertex(pb,na,c)
        j=base+(i+1)%n*stride
        indices.extend((ia,j,j+1,ia,j+1,ib))
        if cap:
            vertex(pa,mul(axis,-1),c)
            vertex(pb,axis,c)
            indices.extend((ca,j+2,ia+2,cb,ib+2,j+3))

def path(points,r,c,n=6):
    for a,b in zip(points,points[1:]): tube(a,b,r,c,n,False)

def hose(a,b,c,d,r=.006,color=black,n=10):
    pts=[]
    for i in range(n+1):
        t=i/n
        pt=add(mul(a,(1-t)**3),mul(d,t**3))
        pts.append(off(off(pt,b,3*t*(1-t)**2),c,3*t*t*(1-t)))
    path(pts,r,color)

def ring(p,n,r,wire_r,c,count=32):
    u,v=axes(n)
    path([off(off(p,u,cos(i*2*pi/count)*r),v,sin(i*2*pi/count)*r)
          for i in range(count+1)],wire_r,c,5)

def wheel(s):
    def radial(x,r,t): return (s*x,r*cos(t),r*sin(t))
    def plate(x,x2,r,r2,c):
        tube((s*x,0,0),(s*x2,0,0),r,c,48,False,r2)
    # Hollow spun dish hub, flange lips and fasteners
    tube((-.053,0,0),(.053,0,0),.128,alloy,40)
    for k in [-1,1]:
        plate(k*.049,k*.101,.045,.177,silver)
        plate(k*.101,k*.092,.177,.192,steel)
        plate(k*.092,k*.085,.192,.208,alloy)
        plate(k*.085,k*.075,.208,.22,silver)
        ring((s*k*.101,0,0),X,.176,.0055,silver,48)
        ring((s*k*.089,0,0),X,.199,.005,alloy,48)
        for j in range(16):
            t=pi*j/8
            tube(radial(k*.095,.172,t),radial(k*.104,.172,t),.004,black,5)
    tube((s*.051,0,0),(s*.081,0,0),.068,alloy,24)
    tube((s*.081,0,0),(s*.106,0,0),.049,silver,16,True,.039)
    tube((s*.106,0,0),(s*.11,0,0),.021,steel,6)
    for j in range(6):
        t=pi*j/3
        tube(radial(.081,.058,t),radial(.09,.058,t),.0055,steel,6)
    for t in [0,pi]:
        face(radial(.063,.076,t-.15),radial(.1,.172,t-.067),
             radial(.1,.172,t+.067),radial(.063,.076,t+.15),black,(s,0,0))
    # Internal bump-stop hoops and fine interleaved mesh, open at the sides.
    for k in (-1,1):
        ring((s*k*.04,0,0),X,.305,.005,steel,40)
        for j in range(16):
            t=pi*j/8
            path([radial(k*.045,.207,t-.12),radial(k*.04,.302,t),
                  radial(k*.045,.207,t+.12)],.007,steel)
        for r,w in [(.24,.096),(.267,.107),(.29,.114),(.31,.115),(.33,.114),(.35,.11),(.369,.103)]:
            ring((s*k*w,0,0),X,r,.0027,wire,48)
    # Tire profile and chevrons. Use crossed strips on the sidewalls so
    # the wire silhouette survives distance without tessellating every wire.
    for i in range(88):
        t=i*pi/44
        for k in (-1,1):
            for lean in (-1,1):
                profile=[(.08,.21),(.106,.26),(.115,.306),(.109,.355),(.094,.38)]
                for (x,r),(x2,r2) in zip(profile,profile[1:]):
                    a=t+lean*(r-.21)*2.4
                    b=t+lean*(r2-.21)*2.4
                    face(radial(k*x,r,a),radial(k*x,r,a+.017),radial(k*x2,r2,b+.017),
                         radial(k*x2,r2,b),wire,norm((s*k,.4*cos(t),.4*sin(t))))
    for i in range(48):
        t=2*pi*i/48
        for k in (-1,1):
            profile=[(0,.403),(.063,.398),(.091,.384),(.106,.359)]
            for (x,r),(x2,r2) in zip(profile,profile[1:]):
                a=t+x*1.9
                b=t+x2*1.9
                normal=norm((s*k*(r-r2),(x2-x)*cos(a+.03),(x2-x)*sin(a+.03)))
                def band(h,a0,a1,mat):
                    face(radial(k*x,r+h,a+a0),radial(k*x,r+h,a+a1),
                         radial(k*x2,r2+h,b+a1),radial(k*x2,r2+h,b+a0),mat,normal)
                band(0,0,2*pi/48,wire)
                band(.006,0,.06,alloy)
                band(.006,.055,.062,silver)
    # Tire's inner shadow
    tube((-.085,0,0),(.085,0,0),.327,rubber,48,False)
    for k in [-1,1]:
        plate(.015*k,.075*k,.202,.207,black)

def running_gear():
    # Folding frame and perforated deck
    for x in (-.607,-.122,.122,.607):
        box((x,.392,0),(.047,.055,1.48),alloy)
    for z in (-.704,.025,.682):
        box((0,.397,z),(1.31,.07,.049),silver)
    for s in [-1,1]:
        box((s*.36,.416,-.022),(.499,.014,1.36),alloy)
        for i in range(10):
            box((s*(.132+i*.049),.425,-.02),(.011,.007,1.34),silver)
        for d in (-1,1):
            x,z=s*.915,d*1.145
            tube((s*.22,.405,d*.659),(s*.53,.482,d*1.475),.025,alloy)
            tube((s*.57,.411,d*.68),(s*.49,.48,d*1.475),.026,silver)
            tube((s*.464,.409,d*.668),(s*.69,.409,d*.668),.044,steel)
            tube((s*.65,.409,d*.668),(s*.714,.409,d*.668),.026,silver)
            # Wishbone suspension, electric drive, knuckle, torsion damper
            for h in (-1,1):
                for offset in (-.175,.175):
                    tube((s*.404,.46+h*.074,z+offset),(s*.77,.405+h*.104,z),.014,silver)
                    tube((s*.76,.405+h*.104,z),(s*.807,.415,z),.015,steel)
                tube((s*.4,.46+h*.074,z-.197),(s*.4,.46+h*.074,z+.197),.019,steel)
            tube((s*.72,.404,z),(s*.839,.404,z),.10,steel,16)
            tube((s*.711,.404,z),(s*.753,.404,z),.083,alloy,12)
            tube((s*.377,.508,z+.15),(s*.651,.35,z+.048),.023,steel)
            tube((s*.64,.36,z+.052),(s*.757,.305,z),.011,silver)
            tube((s*.29,.38,z-.20),(s*.796,.414,z-.09),.012,alloy)
            hose((s*.417,.508,z),(s*.68,.673,z),(s*.57,.42,z+.04),(s*.76,.426,z),.008)
            def fp(dx,t,r=.46):
                return (x+s*dx,.409+r*cos(t),z+r*sin(t))
            # Rolled lip fiberglass fenders
            for j in range(24):
                a=-.76+j*1.86/24
                b=a+1.86/24
                c=orange if j<17 else tint(orange,.89)
                normal=(0,cos((a+b)/2),sin((a+b)/2))
                face(fp(-.15,a),fp(.15,a),fp(.15,b),fp(-.15,b),c,normal)
                for e in (-.15,.15):
                    face(fp(e,a),fp(e,b),fp(e,b,.438),fp(e,a,.438),tint(c,.81),(s*e/.15,0,0))
                    tube(fp(e,a),fp(e,b),.0035,tint(orange,1.2),5,False)
            for t in (-.76,.53,.59,1.1):
                tube(fp(-.15,t),fp(.15,t),.005,alloy,6)
            for t in (-.22,.23):
                tube((s*.741,.495,z),fp(-.144,t),.011,silver)
                tube(fp(-.165,t),fp(-.108,t),.009,steel)
            for dx in (-.112,.112):
                for t in (.49,.66):
                    tube(fp(dx,t),fp(dx,t,.468),.007,steel,6)
            if d<0:
                # Flexible white dust apron on each front fender
                for i in range(6):
                    a=1.1+i*.08
                    b=a+.08
                    face(fp(-.139,a),fp(.139,a),fp(.139,b),fp(-.139,b),
                         cloth,(0,cos((a+b)/2),sin((a+b)/2)))
                for dx in [-.094,0,.094]:
                    tube(fp(dx,1.111),fp(dx,1.111,.466),.006,alloy,6)
    for d in (-1,1):
        for z in (.79,1.025,1.335,1.451):
            box((0,.469,d*z),(.956,.05,.037),alloy)
        for x in (-.405,.405):
            box((x,.463,d*1.11),(.036,.056,.759),alloy)
        box((0,.436,d*1.148),(.53,.136,.252),steel)
        for x in (-.2,0,.2):
            tube((x,.448,d*1.22),(x,.448,d*1.30),.045,silver)

def foil(p,size,color=gold,rough=.004):
    # Wrinkles have independent facet normals to break up specular highlights.
    def triangle(a,b,d):
        n=norm(cross(sub(b,a),sub(d,a)))
        c=tint(color,rng.uniform(.87,1.06))
        indices.extend([vertex(q,n,c) for q in (a,b,d)])
    for k in range(3):
        u,v,w=[(X,Y,Z)[(k+i)%3] for i in range(3)]
        sx,sy,sz=[size[(k+i)%3] for i in range(3)]
        nx,ny=round(sx/.025)+1,round(sy/.025)+1
        for s in (-1,1):
            grid=[]
            for i in range(nx+1):
                col=[]
                for j in range(ny+1):
                    a,b,c=i/nx-.5,j/ny-.5,sz/2
                    if i not in (0,nx) and j not in (0,ny):
                        c+=rng.uniform(-rough,rough)
                        a+=rng.uniform(-.27,.27)/nx
                        b+=rng.uniform(-.27,.27)/ny
                    col.append(off(off(off(p,u,s*sx*a),v,sy*b),w,c*s))
                grid.append(col)
            for i in range(nx):
                for j in range(ny):
                    a,b,c,d=grid[i][j],grid[i+1][j],grid[i+1][j+1],grid[i][j+1]
                    triangle(a,b,c)
                    triangle(a,c,d)

def seats():
    for s in (-1,1):
        x=s*.37
        # Ribbed aluminum footrest on hinges
        a=(0,cos(.48),-sin(.48))
        b=(0,sin(.48),cos(.48))
        box((x,.49,-.625),(.395,.164,.017),silver,(X,a,b))
        for j in range(5):
            box(off(off((x,.49,-.625),a,.029*(j-2)),b,.011),(.385,.009,.003),alloy,(X,a,b))
        tube((x-.218,.445,-.61),(x+.218,.445,-.61),.023,steel)
        for j in (-1,1):
            tube((x+.199*j,.423,-.635),(x+.199*j,.552,-.636),.009,silver)
            tube((x+.199*j,.54,-.64),(x+.199*j,.423,-.556),.009,silver)
        foil((x,.552,.117),(.441,.222,.39),cloth,.0021)
        box((x,.678,.117),(.461,.024,.413),white)
        for t in (-.068,.285):
            box((x,.56,t),(.46,.249,.018),tint(cloth,.73))
        for f in (-1,1):
            xa=x+.243*f
            tube((xa,.435,-.06),(xa,.69,.302),.012,silver)
            tube((xa,.435,.302),(xa,.69,-.06),.012,alloy)
            tube((xa,.698,-.104),(xa,.698,.335),.014,silver)
            tube((xa,.417,.32),(xa,.708,.32),.013,alloy)
            for z in (-.074,.312):
                tube((xa-.018,.69,z),(xa+.018,.69,z),.019,steel)
        # Nylon webbing with different warp and weft
        top=1.107 if s<0 else 1.177
        for z in (-.101,.315):
            tube((x-.243,.704,z),(x+.243,.704,z),.013,alloy)
        for k in range(11):
            z=.031*k-.046
            box((x,.709,z),(.466,.008,.026),tint(cloth,.87))
        for k in range(10):
            xx=x-.207+k*.046
            box((xx,.715,.108),(.043,.012,.418),white)
            tube((xx-.018,.704,.333),(xx-.018,top-.024,.371),.003,cloth,5)
        for i in range(3):
            y=.746+i*(top-.77)/2
            box((x,y,.329+.041*i/2),(.483,.057,.012),cloth)
            box((x,y,.339+.041*i/2),(.47,.033,.012),tint(cloth,.76))
        for f in [-1,1]:
            xa=x+f*.239
            path([(xa,.69,.32),(xa,top-.034,.374),(xa-.025*f,top,.38),(x,top,.38)],.014,silver,10)
            tube((xa,.698,.315),(xa,.57,.391),.011,silver)
            tube((xa,.57,.391),(xa,.428,.308),.011,steel)
        # Strap and buckle
        box((x,.726,.079),(.494,.008,.046),black)
        box((x,.734,.079),(.078,.017,.053),alloy)
        box((x,.746,.079),(.044,.01,.038),red)
        for z in (-.14,.285):
            tube((s*.63,.421,z),(s*.63,.545,z),.013,silver)
        tube((s*.63,.545,-.14),(s*.63,.545,.285),.012,silver)
        tube((s*.63,.545,-.075),(s*.63,.891,-.075),.013,alloy)
        tube((s*.63,.893,-.167),(s*.63,.893,.139),.014,silver)
        tube((s*.63,.893,-.133),(s*.63,.893,.095),.023,rubber)
        for z in (-.58,.534):
            for dx in (.0,.03,.06):
                box((s*.634,.394,z+dx),(.004,.044,.014),black)
    tube((0,.424,.046),(0,.83,.046),.031,alloy)
    tube((0,.765,.046),(0,.765,-.468),.035,silver)
    box((0,.816,.03),(.134,.038,.289),steel)
    box((0,.846,.03),(.138,.034,.29),black)
    box((0,.799,-.219),(.169,.068,.211),white)
    tube((0,.833,-.205),(0,.88,-.205),.068,steel,20,True,.031)
    tube((0,.873,-.205),(0,.975,-.205),.018,alloy)
    tube((-.079,.975,-.205),(.079,.975,-.205),.021,white,16)
    for x in [-.078,.078]:
        tube((x-.005,.975,-.205),(x+.005,.975,-.205),.0215,steel,14)
    tube((.083,.975,-.205),(.09,.975,-.205),.011,red)
    hose((0,.831,-.168),(.131,.98,-.151),(.034,.845,-.042),(0,.767,-.064),.006)

def console():
    # Tilted panel and the separate port-side pitch indicator
    p=(0,1.007,-.565)
    v,w=(0,cos(.41),-sin(.41)),(0,sin(.41),cos(.41))
    def pos(x,y,z): return off(off(off(p,X,x),v,y),w,z)
    def rect(x,y,z,sx,sy,sz,color):
        box(pos(x,y,z),(sx,sy,sz),color,(X,v,w))
    def disk(x,y,z,r,c,depth=.003,n=16):
        tube(pos(x,y,z),pos(x,y,z+depth),r,c,n)
    for x in (-.067,.067):
        tube((x,.749,-.307),pos(x,-.135,-.05),.019,alloy)
        tube((x,.449,-.532),pos(x,-.08,-.095),.017,steel)
    rect(0,0,-.058,.264,.31,.116,white)
    rect(0,0,0,.259,.306,.006,black)
    rect(-.148,.083,-.013,.041,.089,.048,steel)
    rect(-.148,.083,.012,.026,.071,.004,black)
    for y in range(9):
        rect(-.153,.055+y*.007,.014,.011 if y%2==0 else .006,.001,.001,silver)
    rect(-.14,.082,.014,.011,.003,.002,amber)
    for x in (-.122,.122):
        for y in (-.145,.024,.145):
            disk(x,y,.003,.003,silver,n=6)
    # Compass, attitude and speed dials
    for x,y,r in [(-.073,.082,.047),(.006,.101,.016),(.068,.099,.025)]:
        disk(x,y,.003,r,alloy,n=32)
        disk(x,y,.006,r*.89,black,n=32)
        for j in range(36):
            t=pi*j/18
            if x>0 and cos(t)<0: continue
            a,b=(cos(t),-sin(t)),(sin(t),cos(t))
            u=off(mul(X,a[0]),v,a[1])
            up=off(mul(X,b[0]),v,b[1])
            box(pos(x+b[0]*r*.74,y+b[1]*r*.74,.0095),(.0017,r*(.24 if j%3==0 else .1),.001),
                white,(u,up,w))
        tube(pos(x,y,.011),pos(x-r*.44,y+r*.43,.011),.0013,amber,6)
        disk(x,y,.011,.003,silver,n=8)
        rect(x,y+r+.007,.004,1.1*r,.002,.001,white)
    for x in (-.086,-.061):
        rect(x,.071,.009,.018,.009,.002,alloy)
        rect(x,.071,.011,.016,.007,.002,black)
        for k in range(3): rect(x-.005+.005*k,.071,.012,.002,.004,.001,cloth)
    for x in [.018,.065,.1]:
        disk(x,.05,.003,.006,silver,.006)
        disk(x,.05,.009,.005,red if x==.1 else black)
    rect(0,.03,.004,.252,.001,.001,alloy)
    rect(.034,-.054,.004,.19,.001,.001,alloy)
    rect(-.06,-.06,.004,.001,.173,.001,alloy)
    for x in [-.041,-.012,.049,.079]:
        rect(x,-.012,.004,.026,.063,.002,alloy)
        rect(x,-.012,.006,.022,.057,.002,black)
        for j in range(11):
            rect(x-.004,-.036+.0048*j,.008,.008 if j%2==0 else .004,.001,.001,white)
        rect(x+.005,-.012,.008,.004,.049,.001,steel)
        rect(x+.005,-.003,.009,.008,.003,.001,amber)
        rect(x,.023,.004,.017,.002,.002,cloth)
    def toggle(x,y,f):
        disk(x,y,.004,.007,silver,.005,10)
        disk(x,y,.009,.0045,steel,.003,8)
        tube(pos(x,y,.011),pos(x,y+f*.006,.023),.0027,white,8)
        rect(x,y+.011,.005,.013,.0016,.002,silver)
    for j in range(6):
        toggle(-.092,.005-j*.026,1)
    for i in range(8):
        for j in range(2):
            toggle(-.045+.022*i,-.083-.044*j,1 if i<6 else -1)
    for j in range(2): toggle(.019,.005-.033*j,-1)
    rect(0,.152,-.014,.155,.012,.048,black)
    for j in range(10):
        rect(-.067+j*.015,.159,-.014,.008,.002,.042,amber)
    # Dual grab rails flanking the console
    for s in (-1,1):
        path([(s*.079,.797,-.277),(s*.122,.804,-.325),(s*.186,1.069,-.521),
              (s*.165,1.091,-.546),(s*.123,1.063,-.579)],.012,white,10)

def communications():
    # Thermal blankets, batteries, TV pan mechanism and gold insulated LCRU
    for s in (-1,1):
        foil((s*.219,.576,-1.071),(.417,.147,.588),white,.002)
        for z in (-.909,-1.226):
            box((s*.219,.651,z),(.421,.011,.02),tint(cloth,.75))
        for x in (.016,.423):
            box((s*x,.65,-1.069),(.01,.01,.57),cloth)
    foil((0,.583,-1.425),(.535,.148,.202))
    for x in (-.17,.17):
        box((x,.615,-1.429),(.014,.10,.218),tint(gold,.78))
    path([(-.126,.601,-1.518),(-.126,.601,-1.569),(-.096,.601,-1.583),
          (.096,.601,-1.583),(.126,.601,-1.569),(.126,.601,-1.518)],.009,silver)
    x,z=.368,-1.341
    tube((x,.599,z),(x,.804,z),.031,steel,14)
    box((x,.788,z),(.182,.113,.194),alloy)
    for i in range(3):
        tube((x+.044*(i-1),.791,z-.096),(x+.044*(i-1),.791,z-.116),.016,black)
    tube((x,.841,z),(x,.944,z),.064,gold,20)
    tube((x,.872,z),(x,.893,z),.067,steel,20)
    for s in (-1,1):
        box((x+s*.085,.987,z),(.029,.139,.067),gold)
        tube((x+s*.064,1.04,z),(x+s*.106,1.04,z),.026,alloy)
    foil((x,1.044,z),(.141,.109,.288),gold,.002)
    box((x,1.103,z),(.142,.014,.257),blue)
    for i in range(8): box((x,1.111,z-.111+i*.032),(.14,.002,.002),alloy)
    tube((x,1.044,z-.131),(x,1.044,z-.189),.053,white,24)
    tube((x,1.044,z-.19),(x,1.044,z-.206),.047,white,24,True,.056)
    tube((x,1.044,z-.206),(x,1.044,z-.207),.04,black,24)
    tube((x,1.044,z-.207),(x,1.044,z-.208),.027,col(0x213651,.76),24)
    hose((x,1.044,z+.139),(.675,1.19,-1.146),(.56,.691,-1.17),(x,.795,z+.076),.005,cloth)
    hose((x,.771,z+.085),(.24,.647,-1.134),(-.42,.631,-.997),(0,.655,-1.479),.006,white)
    # 16 mm DAC on starboard handhold
    x,z=.186,-.517
    tube((x,1.024,z),(x,1.23,z),.012,alloy)
    tube((x,1.131,z),(x,1.255,z),.023,black)
    box((x,1.288,z),(.081,.087,.159),alloy)
    box((x+.04,1.288,z),(.007,.067,.141),white)
    tube((x,1.288,z-.069),(x,1.288,z-.106),.03,black,16)
    tube((x,1.288,z-.105),(x,1.288,z-.129),.025,steel,16,True,.038)
    tube((x,1.288,z-.128),(x,1.288,z-.132),.031,black,16)
    hose((x+.015,1.267,z+.04),(.31,1.009,-.221),(.238,1.032,-.241),(x,1.054,z),.004)
    # Low-gain omni antenna and perforated shell. On driver's handrail.
    x,z=-.183,-.525
    tube((x,1.039,z),(x,1.751,z),.0085,alloy)
    tube((x,1.061,z),(x,1.197,z),.016,white)
    axis=norm((.59,.81,.05))
    a=(x,1.75,z)
    tube(a,off(a,axis,.247),.015,white,12)
    tube(off(a,axis,.084),off(a,axis,.143),.065,white,24)
    u,v=axes(axis)
    for j in range(16):
        d=off(mul(u,cos(j*pi/8)),v,sin(j*pi/8))
        for h in [.1,.126]:
            tube(off(off(a,axis,h),d,.064),off(off(a,axis,h),d,.067),.007,steel,6)
    hose(a,(-.35,1.634,-.411),(-.329,1.034,-.56),(-.168,1.026,-.649),.005,cloth)

def dish():
    # Folding parabolic mesh antenna. Tapered facets between radial ribs.
    x,z=-.473,-1.362
    mast=(x,1.898,z)
    tube((x,.451,z),mast,.014,silver,12)
    tube((x,.483,z),(-.384,.483,z),.029,silver)
    tube((x,.46,z),(x,.985,z),.021,alloy,12)
    for h in [.563,.898,1.138,1.827]:
        tube((x,h,z),(x,h+.041,z),.029,steel,12)
        tube((x,h+.021,z),(x-.047,h+.021,z),.008,alloy)
    axis=norm((-.673,.729,-.174))
    u,v=axes(axis)
    center=off(mast,axis,.087)
    tube(off(mast,axis,-.029),center,.049,steel,12)
    tube(off(mast,X,-.056),off(mast,X,.056),.034,silver,12)
    tube(mast,off(mast,axis,-.544),.01,alloy)
    tube(off(mast,axis,-.444),off(mast,axis,-.556),.014,rubber)
    hose((x,.549,z),(-.904,1.206,-1.481),(-.448,1.689,-1.297),mast,.006,white)
    hose((x,.546,z),(-.554,.837,-1.282),(-.363,.675,-1.204),(0,.627,-1.362),.005,white)
    for i in range(12):
        ang=i*pi/6
        def radial(t): return off(mul(u,cos(t)),v,sin(t))
        def pt(r,t):
            # Slightly scalloped profile between ribs
            t01=(t-ang)*6/pi
            r=r*(1-.027*sin(t01*pi))
            return off(off(center,radial(t),r),axis,.666*r*r-.013*r/.467*sin(t01*pi))
        for j in range(8):
            r=.027+j*.055
            tube(pt(r,ang),pt(r+.055,ang),.0052,gold,6,False)
            for k in range(5):
                a,b=ang+k*pi/30,ang+(k+1)*pi/30
                c=col(0xb9a779,.64) if i%2 else col(0xc6b88a,.61)
                n=norm(off(axis,radial((a+b)/2),-1.38*(r+.027)))
                face(pt(r,a),pt(r+.055,a),pt(r+.055,b),pt(r,b),tint(c,rng.uniform(.95,1)),n)
                if j==7: tube(pt(.467,a),pt(.467,b),.0037,silver,5,False)
        tube(pt(.457,ang),pt(.477,ang),.008,alloy)
        tube(off(center,axis,.023),pt(.169,ang),.007,silver)
    tube(off(center,axis,-.055),off(center,axis,.051),.072,alloy,24)
    tube(off(center,axis,.041),off(center,axis,.354),.018,white,16)
    tube(off(center,axis,.318),off(center,axis,.364),.047,alloy,16)
    tube(off(center,axis,.36),off(center,axis,.381),.042,white,16)
    for t in [0,pi]:
        tube(off(center,axis,.353),off(off(center,axis,.353),radial(t),.084),.005,silver)

def payload():
    # Rear geology tools pallet and clamps. Thin rack leaves the motor visible.
    for z in (.87,1.27):
        for x in [-.448,0,.448]:
            tube((x,.486,z),(x,.772,z),.015,alloy)
            tube((x,.486,z),((x+.206) if x<0 else (x-.206),.698,z),.012,silver)
        for y in [.602,.739,.792]:
            tube((-.48,y,z),(.48,y,z),.015,silver)
    for x in [-.472,-.239,0,.239,.472]:
        tube((x,.637,.718),(x,.637,1.37),.013,alloy)
        tube((x,.747,.718),(x,.747,1.345),.013,alloy)
        for z in [.798,1.274]:
            tube((x,.744,z),(x,.744,z+.042),.022,steel)
    for s in (-1,1):
        x=s*.244
        box((x,.687,1.063),(.389,.148,.34),steel)
        foil((x,.816,1.063),(.385,.113,.309),cloth,.003)
        for dx in (-.131,.131):
            box((x+dx,.809,1.066),(.024,.165,.333),tint(cloth,.69))
        box((x,.688,1.365),(.103,.193,.073),alloy)
        tube((x,.687,1.359),(x,.687,1.443),.033,steel,16)
    # Distinct white equipment bags aft of passenger and side-mounted extension pole
    for j in range(2):
        x=.162+.201*j
        box((x,1.031,.961),(.199,.351,.146),alloy)
        foil((x,1.037,1.042),(.174,.302,.087),white,.0023)
        box((x,1.094,1.088),(.174,.021,.012),cloth)
        box((x,1.163,1.089),(.105,.038,.009),white)
    path([(.05,1.149,.933),(.05,1.277,.933),(.084,1.311,.933),(.435,1.311,.933),
          (.467,1.277,.933),(.467,1.149,.933)],.011,silver)
    for x in [.144,.358]:
        tube((x,1.188,.961),(x,1.299,.939),.012,alloy)
    tube((.477,.634,1.185),(.477,1.409,1.185),.014,alloy)
    tube((.477,1.407,1.185),(.33,1.407,1.185),.013,steel)
    for h in [.858,.878,1.069,1.119]:
        tube((.477,h,1.185),(.477,h+.021,1.185),.02,silver)
    # Left side open carrier, rake, drill and capped sample tubes
    for x in [-.461,-.196,-.048]:
        tube((x,.754,.918),(x,1.161,.918),.011,silver)
    for y in [.944,1.114]:
        tube((-.472,y,.92),(-.036,y,.92),.014,steel)
    for j in range(7):
        x=-.422+j*.035
        tube((x,.733,.942),(x,1.076,.942),.015,silver,10)
        tube((x,1.064,.942),(x,1.091,.942),.017,alloy,10)
        tube((x,1.085,.942),(x,1.09,.942),.0175,amber,10)
    tube((-.167,.766,.975),(-.167,1.311,.975),.02,alloy,12)
    tube((-.167,1.194,.975),(-.167,1.243,.975),.035,steel,12)
    tube((-.167,1.311,.975),(-.167,1.357,.975),.023,silver,12,True,.011)
    box((-.086,1.142,1.024),(.13,.107,.072),silver)
    for j in range(8):
        x=-.144+j*.0167
        tube((x,1.118,1.049),(x,1.21,1.126),.004,alloy,6)
    for x in (-.371,-.23):
        box((x,.994,.968),(.036,.091,.049),alloy)
        tube((x,.994,.974),(x,.994,1.002),.013,steel)
    for x in (-.473,.473):
        for y in [.781,.904]:
            tube((x,y,.886),(x,y,1.239),.017,alloy)
            tube((x,y,1.168),(x,y,1.263),.024,black)
    for x in (-.431,.431):
        hose((x,.635,1.383),(x,.441,1.659),(x*.42,.435,1.511),(x*.42,.657,1.323),.009,cloth)
    hose((-.32,.796,1.267),(-.314,1.145,1.146),(-.199,1.038,1.277),(-.239,.816,1.261),.009)
    hose((.272,.776,1.291),(.212,.876,1.349),(.071,1.11,1.094),(.129,.786,1.264),.009)

def flags():
    # Small US flag decals across the forward fenders.
    for s in (-1,1):
        def corner(t,x,h=0):
            return (s*.915+x,.409+(.461+h)*cos(t),-1.145+(.461+h)*sin(t))
        for j in range(13):
            t=-.473-j*.016
            face(corner(t,-.084),corner(t-.016,-.084),corner(t-.016,.084),corner(t,.084),
                 red if j%2==0 else white,(0,cos(t),sin(t)))
        face(corner(-.473,.016,.001),corner(-.585,.016,.001),corner(-.585,.084,.001),
             corner(-.473,.084,.001),blue,(0,cos(.53),-sin(.53)))
        for j in range(5):
            for k in range(6):
                x=.022+k*.01+.004*(j%2)
                t=-.482-j*.021
                face(corner(t,x,.002),corner(t-.008,x,.002),corner(t-.008,x+.004,.002),
                     corner(t,x+.004,.002),white,(0,cos(t),sin(t)))

if __name__=='__main__':
    running_gear()
    seats()
    console()
    communications()
    dish()
    payload()
    flags()
    save('Rover')
    for side,s in [('L',-1),('R',1)]:
        for end in ['F','R']:
            wheel(s)
            save('Wheel'+end+side)
