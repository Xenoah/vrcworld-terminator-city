"""Terminator / Mare East. Architectural skyline in metres. No imported models."""
from math import cos, sin, radians, degrees, atan2, hypot, pi, tan, sqrt
from random import Random


def _p(a, r, y):
    """Angle in degrees west to east, zero facing the visitor."""
    return (sin(radians(a))*r, y, cos(radians(a))*r)


def _cone(s,m,y,h,r,r2=None,n=32,cap=False):
    s.cyl(m,(0,y,0),(0,y+h,0),r,n,r2,cap)


def _rim(s,m,y,h,r,r2=None,n=32):
    _cone(s,m,y,h,r,r2,n,True)


def _band(s,m,a,r,y,w,h,d,b=0):
    s.box(m,_p(a,r,y),(w,h,d),(0,a,0),b=b)


def _shell(s,m,a,da,r,y,h,flare=0,th=.24,n=3):
    # Curved shell with recessed expansion joints between adjacent segments.
    verts=[]
    faces=[]
    for k in range(n+1):
        u=a+da*(k/n-.5)
        verts.extend([_p(u,r,y),_p(u,r+flare,y+h),
                      _p(u,r+flare-th,y+h),_p(u,r-th,y)])
        if k<n:
            j=k*4
            for t in range(4):
                f=j+t
                g=j+(t+1)%4
                faces.extend(((f,f+4,g),(g,f+4,g+4)))
    j=n*4
    faces.extend(((0,1,2),(0,2,3),(j,j+2,j+1),(j,j+3,j+2)))
    s.mesh(m,verts,faces)


def _pylon(s,x,y,z,h,th=.25):
    """Thin antenna plus transverse RF elements. Parameters in metres."""
    s.cyl('steel',(x,y,z),(x,y+.66*h,z),th,8,th*.68)
    s.cyl('frost',(x,y+h*.65,z),(x,y+h,z),th*.57,6,th*.31)
    for t in (.41,.49,.56):
        s.box('grey',(x,y+t*h,z),(th*5,th*.42,th))
    s.cyl('orange',(x,y+.67*h,z),(x,y+.78*h,z),th*.73,6)
    s.box('alert',(x,y+h,z),(th*.93,th*.79,th*.93))


def _terrace(s,y,r,count,warmth,rng,detail=True):
    """Wraparound shaded windows cut into the pressure vessel."""
    step=360/count
    w=2*r*tan(pi/count)
    _rim(s,'visor',y,1.35,r,n=count*2)
    for i in range(count):
        a=i*step
        _band(s,'steel',a,r+.015,y+.67,.14,1.37,.25)
        if i%6==0:
            _band(s,'hull',a,r+.19,y+.67,.50,1.43,.4)
        # Occupancy varies by compartment. Keep maintenance bays dark.
        if rng.random()>.26 and cos(radians(a))>-.65:
            _band(s,rng.choice(warmth),a+step*.5,r+.028,y+.77,
                  w*rng.uniform(.35,.76),rng.uniform(.13,.39),.045)
        if detail:
            _band(s,'carbon',a+.5*step,r+.05,y+.24,w*.97,.085,.08)
            _band(s,'grey',a+.5*step,r+.22,y+1.29,w*.99,.13,.62)
    _rim(s,'steel',y-.13,.15,r+.25,n=count)
    _rim(s,'carbon',y+1.27,.23,r+.37,n=count)


def _canopy(s):
    # Offset bank of thermal-control vanes. A narrow reveal between blades
    # gives a crisp silhouette above the circular life-support deck.
    x,z=-5.48,1.38
    s.box('steel',(x,17.62,z),(1.46,3.03,1.81),b=.14)
    for side in [-1,1]:
        s.cyl('hull',(x,17.52,z+side*1.38),(x,20.38,z+side*.42),.21,8)
    s.cyl('steel',(x,18.57,z),(x,21.14,z),.32,10)
    s.cyl('orange',(x,19.3,z),(x,19.71,z),.37,10)
    g=s.child('Heat rejection',(x,21.08,z),(0,-58,0))
    g.cyl('ink',(-4.43,0,0),(4.43,0,0),.19,8)
    g.box('grey',(0,.23,-.09),(8.56,.31,.53))
    for j in range(6):
        u=(j-2.5)*1.43
        g.box('steel',(u,.01,0),(.19,.92,.63))
        g.box('hull',(u,.89,.33),(1.31,3.33,.18),(-24,0,0))
        g.box('ink',(u,.93,.44),(1.21,3.21,.09),(-24,0,0))
        for i in range(4):
            g.box('grey',(u,1.98-i*.71,.04+i*.32),(1.17,.067,.086),(-24,0,0))
    for t in (-1,1):
        g.box('orange',(t*4.37,-.01,0),(.37,.38,.44))
        g.box('alert',(t*4.37,.25,0),(.21,.21,.22))


