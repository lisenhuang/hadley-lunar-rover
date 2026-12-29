"""Original Apollo 15 EVA-3 landmarks. Run python3 -B Tools/instruments.py.

Flag azimuth & dimensions: https://www.apollojournals.org/alsj/a15/a15FlagDeployment.html
Instrument set: https://pds.nasa.gov/ds-view/pds/viewContext.jsp?identifier=urn%3Anasa%3Apds%3Acontext%3Ainstrument_host%3Aspacecraft.a15a
Station and cables: https://www.nasa.gov/wp-content/uploads/static/history/alsj/HamishALSEP.html

Coordinates in metres. +X is east, -Z north. Instrument spacing is compressed
around the central station, not a survey of individual deployed positions.
"""
from math import sin, cos, pi, radians
from rover import (X, Y, Z, add, sub, mul, off, norm, cross, col, tint,
                   silver, alloy, black, white, steel, gold, blue, red, cloth,
                   vertex, indices, face, box, foil, tube, path, save)


def flag():
    east = (sin(radians(67)), 0, -cos(radians(67)))
    front = cross(east, Y)
    height = 2.24
    fly, hoist = 5*.3048, 3*.3048
    tube((0, -.11, 0), (0, height+.022, 0), .0127, silver, 14)
    for bottom, length, radius, material in [
            (.012,.14,.016,alloy), (.73,.078,.016,steel),
            (.746,.022,.017,silver), (height-.024,.055,.0185,alloy)]:
        tube((0,bottom,0),(0,bottom+length,0),radius,material,14)
    boom = (0,height,0)
    tube(boom,off(boom,east,fly+.01),.008,silver,10)
    tube(boom,off(boom,east,.079),.012,steel,10)
    tube(off(boom,east,fly-.005),off(boom,east,fly+.018),.010,alloy,10)

    # Folds held in place by the telescoping crossbar. No wind animation.
    def textile(u,v,offset=0):
        wrinkle = (.029*sin(8*pi*u-2*v)+.014*sin(17*pi*u+3*v)
                   +.013*sin(4*pi*v-5*u)+.035*sin(3*pi*u+1.22*v))
        depth = wrinkle*(1-(1-u)**8)*(1-(1-v)**5)
        rise = v*(.012*sin(14*u+v)+.012*u-.012*sin(9*u))
        p = off((0,height-hoist*v+rise,0),east,.013+u*(fly-.026*v))
        return off(p,front,depth+offset)

    navy, crimson, ivory = col(0x213968), col(0xb52632), col(0xf5f1e9)
    for side in [-1,1]:
        for i in range(60):
            for j in range(39):
                u,v = i/60,j/39
                mat = navy if j<21 and i<24 else (crimson if (j//3)%2==0 else ivory)
                corners = [textile(u+di/60,v+dj/39,side*.0009)
                           for di,dj in [(0,0),(0,1),(1,1),(1,0)]]
                if side<0:
                    corners.reverse()
                face(*corners,mat)
        for row in range(9):
            for column in range(6-row%2):
                u=(column+.5+.5*(row%2))*.4/6
                v=(row+1)*7/130
                center=vertex(textile(u,v,side*.004),mul(front,side),ivory)
                for k in range(10):
                    angle=pi*k/5
                    radius=.020 if k%2==0 else .0084
                    p=textile(u+sin(angle)*radius/fly,v-cos(angle)*radius/hoist,side*.004)
                    vertex(p,mul(front,side),ivory)
                for k in range(10):
                    a,b=center+1+k,center+1+(k+1)%10
                    indices.extend((center,b,a) if side>0 else (center,a,b))
    for v in [.026,.5,.973]:
        tube((0,height-hoist*v,0),textile(.009,v),.006,cloth)
    save('Flag')


def central_station():
    # Pallet and gold-blanketed electronics underneath the thermal sunshield.
    box((0,.028,0),(.764,.056,.677),alloy)
    foil((0,.165,0),(.694,.239,.617),gold,.004)
    box((0,.291,0),(.704,.016,.636),white)
    for side in [-1,1]:
        for sign in [-1,1]:
            x,z=side*.326,sign*.283
            tube((x,.272,z),(x,.612,z),.013,silver)
            tube((x,.278,z),(x,.331,z),.021,steel)
            tube((x,.311,z),(x*.7,.606,z),.005,alloy)
        box((0,.306,side*.314),(.682,.02,.014),steel)
        box((side*.366,.148,0),(.061,.138,.372),silver)
        for j in range(4):
            z=(j-1.5)*.079
            tube((side*.382,.148,z),(side*.411,.148,z),.026,black,12)
            tube((side*.409,.148,z),(side*.42,.148,z),.018,steel,12)
        box((0,.146,side*.318),(.439,.107,.026),white)
        for j in range(7):
            box(((j-3)*.053,.152,side*.334),(.038,.023,.009),black)
    box((0,.606,0),(.78,.023,.716),white)
    box((0,.595,0),(.77,.009,.708),silver)
    for sign in [-1,1]:
        for i in range(24):
            x=-.39+i*.0325
            def fold(a,b):
                return (x+.0325*a,.606-.087*b,sign*(.354+.024*b+.009*((i+a)%2)))
            face(fold(0,0),fold(1,0),fold(1,1),fold(0,1),tint(white,1-.095*(i%2)),(0,0,sign))
        box((sign*.386,.573,0),(.011,.084,.71),white)
    # Antenna post, gimbal, ground plane and 58 cm helical antenna radome.
    tube((0,.61,0),(0,1.046,0),.018,silver,12)
    for y in [.618,.764,.984]:
        tube((0,y,0),(0,y+.033,0),.027,steel,12)
    tube((-.072,1.045,0),(.072,1.045,0),.039,alloy,18)
    d=norm((-.08,.884,.46))
    pivot=(0,1.045,0)
    for low,high,r,c in [(.0,.07,.026,steel),(.062,.075,.154,silver),
                         (.076,.654,.019,white),(.099,.136,.026,alloy),(.649,.663,.021,steel)]:
        tube(off(pivot,d,low),off(pivot,d,high),r,c,24)
    box((-.289,.647,.232),(.103,.067,.074),silver)
    for i in range(3):
        box((-.32+.031*i,.683,.232),(.026,.008,.055),blue)
    path([(.023,.602,.004),(.039,.667,.013),(.029,.976,.015),(.056,1.05,.002)],.005,black)


def generator(x,z):
    # SNAP-27 heat-rejection fins.
    tube((x,.01,z),(x,.058,z),.227,alloy,24)
    tube((x,.054,z),(x,.472,z),.125,black,24)
    for j in range(8):
        t=j*pi/4
        r=(cos(t),0,sin(t))
        basis=(r,Y,cross(r,Y))
        box(off((x,.258,z),r,.173),(.15,.388,.012),steel,basis)
        box(off((x,.258,z),r,.249),(.014,.389,.014),silver,basis)
    for y in [.05,.444]:
        tube((x,y,z),(x,y+.026,z),.151,silver,24)
    tube((x,.469,z),(x,.498,z),.119,white,20)
    tube((x,.494,z),(x,.549,z),.047,alloy,18)
    tube((x,.542,z),(x,.562,z),.033,red,18)


def magnetometer(x,z):
    foil((x,.345,z),(.34,.233,.322),gold)
    box((x,.47,z),(.361,.024,.34),white)
    for j in range(3):
        a=j*2*pi/3
        d=(sin(a),0,cos(a))
        foot=off((x,.017,z),d,.387)
        tube((x,.392,z),foot,.012,alloy)
        tube(off(foot,Y,-.02),off(foot,Y,.011),.062,silver,14)
        end=off((x,1.037,z),d,.806)
        tube((x,.469,z),end,.014,silver)
        tube(off((x,.675,z),d,.257),end,.011,white)
        tube(end,off(end,Y,.13),.058,white,14)
        tube(end,off(end,Y,.016),.062,steel,14)


def seismometer(x,z):
    # Reflective thermal skirt and insulated PSE head.
    for i in range(36):
        def point(j,r,y):
            t=2*pi*j/36
            return (x+r*cos(t),y+.016*(j%2),z+r*sin(t))
        face(point(i,.18,.204),point(i+1,.18,.204),point(i+1,.725,.013),
             point(i,.725,.013),tint(silver,.86+.13*(i%2)))
    tube((x,.068,z),(x,.25,z),.212,gold,24,True,.155)
    tube((x,.249,z),(x,.298,z),.161,silver,24)
    tube((x,.292,z),(x,.329,z),.102,white,20)
    tube((x,.321,z),(x,.39,z),.01,steel)


def ribbon(a,b,seed):
    direction=norm(sub(b,a))
    side=norm(cross(Y,direction))
    previous=None
    for i in range(53):
        t=i/52
        p=off(a,sub(b,a),t)
        y=.017+.109*((1-t)**14+t**14)+.095*max(0,sin(24*t+seed))**7
        p=off((p[0],y,p[2]),side,.074*sin(t*pi)*sin(15*t+seed))
        edge=(off(p,side,-.023),off(p,side,.023))
        if previous:
            face(*previous,edge[1],edge[0],cloth,Y)
        previous=edge


def alsep():
    central_station()
    generator(-3.35,.14)
    magnetometer(2.63,-1.03)
    seismometer(.55,2.46)
    ribbon((-.407,0,.126),(-3.35,0,.14),1)
    ribbon((.41,0,-.12),(2.63,0,-1.03),3)
    ribbon((.41,0,.12),(.55,0,2.46),5)
    save('Alsep')


if __name__ == '__main__':
    flag()
    alsep()