def _drum(s):
    rng=Random(19065)
    # The central pressure shaft is carried on a splayed service core.
    _rim(s,'basalt',-5,3.1,8.55,8.24)
    _rim(s,'ink',-1.9,.65,8.13,7.23)
    _rim(s,'steel',-1.26,18.1,6.22)
    _rim(s,'grey',-.85,2.46,6.99,6.43)
    _rim(s,'carbon',1.51,1.91,7.08)
    _rim(s,'steel',2.38,.19,7.39)
    _rim(s,'gold',2.87,.48,7.32)
    for i in range(16):
        a=22.5*i
        for j,m in enumerate(['nickel','steel']):
            s.cyl(m,_p(a+j*3,7.24,-1.6),_p(a+j*3,6.66,3.17),.135,7)
        _band(s,'ink',a,7.65,-.93,.78,1.62,.54)
    # Angular pinned outriggers below the inhabited annuli.
    for i in range(8):
        a=i*45-4
        foot=_p(a,9.35,-2.15)
        _band(s,'steel',a,9.35,-2.74,2.83,1.69,1.93,.18)
        for side in (-1,1):
            joint=_p(a+side*1.48,8.12,2.89)
            top=_p(a+side*9.6,9.15,5.25)
            s.cyl('grey',_p(a+side*2.1,9.35,-2.15),joint,.29,6)
            s.cyl('nickel',_p(a+side*5,9.27,-2.15),joint,.091,6)
            s.cyl('hull',joint,top,.32,6)
            _band(s,'ochre',a+side*9.6,9.14,5.02,.88,.47,.9)
        _band(s,'ochre',a,9.15,-1.38,1.47,.57,.95,.1)
        _band(s,'carbon',a,8.23,2.8,1.4,.93,1.24,.16)
        _band(s,'amber',a,8.91,2.81,.81,.11,.06)
    # Two nested habitation decks. Each panel joint has a distinct radial seam.
    for j,(y,r) in enumerate([(3.34,9.98),(9.6,8.68)]):
        phase=j*7.5
        _rim(s,'carbon',y,1.02,r-2.47,r-.24,n=48)
        _cone(s,'steel',y+.94,5.01,r-.33,n=48)
        for i in range(24):
            a=i*15+phase
            m=['hull','frost','hull','hull','hull','grey'][i%6]
            _shell(s,m,a,14.72,r-2.51,y,.98,2.48)
            _shell(s,m,a,14.72,r+.06,y+1,1.35)
            _shell(s,'hull',a,14.72,r+.14,y+3.95,1.5)
            _shell(s,'frost',a,14.72,r+.14,y+5.45,.61,-.92)
            _band(s,'steel',a+6,r+.23,y+4.74,.13,1.17,.26)
            _band(s,'ink',a-3.17,r+.18,y+4.99,.66,.21,.17)
            _band(s,'grey',a-4.76,r+.13,y+1.79,.5,.78,.21)
            if i%3==1:
                _band(s,'ice',a-3.17,r+.28,y+4.99,.53,.073,.07)
            if i%3==0:
                _band(s,'ochre',a,r+.18,y+4.67,.45,1.45,.1)
                _band(s,'ochre',a,r+.12,y+1.66,.45,1.28,.1)
            elif i%3==2:
                for row in range(3):
                    _band(s,'ink',a+1.8,r+.074,y+1.42+.21*row,1.12,.12,.14)
        _rim(s,'ink',y+2.28,.22,r+.11,n=48)
        _terrace(s,y+2.43,r-.26,48,['warm','warm','ice','lamp'],rng)
        _rim(s,'nickel',y+3.84,.12,r+.13,n=48)
        _rim(s,'ink',y+5.97,.30,r-.9,n=48)
        # Spanning load bands bridge both window and cladding joints.
        for a in range(0,360,45):
            a+=phase+7.5
            _band(s,'steel',a,r+.25,y+3.17,.74,4.46,.62,.13)
            _band(s,'hull',a,r+.55,y+3.22,.57,3.99,.28,.07)
            for t in [1.97,4.43]:
                _band(s,'carbon',a,r+.62,y+t,.76,.24,.38)
            _band(s,'aqua',a,r+.73,y+3.11,.09,1.4,.04)
    # Recessed crown. A gold thermal skirt, a white pressure cap and three
    # concentric guard hoops break up the silhouette of the roof.
    _rim(s,'grey',15.76,.71,7.83,7.42)
    _rim(s,'ink',16.36,1.55,6.72)
    _rim(s,'gold',16.53,1.23,6.86,6.55)
    _rim(s,'hull',17.72,.54,6.91,6.56)
    _rim(s,'frost',18.23,1,6.54,4.36)
    _rim(s,'steel',19.22,.36,4.39)
    _rim(s,'hull',19.52,.82,3.88,2.64)
    _rim(s,'carbon',20.34,.18,2.64)
    for i in range(24):
        a=i*15
        _band(s,'steel',a,7.23,17.02,.13,1.17,.14)
        _band(s,'nickel',a+7.5,7.23,17.58,1.94,.07,.08)
        _band(s,'grey',a,6.74,17.14,.18,1.21,.47)
        if i%4==0:
            _band(s,'orange',a,7.92,15.92,.8,.66,.4)
            _band(s,'alert',a,7.92,16.32,.27,.13,.22)
            _band(s,'hull',a,3.88,19.47,.9,.83,.84)
    _pylon(s,-.5,20.39,.03,5.44,.23)
    _pylon(s,1.5,20.39,.44,3.41,.17)
    _canopy(s)
    # Asymmetric service spine masks elevator cabs. Oversize recognition marks.
    a=1
    _band(s,'carbon',a,8.81,7.34,4.23,19.42,3.98,.37)
    _band(s,'grey',a,9.59,7.37,3.9,19.51,2.91,.26)
    _band(s,'hull',a,10.63,9.81,3.69,14.42,1.49,.28)
    _band(s,'orange',a,10.64,12.02,3.71,3.62,1.51,.18)
    _band(s,'ink',a,10.6,5.13,3.7,.72,1.68,.12)
    s.label('04',_p(a,11.419,12.05),3.14,2.97,(0,a,0),'frost')
    s.label('MARE',_p(a,11.433,9.43),2.64,.85,(0,a,0))
    s.label('HABITAT',_p(a,11.49,5.15),2.36,.49,(0,a,0),'ice')
    _band(s,'ink',a,10.64,16.33,3.71,.43,1.54)
    for i in range(5):
        _band(s,'steel',a,11.36,14.13+i*.34,2.89,.15,.1)
    for y in [6.18,8.76,10.03,13.89,15.93]:
        _band(s,'steel',a,11.399,y,3.32,.073,.063)
        for j in [-1,1]:
            _band(s,'ink',a+j*7.59,11.516,y+.13,.094,.093,.041)
    _band(s,'carbon',a,11.39,7.5,2.93,1.93,.13)
    _band(s,'visor',a,11.46,7.5,2.77,1.73,.07)
    for k in range(7):
        _band(s,'grey',a,11.57,6.78+.24*k,2.71,.083,.34)
    for k in range(2):
        _band(s,'warm',a,11.53,6.91+.96*k,2.45,.088,.04)
    for side in (-1,1):
        x=side*2.07+.18
        for dx,z in [(0,10.3),(.26,10.08)]:
            s.cyl('nickel',(x+side*dx,-1.53,z),(x+side*dx,17.21,z),.13,8)
        for i in range(8):
            s.box('ink',(x,-.25+i*2.32,10.26),(.64,.14,.52))
        s.box('steel',(x,17.6,10.11),(.79,1.23,1.24),b=.13)
        s.box('alert',(x,18.23,10.38),(.18,.14,.21))
    _band(s,'steel',a,10.19,1.17,3.71,3,2.51,.25)
    _band(s,'ink',a,11.42,1.08,2.72,2.64,.36,.1)
    _band(s,'aqua',a,11.65,2.18,2.17,.096,.24)


def _bridge(s,name,x1,z1,x2,z2,y,width=3.36,high=True):
    """Pressurised transfer tube with underslung heat recovery lines."""
    length=hypot(x2-x1,z2-z1)
    heading=degrees(atan2(z1-z2,x2-x1))
    g=s.child(name,((x1+x2)/2,y,(z1+z2)/2),(0,heading,0))
    n=round(length/(3.36 if high else 5.3))
    seg=length/n
    side=width*.5
    g.box('visor',(0,.25,0),(length,1.7,width-.29))
    g.box('steel',(0,-.8,0),(length,.72,width))
    g.box('ink',(0,-1.46,0),(length,.7,width*.68))
    g.box('steel',(0,1.48,0),(length,.95,width))
    if high:
        # Shielded power harness and a pair of capillary thermal rails.
        for j in range(2):
            z=.86+j*.31
            g.cyl('steel' if j else 'nickel',(-length/2,2.25,z),(length/2,2.25,z),.123,7)
        g.cyl('ink',(-length/2,-1.28,side+.16),(length/2,-1.28,side+.16),.083,6)
    for sign in (-1,1):
        z=sign*side
        g.cyl('steel',(-length/2,-1.63,.77*z),(length/2,-1.63,.77*z),.22,8)
        g.cyl('gold',(-length/2,-1.33,.91*z),(length/2,-1.33,.91*z),.11,8)
    for k in range(n):
        x=-length/2+seg*(k+.5)
        g.box('hull',(x,1.48,0),(seg-.05,1.17,width+.24),b=.24 if high else 0)
        g.box('grey',(x,-.93,0),(seg-.05,.8,width+.22))
        if high:
            g.box('steel',(x,2.12,.94),(.19,.62,.91))
            g.box('grey',(x,2.14,.94),(.28,.37,.82))
            if k in [1,2,n-3,n-4]:
                g.box('carbon',(x,2.31,-.46),(seg-.54,.58,1.41),b=.084)
                g.box('hull',(x,2.59,-.46),(seg-.51,.26,1.52),b=.093)
                g.box('grey',(x,2.24,.34),(seg-.71,.32,.16))
            if k%4==1:
                g.box('orange',(x+seg*.5,2.12,1.32),(.39,.51,.55))
                g.box('amber',(x+seg*.5,2.39,1.31),(.21,.13,.33))
        for sign in ([1,-1] if high else [1]):
            z=sign*side
            g.box('ink',(x,.15,.94*z),(.11,1.54,.23))
            g.box('hull',(x+seg*.5,.31,.96*z),(.37,3.43,.45))
            g.box('steel',(x+seg*.5,-1.45,.91*z),(.43,1.18,.33))
            g.box('steel',(x,.82,1.016*z),(seg,.13,.44))
            if k%6==3:
                g.box('teal',(x,.11,.99*z),(seg-.3,1.92,.19))
                if sign>0:
                    g.label('TRANSIT',(x,.29,side+.157),seg*.76,.43,m='frost')
            else:
                if k%5!=2:
                    g.box(['ice','warm','aqua','lamp'][k%4],(x-.23*seg,.47,.96*z),(.31*seg,.12,.09))
                if k%3!=2:
                    g.box('ice',(x+.23*seg,.47,.96*z),(.36*seg,.12,.09))
                elif high:
                    g.box('hull',(x+.23*seg,.17,.99*z),(.42*seg,1.22,.28))
                    for j in range(3):
                        g.box('steel',(x+.23*seg,.41-.19*j,1.08*z),(.27*seg,.091,.096))
            g.box('ochre',(x+seg*.5,-.94,z+.03*sign),(.39,.52,.44))
            if high:
                g.box('ice',(x,-.96,z+.11*sign),(seg*.55,.078,.08))
                g.box('ink',(x,1.52,z+.16*sign),(.7,.23,.13))
                g.box('nickel',(x,1.71,z+.16*sign),(1.1,.09,.08))
                g.box('steel',(x+seg*.5,1.17,z+.17*sign),(.19,1.63,.37))
                g.box('grey',(x+seg*.5,-1.28,z+.12*sign),(.21,.61,.41))
                g.box('grey',(x-.33*seg,1.51,z+.13*sign),(.29,.67,.13))
                g.box('ink',(x+.31*seg,1.52,z+.13*sign),(.56,.48,.13))
                for j in [-1,1]:
                    g.box('grey',(x+.31*seg,1.52+.083*j,z+.21*sign),(.44,.081,.08))
    for i in range(1,n,4):
        x=i*seg-length/2
        g.box('basalt',(x,-y-3.24,0),(2.94,2.45,width+1.02),b=.26)
        g.box('steel',(x,-y*.5-2,0),(1.15,y+.5,width-.83))
        g.box('ink',(x,-1.96,0),(2.35,.29,width+.72))
        for j in (-1,1):
            z=j*side
            g.box('ochre',(x,-1.83,z),(.98,1.96,.61))
            g.box('amber',(x,-1.48,1.21*z),(.46,.12,.11))
            for t in (-1,1):
                g.cyl('grey',(x,-y-1.93,z*.63),(x+t*seg*.76,-1.39,z*.84),.17,6)
                if high:
                    g.cyl('steel',(x,-y-.41,z*.69),(x+t*seg*.59,-1.51,z*.91),.113,6)
                    g.box('grey',(x+t*.44,-y*.5-2.16,z*.72),(.26,y+.26,.29))
            if high:
                g.box('ink',(x,-y+1.03,z*.77),(.87,1.29,.24))
                g.box('ochre',(x,-y+1.07,z*.86),(.75,1.16,.11))
                g.box('ink',(x,-y-.52,z*.79),(1.29,.38,.33))
                if j==1:
                    g.label('T'+str(i),(x,-y+1.08,z*.86+.081),.66,.59,m='ink')


def _spire(s):
    """East control spindle. Chassis loads pass through an external truss."""
    rng=Random(381)
    _rim(s,'basalt',-5.8,3.82,7.72,7.19,20)
    _rim(s,'carbon',-2,2.34,6.59,6.23,24)
    _rim(s,'hull',.11,2.55,6.31,5.69,24)
    _rim(s,'steel',1.43,.28,6.07,6,24)
    _rim(s,'grey',2.52,.86,5.83,4.88,24)
    _rim(s,'ink',3.32,2.7,4.79,4.91,24)
    _rim(s,'hull',5.94,.81,5.09,4.81,24)
    _rim(s,'gold',6.73,.62,4.58,3.38,24)
    _rim(s,'carbon',7.2,.36,3.75,3.62,24)
    _cone(s,'steel',7.44,6.9,2.05,1.71,20)
    for i in range(12):
        a=i*30
        _band(s,'grey',a,6.72,-.83,1.13,2.31,1.12,.14)
        _band(s,'ochre',a,6.82,.43,.83,.4,.84)
        _band(s,'grey',a,4.72,4.64,.46,2.72,.6)
        _band(s,'warm' if i%3 else 'aqua',a+15,4.84,5.21,1.72,.32,.29)
        _band(s,'steel',a,2.13,10.52,.23,6.31,.48)
        if i%2==0:
            _band(s,'nickel',a+8,2.31,10.49,.1,6.29,.53)
            _band(s,'ice',a,2.37,10.45,.12,4.57,.12)
    for i in range(4):
        a=i*90+45
        _band(s,'ink',a,5.03,4.81,1.07,4.73,.96,.13)
        s.cyl('hull',_p(a,5.08,5.92),_p(a,3.44,12.04),.45,6)
        s.cyl('grey',_p(a,5.5,5.92),_p(a,3.89,12.02),.24,6)
        _band(s,'ochre',a,3.61,12,.91,.77,1.15,.16)
        for sign in [-1,1]:
            s.cyl('hull',_p(a,3.56,11.91),_p(a+sign*21,5.92,14.78),.27,6)
            s.cyl('nickel',_p(a+sign*6,5.14,6.05),_p(a+sign*19,5.78,14.61),.081,6)
            for j in range(4):
                s.cyl('grey',_p(a+sign*19,3.71-j*.26,7.1+j*1.24),
                      _p(a+sign*48,3.43-j*.21,8.37+j*1.24),.09,5)
    for j in range(5):
        _rim(s,'steel',7.08+1.21*j,.17,3.89-.27*j,3.85-.27*j,12)
    _rim(s,'steel',12.93,1.5,2.69,5.67,24)
    _rim(s,'carbon',14.27,.47,5.67,6.18,32)
    _rim(s,'hull',14.68,.9,6.29,6.48)
    _rim(s,'ink',15.53,.18,6.52)
    _rim(s,'ice',15.62,.073,6.54)
    _rim(s,'visor',15.65,1.93,5.99,6.71,48)
    _rim(s,'steel',17.53,.22,7.33,7.36,48)
    _rim(s,'frost',17.73,.61,7.41,7.12,48)
    _rim(s,'ochre',18.24,.15,7.22,n=48)
    _rim(s,'ink',18.38,.22,7.18,n=48)
    _rim(s,'hull',18.52,.53,6.89,5.21,48)
    for i in range(36):
        a=i*10
        s.cyl('steel',_p(a,6.01,15.64),_p(a,6.78,17.55),.094,6)
        if sin(radians(a))<.83 and i%4!=0:
            _band(s,rng.choice(['ice','warm','lamp']),a+5,6.48,16.9,.79,.2,.17)
        _band(s,'ink',a+5,6.35,15.16,.61,.24,.27)
        if i%3==0:
            _band(s,'steel',a,6.6,15.88,.22,2.89,.32)
            _band(s,'grey',a,7.34,18.01,.51,.73,.46)
            _band(s,'amber',a,7.62,18.07,.21,.14,.11)
            _band(s,'carbon',a,5.19,19.05,.72,.61,1.3)
            _band(s,'grey',a,5.19,19.32,.59,.26,1.19)
    # Service lift and a suspended bundle of fibre / utility lines.
    s.box('ink',(-5.35,6.51,1.01),(1.62,17.92,2.25),b=.23)
    s.box('frost',(-5.5,7.62,1.55),(1.66,14.94,1.36),b=.15)
    for j in range(6):
        s.box('grey',(-5.56,1.49+j*2.38,1.92),(1.91,.18,1.05))
        s.box('orange',(-5.98,2.54+j*2.38,2.23),(.38,1.82,.13))
    for j in range(3):
        s.cyl('nickel',(-6.34,-2.43,-.2+.37*j),(-6.34,14.76,-.2+.37*j),.12,7)
    s.box('teal',(0,1.25,5.96),(3.81,2.12,.79),b=.19)
    s.label('TWR',(0,1.25,6.38),2.99,1.38,m='frost')
    # Offset RF tower with visible triangular webs and multiple antenna planes.
    _rim(s,'carbon',18.92,1.23,3.27,2.21,24)
    _rim(s,'steel',20.07,.39,2.29,n=24)
    for j,(rad,rad2,h,y) in enumerate([(1.57,1.34,2.79,20.34),(1.34,.99,2.03,23.13),(.99,.56,2.39,25.16),(.56,.39,1.74,27.55)]):
        m='hull' if j%2 else 'orange'
        _rim(s,'steel',y,.17,rad+.26,n=12)
        for k in range(4):
            a=k*90+45
            s.cyl(m,_p(a,rad,y),_p(a,rad2,y+h),.127,7)
            s.cyl('steel',_p(a,rad,y),_p(a+90,rad2,y+h),.074,5)
            s.cyl('steel',_p(a+90,rad,y),_p(a,rad2,y+h),.061,5)
    for j,(x,y,z) in enumerate([(2.15,21.96,0),(-1.61,24.04,0),(.35,22.02,1.73),(.25,26.64,-1.56)]):
        s.cyl('steel',(0,y,0),(x,y,z),.16,6)
        s.box('hull',(x,y,z),(.53,2.42,.87),b=.16)
        s.box('grey',(x,y,z+.08),(.43,2.26,.83))
    _rim(s,'steel',29.26,.22,.76,n=12)
    _pylon(s,0,29.38,0,4.34,.17)
    _pylon(s,-3.39,18.84,-1.14,4.22,.14)
    _pylon(s,4.38,18.84,-1.4,3.21,.14)
    for x,z,rad in [(-2.56,2.25,1.19),(3.38,1.37,.85)]:
        s.cyl('ink',(x,18.83,z),(x,19.44,z),rad*.89,12)
        s.ball('hull',(x,19.98,z),(rad*2,rad*2.27,rad*2),16,8)
    for a in [45,160,270]:
        s.cyl('steel',_p(a,5.26,19.04),_p(a,.63,27.61),.035,5)


def _tank(s,num,x,z,r,h,accent='orange',detail=True):
    g=s.child('Cell '+str(num),(x,0,z))
    _rim(g,'basalt',-5,3.26,r+.56,r+.37,16)
    _rim(g,'carbon',-1.84,1.14,r+.31,r-.11,16)
    _rim(g,'hull',-.76,h+.52,r,n=20)
    _rim(g,'hull',h-.26,.22*r,r,.93*r,20)
    _rim(g,'frost',h-.26+.22*r,.27*r,.93*r,.43*r,20)
    _rim(g,accent,h-1.48,.67,r+.024,n=20)
    _rim(g,'steel',h-.29+.49*r,.16,r*.45,n=12)
    _rim(g,'grey',h-.17+.49*r,.37,r*.24,n=12)
    if not detail:
        return
    for j in range(3):
        _rim(g,'steel',-.43+j*(h-.3)*.5,.13,r+.13,n=20)
    for i in range(8):
        a=i*45
        _band(g,'steel',a,r+.08,h*.5-.12,.123,h+.04,.17)
        if i%2==0:
            _band(g,'steel',a,r+.18,-1.22,.51,2.72,.4)
            _band(g,'amber',a,r+.41,.04,.26,.13,.12)
    g.pipe('nickel',[(0,h+.35+.49*r,0),(.62*r,h+.35+.49*r,0),
        (r+.29,h+.12,.24),(r+.29,-1.39,.24),(r+.14,-1.6,1.67)],.145,8)
    for k in range(2):
        _band(g,'grey',25+13*k,r+.09,h*.5-.29,.084,h+.84,.22)
    for i in range(round(h/.35)+1):
        _band(g,'steel',31.5,r+.15,i*.35-.62,.26*r,.061,.11)
    # Equipment IDs stencil directly onto the cladding.
    _band(g,'teal',-21,r+.03,h*.51,1.64,.95,.13)
    g.label(str(num),_p(-21,r+.125,h*.51),1.1,.71,(0,-21,0),'frost')


def _arboretum(s,r,detail=True):
    # Staggered facets over a pressure dome. Inset panels leave visible webs.
    rng=Random(224)
    n=36 if detail else 20
    rows=7 if detail else 4
    _rim(s,'basalt',-5.2,3.64,r+1.01,r+.82,n)
    _rim(s,'grey',-1.65,1.19,r+.83,r+.4,n)
    _rim(s,'ink',-.54,2.06,r+.42,n=n)
    _rim(s,'hull',1.34,.86,r+.71,r+.19,n)
    _rim(s,'gold',2.16,.25,r+.14,n=n)
    _rim(s,'nickel',2.35,.19,r+.18,n=n)
    pts=[]
    faces=[]
    for j in range(rows+1):
        t=1.36*j/rows
        for i in range(n):
            a=(i+(j%2)*.5)*360/n
            pts.append(_p(a,cos(t)*r,2.4+sin(t)*r*(1.045 if detail else .77)))
            if j==rows:
                continue
            p=n*j+i
            q=n*j+(i+1)%n
            if j%2:
                faces.extend(((p,q,q+n),(p,q+n,p+n)))
            else:
                faces.extend(((p,q,p+n),(p+n,q,q+n)))
    s.mesh('grey',pts,faces)
    for i,tri in enumerate(faces):
        v=[pts[t] for t in tri]
        center=[sum(t[k] for t in v)/3 for k in range(3)]
        poly=[]
        for p in v:
            # Inset the individual panes and lift just clear of the frame.
            poly.append([center[k]*(.11)+p[k]*.89+(p[k]-(2.4 if k==1 else 0))*.005 for k in range(3)])
        m=rng.choice(['visor','blue','visor','teal','visor','blue','blue'])
        if (i//(2*n))>=rows-1 or (i%12 in (2,3) and i//(2*n)<2):
            m='hull'
        s.mesh(m,poly,[(0,1,2)])
    y=pts[-1][1]
    _rim(s,'steel',y-.08,.38,r*.235,r*.21,24)
    _rim(s,'hull',y+.21,.64,r*.23,r*.17,24)
    _rim(s,'grey',y+.8,.21,r*.13,n=24)
    _rim(s,'ink',y+.96,.42,r*.08,n=12)
    _rim(s,'alert',y+1.36,.14,.19,n=8)
    for i in range(n):
        a=i*360/n
        _band(s,'steel',a,r+.57,.43,.19,2.13,.34)
        _band(s,['ice','lamp','warm','warm'][i%4],a+180/n,r+.39,.73,3.57*r/n,.31,.23)
        if i%4==0:
            _band(s,'hull',a,r+.62,.76,.53,3.44,.53)
            _band(s,'orange',a,r+.81,1.31,.56,.47,.37)
        if detail and i%3==0:
            for k in range(rows):
                p=k*1.36/rows
                q=(k+1)*1.36/rows
                s.cyl('nickel',_p(a,r*cos(p),2.4+sin(p)*r*1.045),
                    _p(a,r*cos(q),2.4+sin(q)*r*1.045),.13,6,cap=False)


def _maintenance(s):
    """An open service bay with a raised shutter and a tyre rack."""
    s.box('deck',(0,-2.18,1.61),(4.27,.19,7.41))
    s.box('ink',(0,1.68,4.91),(4.19,.97,.91))
    for i in range(3):
        s.box('steel',(0,1.35+i*.27,5.37),(3.78,.23,.16))
    s.box('ochre',(0,1.17,5.34),(3.74,.18,.29))
    for i in range(10):
        s.box('carbon',(-1.56+i*.342,1.17,5.496),(.17,.16,.03),(0,0,-30))
    for k in [-1,1]:
        s.box('steel',(2.01*k,-.16,4.99),(.29,4.43,.76))
        s.box('carbon',(1.72*k,-1.11,1.6),(.49,1.86,4.24))
        s.box('grey',(1.67*k,-.32,1.6),(.63,.19,4.34))
        s.box('ink',(1.76*k,1.39,1.6),(.44,.52,4.41))
        s.box('lamp',(1.69*k,1.14,1.8),(.24,.18,4.19))
        s.box('ochre',(1.24*k,-2.069,2.01),(.088,.047,6.41))
    s.box('grey',(0,-.42,-.37),(2.96,3.19,.33))
    s.box('ink',(0,.72,-.13),(2.63,.49,.23))
    s.box('lamp',(0,.69,.033),(2.32,.14,.19))
    for i in range(3):
        x=(i-1)*.91
        s.box('deck',(x,-1.09,.12),(.89,1.93,.69))
        for j in range(4):
            s.box('ink',(x,-1.55+j*.31,.48),(.67,.13,.09))
    # Spare lunar wheels suspended on a repair stand. No freestanding loose
    # material in the passage outside the bay.
    s.box('orange',(-.36,-1.96,3.63),(1.89,.29,.79))
    for k in range(3):
        x=-1.03+k*.67
        s.box('steel',(x,-1.71,3.63),(.17,.58,.38))
    for x in (-.69,-.04):
        a=(x,-1.29,3.63)
        s.ring('steel',a,(0,0,1),.43,.14,16,6)
        s.cyl('ink',(x,-1.29,3.46),(x,-1.29,3.78),.36,12)
        s.cyl('ochre',(x,-1.29,3.71),(x,-1.29,3.87),.2,8)
        for j in range(12):
            t=j*30
            s.box('nickel',(x-.46*sin(radians(t)),-1.29+.46*cos(radians(t)),3.63),
                  (.091,.24,.27),(0,0,t))
    s.light((0,.88,2.18),'#ffe9b7',9.42,5.03)
    s.light((.97,.61,4.79),'#f0f9ff',5.19,3.69)


def _garage(s):
    # EV service bay at the foot of the 04 tower.
    s.box('basalt',(0,-2.87,0),(15.06,1.36,9.82),b=.37)
    for k in (-1,1):
        s.box('ink',(k*4.67,.03,0),(5.33,5.19,8.94),b=.38)
    s.box('ink',(0,.03,-2.35),(4.94,5.19,4.08),b=.23)
    _maintenance(s)
    s.box('grey',(0,2.58,0),(15.18,1.19,9.23),b=.37)
    s.box('hull',(0,3.1,-.29),(14.89,.73,8.51),b=.26)
    for k in range(6):
        x=-6.25+2.5*k
        s.box('hull',(x,2.77,4.36),(2.434,1.24,1.14),b=.095)
        s.box('steel',(x,2.99,4.914),(1.75,.13,.092))
        s.box('grey',(x-.84,2.72,4.93),(.29,.58,.12))
        s.box('ink',(x-.84,2.72,4.99),(.15,.41,.08))
        s.box('steel',(x,2.03,4.93),(2.46,.21,1.39))
        if k%3!=1:
            s.box('lamp',(x,1.92,5.38),(1.31,.104,.29))
    for j,x in enumerate([-4.65,0,4.65]):
        if j!=1:
            s.box('grey',(x,-.18,4.54),(4.35,4.34,.84),b=.12)
            s.box('seal',(x,-.29,4.91),(3.85,3.91,.29),b=.1)
            s.box('deck',(x,-.36,5.03),(3.61,3.59,.21),b=.076)
            for i in range(8):
                s.box('steel',(x,-1.88+.39*i,5.129),(3.55,.053,.06))
            s.box('ink',(x,.58,5.175),(3.54,.56,.17))
            for t in range(4):
                s.box('ice' if j==0 else 'warm',(x-.99+t*.69,.59,5.268),(.49,.21,.046))
            s.box('teal',(x,-.76,5.177),(1.38,1.37,.13))
            s.label('0'+str(j+1),(x,-.74,5.26),1.13,.93,m='frost')
        for side in (-1,1):
            px=x+side*1.93
            s.box('ochre',(px,-.31,5.18),(.17,3.61,.35))
            s.box('steel',(px,-.73,5.41),(.29,1.47,.46),b=.05)
            s.box('alert' if j==1 else 'aqua',(px,.45,5.37),(.139,.51,.11))
        s.box('steel',(x,-2.46,5.31),(3.84,.44,2.57),r=(11,0,0))
        for k in range(2):
            s.box('grating',(x+(k-.5)*2.54,-2.23,5.4),(.67,.051,2.47),r=(11,0,0))
    for j,x in enumerate([-6.98,-2.32,2.32,6.98]):
        s.box('hull',(x,-.15,4.73),(.49,4.94,1.54),b=.14)
        s.box('ink',(x,1.14,5.47),(.35,.9,.21))
        for y in (-1.87,-1.52,-1.17):
            s.box('orange',(x,y,5.49),(.4,.23,.23))
    s.box('carbon',(0,3.15,4.99),(6.99,1.17,.29),b=.084)
    s.label('EV SERVICE',(0,3.12,5.177),5.94,.82,m='warm')
    for side in (-1,1):
        for z in (-3,-1,1,3):
            s.box('steel',(7.23*side,.16,z),(.84,4.24,1.91),b=.23)
            s.box('hull',(7.58*side,.16,z),(.41,3.7,1.51))
        for y in (-.61,1.16):
            s.cyl('nickel',(8.04*side,y,-4.35),(8.04*side,y,3.83),.16,8)
            for z in (-4,-1,2,3.6):
                s.box('ink',(7.94*side,y,z),(.85,.48,.13))
        for t in range(3):
            x=side*(4.19+t*.87)
            s.box('grey',(x,3.76,-.54),(.81,1.13,4.16),b=.13)
            s.box('carbon',(x,3.92,1.51),(.63,.52,.18))
            for y in (3.79,3.95,4.11):
                s.box('nickel',(x,y,1.62),(.66,.074,.1))
    s.box('ink',(0,3.45,-1.41),(5.49,.41,4.33))
    for k in range(2):
        x=(k-.5)*2.61
        s.box('hull',(x,3.87,-1.41),(2.52,.79,4.23),b=.14)
        s.box('grey',(x,4.21,-1.41),(2.31,.24,3.68))
        for d in range(4):
            s.box('ink',(x,4.33,-2.61+d*.84),(2.12,.08,.72))
    _pylon(s,-6.49,3.31,-2.14,3.68,.13)
    for x in [-6.94,-3.46,3.46,6.94]:
        s.box('alert',(x,3.54,3.81),(.15,.28,.18))
    # A cabled charging post on the exposed east face of the garage.
    s.box('basalt',(8.71,-2.66,4.49),(2.26,1.12,2.61),b=.17)
    s.box('steel',(8.71,-.42,4.53),(1.19,3.63,1.21),b=.14)
    s.box('hull',(8.71,-.32,4.88),(1.39,3.19,.86),b=.14)
    s.box('ink',(8.71,.27,5.32),(1.21,1.13,.16),b=.063)
    s.box('ice',(8.71,.61,5.41),(.91,.11,.08))
    s.label('HV',(8.71,.13,5.43),.83,.43,m='frost')
    s.box('grey',(8.71,1.48,4.83),(1.62,.29,1.51),b=.12)
    s.box('amber',(8.71,1.43,5.59),(1.22,.11,.14))
    s.pipe('seal',[(8.29,-.45,5.32),(8.29,-.58,5.63),(8.52,-1.42,5.74),
                   (8.94,-1.55,5.72),(9.31,-1.26,5.69),(9.54,.53,5.23),
                   (9.46,.77,4.84),(9.16,.78,4.81)],.093,8)


def _plant(s):
    # Cradle for the local gas storage bank. No external stack exhausts.
    s.box('basalt',(0,-3.04,0),(13.6,1.49,8.9),b=.48)
    s.box('steel',(0,-1.92,0),(13.19,.57,8.26),b=.19)
    for j in range(3):
        x=(j-1)*4.23
        _tank(s,70+j,x,-1.71,1.86,3.18+.59*(j==1),'teal')
        s.box('grey',(x,-1.11,1.71),(3.68,1.39,2.73),b=.11)
        s.box('ink',(x,-.98,3.05),(3.03,.71,.21))
        for k in range(3):
            s.box('steel',(x,-1.22+.24*k,3.21),(2.77,.13,.16))
        for k in [-1,1]:
            s.pipe('nickel' if k==1 else 'gold',[(x+k*.91,1.46,-.26),(x+k*.91,1.46,1.53),
                (x+k*.91,1.24,1.81),(x+k*.91,-.85,1.81)],.21,9)
            s.cyl('orange',(x+k*.91,1.46,.79),(x+k*.91,1.46,1.09),.25,8)
            s.box('ink',(x+k*.91,.29,1.82),(.62,.22,.64))
    for k,y in enumerate((-.82,-.24,.31)):
        s.cyl(['grey','steel','nickel'][k],(-6.33,y,3.61),(6.22,y,3.61),.213,9)
        for x in (-5.8,-3.3,0,3.3,5.8):
            s.cyl('ink',(x-.09,y,3.61),(x+.09,y,3.61),.288,8)
    for x in [-6.23,-4.27,-2.13,0,2.13,4.27,6.23]:
        s.box('steel',(x,-.38,4.01),(.19,2.73,.38))
        s.box('ochre',(x,1.47,4.01),(.087,1.09,.12))
        s.box('amber',(x,2.06,4.01),(.154,.13,.18))
    s.box('grating',(0,.83,3.34),(12.57,.23,1.43))
    for y in [1.28,1.95]:
        s.cyl('ochre',(-6.27,y,4.03),(6.27,y,4.03),.061,6)
    s.box('teal',(0,1.53,4.19),(2.29,1.17,.21))
    s.label('O2',(0,1.52,4.34),1.96,.89,m='frost')


def _pods(s,cols=3,floors=2):
    """Rail-mounted sealed utility modules with latched end covers."""
    w=cols*4.4
    s.box('basalt',(0,-3.4,0),(w+1.63,2.94,14.28),b=.44)
    for j in range(floors):
        y=.44+4.46*j
        s.box('steel',(0,y-2.18,0),(w+.79,.48,13.71))
        for sign in [-1,1]:
            x=sign*(w*.5+.15)
            for k in range(3):
                z=(k-1)*4.31
                s.box('grey',(x,y,z),(.41,4.38,.41))
                s.cyl('hull',(x,y-1.97,z-2.03),(x,y+2.34,z+2.23),.15,5)
                s.cyl('hull',(x,y+2.34,z-2.03),(x,y-1.97,z+2.23),.126,5)
        for i in range(cols):
            x=(i-(cols-1)*.5)*4.4
            kind=(j*2+i+cols)%4
            m=['ochre','orange','teal','ochre'][kind]
            s.cyl('hull',(x,y,-5.94),(x,y,5.17),1.98,16)
            s.cyl('hull',(x,y,5.14),(x,y,6.26),1.98,16,1.33)
            s.cyl('ink',(x,y,6.21),(x,y,6.55),1.39,16)
            s.cyl('steel',(x,y,6.52),(x,y,6.69),1.21,16)
            s.cyl('hull',(x,y,6.66),(x,y,6.84),1.09,16)
            s.cyl('steel',(x,y,6.81),(x,y,6.91),.82,16)
            for p in range(8):
                t=p*pi*.25
                u=x-1.16*sin(t)
                v=y+1.16*cos(t)
                s.box('grey',(u,v,6.86),(.29,.48,.19),(0,0,45*p))
                s.box('ink',(u,v,6.98),(.12,.14,.13))
            if kind in [0,3]:
                s.cyl('ink',(x,y,6.89),(x,y,7),.65,12)
                s.cyl(m,(x,y,6.94),(x,y,7.21),.24,8)
                s.ring('orange',(x,y,7.28),(0,0,1),.51,.073,16,5)
                for d in [0,60,120]:
                    s.box('steel',(x,y,7.27),(.94,.084,.11),(0,0,d))
                s.box('nickel',(x,y,7.31),(.21,.21,.18))
            elif kind==1:
                s.box('ink',(x,y+.11,6.95),(1.41,.89,.22))
                for p in range(4):
                    s.box('grey',(x,y-.16+p*.19,7.14),(1.27,.096,.21))
                s.box('teal',(x,y-.66,6.93),(.64,.51,.33))
            else:
                s.cyl('gold',(x,y,6.89),(x,y,6.99),.74,16)
                for p in [-1,1]:
                    s.box('steel',(x+p*.34,y,7.09),(.17,1.54,.21))
                    s.box('steel',(x,y+p*.32,7.14),(1.56,.17,.19))
            s.box('ink',(x,y+1.71,5.96),(2.01,.47,.44))
            s.box(m,(x-.76,y+1.71,6.21),(.37,.41,.12))
            s.label('CT'+str(10*j+i+31),(x+.21,y+1.71,6.207),1.21,.39,m='frost')
            for z in [-5.34,-1.62,2.82,4.63]:
                s.cyl('grey',(x,y,z-.12),(x,y,z+.12),2.07,16)
            s.box('ink',(x-1.95,y,5.19),(.27,4.19,.66))
            s.box('ochre',(x-1.95,y+1.58,5.43),(.33,.65,.51))
            s.box('amber',(x-1.95,y+1.58,5.73),(.16,.32,.14))
            s.box('grey',(x-1.95,y-.71,6.01),(.33,2.18,1.11))
            s.box('steel',(x,y-1.88,6.01),(4.17,.29,1.14))
            s.box('ink',(x,y-1.96,6.53),(3.65,.18,.21))
            s.box('ice' if j else 'warm',(x,y-1.99,6.67),(1.69,.088,.11))
            s.pipe('nickel',[(x-1.06,y-.75,6.15),(x-1.06,y-.75,7.04),
                      (x-1.3,y-.99,7.04),(x-1.3,y-1.83,7.04),(x-1.3,y-1.83,6.49)],.086,6)
            if j==floors-1:
                s.box('steel',(x,y+2.09,-.36),(2.81,.45,7.31))
                s.box('grey',(x,y+2.54,-.36),(2.53,.63,7.02),b=.17)
                s.box('blue',(x,y+2.87,-.36),(2.33,.14,6.86))
    _pylon(s,1.32,4.46*floors-1.94,-.8,3.81,.11)


def _hab(s,x,z,num,stories,accent='teal',angle=0,width=13.28,detail=True):
    """Hexagonal terraced city blocks tied to a lift core."""
    rng=Random(num)
    g=s.child('Block '+str(num),(x,0,z),(0,angle,0))
    y0=-1.3
    h=stories*3.64
    g.box('basalt',(0,-3.25,0),(width+1.21,4.99,11.3),b=.82)
    g.box('steel',(0,h*.5+y0,-.54),(width-.36,h+.46,9.33),b=1.2)
    for k in range(stories):
        w=width-(1.14 if (k+1)%3==0 else .32)
        y=y0+3.64*k
        g.box('hull',(0,y+.77,0),(w,1.54,10.29),b=.44)
        g.box('visor',(0,y+2.15,0),(w-.65,1.38,9.85),b=.31)
        g.box('grey' if k%3 else accent,(0,y+3.19,0),(w+.24,.98,10.48),b=.26)
        if detail or z>-94:
            g.box('carbon',(0,y+2.81,5.08),(w-.6,.19,.77))
            for sx in (-1,1):
                g.box('ink',(sx*(w*.5-.12),y+2.17,0),(.41,1.61,8.32))
                g.box('ice' if k%3==1 else 'warm',(sx*(w*.5+.04),y+2.38,1.73),
                      (.27,.29,1.86))
        count=int((w-2.76)/(1.54 if detail else 2.86))
        for i in range(count):
            step=(w-2.76)/count
            wx=(i-(count-1)*.5)*step
            if rng.uniform(0,1)>.33:
                g.box(rng.choice(['warm','ice','warm','lamp']),(wx,y+2.31,4.96),
                      (rng.uniform(.54,.81)*step,rng.uniform(.14,.33),.09))
            if detail:
                g.box('steel',(wx+.5*step,y+2.21,4.99),(.14,1.59,.26))
                g.box('grey',(wx+.1*step,y+.89,5.16),(.66,.29,.14))
        if detail:
            for sign in (-1,1):
                g.box('hull',(sign*w*.43,y+2.15,4.86),(.39,2.18,.81))
                g.box('carbon',(sign*w*.43,y+.74,5.1),(.42,.34,.26))
    offset=rng.choice([-1,1])*(width*.5-1.66)
    g.box('ink',(offset,h*.5-.27,2.73),(3.15,h+2.66,6.17),b=.46)
    g.box('grey',(offset,h*.5+.18,4.64),(2.91,h+2.14,2.92),b=.47)
    g.box('hull',(offset,h*.5+.81,5.91),(2.24,h-.43,.61))
    g.box(accent,(offset,h-1.99,6.21),(2.19,3.14,.24))
    g.label(str(num),(offset,h-2,6.38),1.91,1.71,m='frost')
    g.box('ink',(offset,h*.39-.48,6.21),(.48,h*.54,.27))
    g.box('ice',(offset,h*.39-.47,6.37),(.189,h*.49,.09))
    g.box('steel',(-offset*.56,h-1.14,-.79),(width*.43,1.31,6.24),b=.38)
    g.box('grey',(-offset*.56,h-.08,-.79),(width*.41,1.31,5.72),b=.38)
    g.box('gold',(-offset*.56,h+1.07,-.79),(width*.31,1.31,5.21),b=.21)
    for k in range(3):
        g.box('steel',(-offset*.56,h+1.06,-2.61+k*1.72),(width*.33,1.38,.24))
    g.box('alert',(offset,h+1.34,4.72),(.29,.28,.31))
    if detail or stories>4:
        _pylon(g,offset,h+1.16,3.32,rng.uniform(2.29,6.3),.17)
    if detail:
        for sign in (-1,1):
            for k in [0,1]:
                sx=sign*(width*.5+.31)
                g.cyl('nickel',(sx,-1.79,1.71+k*.63),(sx,h-1.34,1.71+k*.63),.219,7)
            for k in range(stories):
                g.box('steel',(sign*width*.5,k*3.64-.79,2),(.96,.23,1.32))


def _array(s,rows=3):
    # Power collectors at grazing incidence. Local surface faces -X and +Y.
    for j in range(rows):
        x=9.66*j
        s.box('basalt',(x,-3.27,0),(4.43,2.96,5.64),b=.29)
        s.cyl('steel',(x,-2.35,0),(x,5.83,0),.47,10)
        s.cyl('ochre',(x,1.04,0),(x,2.36,0),.53,10)
        s.box('grey',(x,5.63,0),(1.14,1.32,2.16))
        s.cyl('steel',(x,5.86,-10.1),(x,5.86,10.1),.23,8)
        g=s.child('PV blade '+str(j),(x,5.86,0),(0,0,66))
        for k in range(8):
            z=(k-3.5)*2.61
            for side in (-1,1):
                g.box('nickel',(side*2.48,.39,z),(4.88,.27,2.53))
                g.box('blue',(side*2.48,.54,z),(4.76,.13,2.42))
                g.box('steel',(side*2.48,.24,z),(.21,.24,2.63))
                g.box('grey',(side*2.48,.14,z),(4.21,.29,.24))


def _lines(s,name,x1,z1,x2,z2):
    """Interconnects between the subsystems, low and shielded."""
    length=hypot(x2-x1,z2-z1)
    g=s.child(name,((x1+x2)*.5,0,(z1+z2)*.5),(0,degrees(atan2(z1-z2,x2-x1)),0))
    for j,m in enumerate(['steel','nickel','gold']):
        y=-1.77+(j==2)*.61
        z=-.37+j*.74 if j!=2 else 0
        g.cyl(m,(-length*.5,y,z),(length*.5,y,z),.337 if j!=2 else .219,9)
    n=max(1,int(length/4))
    for k in range(n):
        x=(k+.5)*length/n-length*.5
        g.box('basalt',(x,-2.93,0),(.68,1.67,1.84))
        g.box('steel',(x,-1.58,0),(.27,1.47,1.71))
        g.box('ochre',(x,-1.01,0),(.41,.31,1.92))
        if k%3==2:
            g.box('amber',(x,-.74,0),(.23,.29,.31))


def _relay(s,x,z,h,r,m):
    g=s.child('Relay '+str(x),(x,0,z))
    _rim(g,'basalt',-6,5.2,1.67*r,1.26*r,12)
    _rim(g,'grey',-1,.74*h+1,r,.83*r,12)
    _rim(g,'ink',h*.72,h*.14,r,.77*r,12)
    _rim(g,'hull',h*.86,h*.08,.86*r,.79*r,12)
    _rim(g,m,h*.94,h*.06,.81*r,.57*r,12)
    _rim(g,'grey',h,r*.25,.58*r,.42*r,12)
    _pylon(g,.31,h+.09*r,0,.29*h,.26)
    for i in range(6):
        a=60*i
        _band(g,'steel',a,r,h*.39,.32,h*.83,.45)
        _band(g,'hull',a,r,h*.63,.62,h*.17,.64)
        _band(g,'amber',a,r,h*.75,.47,.21,.51)
        _band(g,'ice',a+30,.92*r,h*.79,r*.55,.29,.28)
    for i in range(3):
        _rim(g,'ink',h*(.13+.22*i),.37,r*1.08,n=12)


def build(s):
    """The apron begins north of z=-32. Keep the Earth notch near x/(-z)=.12."""
    # Central skyline and the public transfer spine.
    _drum(s.child('04 Mare East',(-21,0,-55.4),(0,13,0)))
    _spire(s.child('East control',(24,0,-51),(0,-19,0)))
    _bridge(s,'Transit 04 to control',-14.5,-54.9,20.72,-51.4,4.65)
    _garage(s.child('Service bays',(-16.45,0,-39.1)))
    _plant(s.child('Oxygen', (15.45,0,-37.56)))
    _arboretum(s.child('Arboretum',(-6.85,0,-80.4)),14.77)
    _lines(s,'Feed from oxygen',14.64,-38.88,22,-50.8)
    _lines(s,'Return manifold',-17.21,-38.8,-21,-54)
    _lines(s,'Local storage',-17.23,-40.83,15,-40.87)
    # East and west service bays, electrical generation and secondary habitats.
    _pods(s.child('Cold store',(-35.82,0,-41.82),(0,14,0)))
    _pods(s.child('Reservoir',(38.81,0,-43.6),(0,-21,0)),2,2)
    _arboretum(s.child('Seed archive',(45.83,0,-63.2)),11.16,False)
    _arboretum(s.child('Hydroponics',(-56.26,0,-42.73)),8.42,False)
    _array(s.child('West power',(-92.56,0,-58.43),(0,-33,0)),4)
    _array(s.child('East power',(60.2,0,-46.62),(0,31,0)),3)
    for j,(x,z,r,h) in enumerate([(-41.3,-53,2.3,5.6),(-36.1,-54.7,2.2,4.26),
                                 (31.31,-62.4,2.36,6.35),(28.66,-68.62,2.7,7.83)]):
        _tank(s,80+j,x,z,r,h,'ochre')
    _hab(s,-52,-61.92,8,4,'teal',15,15)
    _hab(s,-35.35,-67.58,9,3,'orange',20,11.86)
    _hab(s,-32.37,-87.32,11,5,'teal',18,14.29)
    _hab(s,19.63,-79.41,21,3,'ochre',-22,12.22)
    _hab(s,34.86,-88,22,5,'teal',-31,14.73)
    _hab(s,64.24,-68.47,23,4,'orange',-19,15)
    _bridge(s,'Transit 08 to 09',-49.2,-62.4,-33.77,-67.81,6.86,3.15,False)
    _bridge(s,'Transit 09 to 04',-33.74,-66.67,-22.4,-56.62,6.86,3.15,False)
    _bridge(s,'Transit 11 to garden',-31.7,-87.12,-12.03,-81.86,3.19,3.33,False)
    _bridge(s,'Transit 21 to garden',-1.7,-80.42,16.13,-79.21,3.19,3.33,False)
    _bridge(s,'Transit 21 to 22',18.85,-79.99,31.07,-86.89,6.12,3.06,False)
    _bridge(s,'Transit 23 to archive',46.2,-63.18,63.25,-67.07,2.58,3.31,False)
    _lines(s,'West water',-56,-42.12,-33,-45.12)
    _lines(s,'West distribution',-35.14,-42.4,-17.23,-41.51)
    _lines(s,'East water',24.27,-51.32,38.73,-43.51)
    _lines(s,'East distribution',37.34,-43.41,61.08,-46.62)
    _lines(s,'Habitat to garden',-19.49,-56.22,-9.26,-77.12)
    # Far district. Roofs step down into an unobstructed Earthrise.
    for x,z,h,r,m in [
        (-109,-64,18,3,'teal'),(-81,-88,23,4.18,'orange'),
        (-62,-81,16.2,3.2,'teal'),(-55.8,-83.5,19,2.85,'orange'),
        (-22.8,-108.21,19.7,4.11,'teal'),(-15.22,-110,14.6,2.37,'ochre'),
        (32.4,-116.3,25.13,3.67,'orange'),(40.75,-120.4,20.5,3.29,'teal'),
        (71.02,-88.22,18,3.4,'orange'),(78.92,-90.78,27.58,3.47,'teal'),
        (91,-66,21.87,4.43,'orange'),(115,-94,28.83,4.22,'teal')]:
        _relay(s,x,z,h,r,m)
    for j,(x,z,h) in enumerate([
        (-122,-47,5),(-106,-84,4),(-119,-118,4),(-93,-112,6),
        (-74,-108,4),(-66,-127,7),(-51,-113,6),(-47,-132,6),
        (-30,-126,4),(-2,-123,3),(15,-127,2),(54,-117,5),
        (58,-94,4),(73,-123,7),(92,-103,5),(111,-60,4),(118,-126,6)]):
        _hab(s,x,z,30+j,h,['teal','orange','ochre'][j%3],
             [0,23,-14,8][j%4],14+(j%2),False)
    _arboretum(s.child('Research greenhouse',(-49.34,0,-96.52)),8.54,False)
    _arboretum(s.child('Sleeper greenhouse',(96.33,0,-41.99)),8.32,False)
    for i in range(4):
        _tank(s,90+i,-7+i*6,-103.19,2.34,6.73+.75*i,'teal',False)
    for i in range(3):
        _tank(s,95+i,50.39+i*6,-80.83,2.47,8.13+i*1.56,'orange',False)
