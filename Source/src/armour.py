"""Exterior pressure vessel cladding, raised service panels and thermal control loops.
This is an assembly recipe for blender_author.BPart. The exterior is not a walkway.
Axes X east, Y up, Z south. Dimensions in metres.
"""
from math import sin,cos,pi

def collar(s,x,y,z,length,axis='x'):
    a=(x-length/2,y,z) if axis=='x' else (x,y,z-length/2)
    b=(x+length/2,y,z) if axis=='x' else (x,y,z+length/2)
    s.cyl('steel',a,b,.144,n=8)

def gauge(s,x,y,z,r):
    s.cyl('ink',(x,y-.07,z),(x,y+.065,z),r,16)
    s.cyl('steel',(x,y+.048,z),(x,y+.156,z),r*.84,16)
    s.cyl('hull',(x,y+.138,z),(x,y+.191,z),r*.68,16)
    for k in range(6):
        a=pi*k/3
        s.box('ink',(x+.775*r*cos(a),y+.167,z+.775*r*sin(a)),(.084,.058,.084))

def skin(s,blocks,depth,top=0.):
    # Raised removable shields with a deep, continuous shadow gap underneath.
    for j in range(blocks):
        x=(j-(blocks-1)/2)*2.94
        s.box('hull' if j%5!=1 else 'frost',(x,top+.075,0),(2.918,.22,depth),b=.07)
        s.box('grey',(x,top+.19,0),(2.804,.038,.25))
        s.box('teal' if j in (0,blocks-1) else 'steel',(x,top+.215,0),(1.26,.016,.108))
        for side in (-1,1):
            s.box('grey',(x,top+.11,side*(depth*.5+.22)),(2.92,.14,.72),(side*28,0,0),b=.04)
            s.box('ink',(x,top+.186,side*(depth*.5-.58)),(.844,.025,.149))
            s.box('ochre',(x,top+.204,side*(depth*.5-.58)),(.622,.026,.083))
    for sign in (-1,1):
        z=sign*(depth*.5+.095)
        s.cyl('steel',(-blocks*1.47,top+.344,z),(blocks*1.47,top+.344,z),.134,10)
        s.cyl('grey',(-blocks*1.47,top+.317,z-.238*sign),(blocks*1.47,top+.317,z-.238*sign),.075,8)
        for j in range(blocks+1):
            x=(j-blocks*.5)*2.916
            s.box('ink',(x,top+.30,z-.109*sign),(.17,.325,.508),b=.038)
            s.box('hull',(x,top+.495,z-.109*sign),(.17,.077,.50))
            if j%3==0:s.box('ochre',(x,top+.54,z-.109*sign),(.10,.017,.38))

def sinks(s):
    # Two heat rejection panels, tied to the return manifold by curved headers.
    s.box('carbon',(0,.025,0),(5.26,.18,2.09),b=.041)
    for k in (-1,1):
        x=1.29*k
        s.box('steel',(x,.144,0),(2.524,.095,2.023),b=.031)
        s.box('blue',(x,.197,0),(2.448,.048,1.950))
        for i in range(10):
            xx=x+(i-4.5)*.241
            s.box('ink',(xx,.231,0),(.044,.039,1.92))
        for j in (-1,1):
            s.cyl('steel',(x-1.27,.284,j*.985),(x+1.27,.284,j*.985),.056,8)
    for k in (-1,1):
        s.pipe('ochre',[(k*2.23,.236,.97),(k*2.53,.263,1.14),(k*2.64,.263,1.42),(k*2.64,.142,2.312)],.075,8)

def gallery(s):
    skin(s.child('Gallery | shield blankets',(0,4.71,0)),12,8.72)
    for x in (-11.5,0.,11.5):
        sinks(s.child('Radiator banks',(x,4.943,2.17)))
        gauge(s,x,4.933,-1.977,1.06)
    for sign in (-1,1):
        a=s.child('Gallery | aft return',(sign*10.45,0,5.121))
        for i in range(5):
            x=(i-2)*2.862
            a.box('hull',(x,2.122,.062),(2.831,4.119,.29),b=.107)
            a.box('grey',(x,.528,.214),(2.718,.781,.173),b=.054)
            a.box('ink',(x,3.585,.191),(2.76,.515,.126))
            a.box('teal',(x,3.636,.262),(2.626,.193,.027))
            a.box('lamp',(x,3.546,.347),(1.138,.073,.109))
            a.box('steel',(x,3.723,.381),(1.342,.258,.387),b=.056)
            if i==2:
                a.box('ink',(x,2.041,.239),(2.39,1.795,.188),b=.074)
                a.label('T1',(x,2.165,.337),1.32,.813,m='frost')
                a.label('OBSERVATORY',(x,1.512,.337),1.836,.145,m='ice')
            else:
                a.box('grey',(x,2.175,.228),(1.697,1.321,.133),b=.033)
                a.box('carbon',(x,2.155,.309),(1.439,1.087,.078))
                for j in range(4):
                    a.box('steel',(x,1.796+.227*j,.367),(1.346,.092,.143),(-21,0,0))
        for j in (0,1):
            z=.584+.253*j
            a.cyl('steel' if j==1 else 'grey',(-7.26,.464,z),(7.26,.464,z),.113,10)
            for x in (-6.677,-3.77,0.,3.77,6.677):
                collar(a,x,.464,z,.099)
        for x in (-6.672,-3.77,0.,3.77,6.672):
            a.box('ink',(x,.226,.529),(.19,.276,.77))
        for x in (-7.31,7.31):
            a.box('ink',(x,1.81,.013),(.221,5.39,.528),b=.055)
        side=s.child('Gallery | side cap',(sign*17.94,0,0),(0,90*sign,0))
        for z in (-1,1):
            x=3.452*z
            side.box('carbon',(x,3.957,.238),(2.964,.539,.319),b=.042)
            if sign>0:
                side.box('hull',(x,1.887,.261),(2.754,3.636,.242),b=.081)
                side.box('grey',(x,.468,.407),(2.69,.854,.158))
                side.box('teal',(x,2.819,.392),(2.676,.628,.113))
                side.label('02' if z<0 else 'T1',(x,1.878,.398),1.563,.973,m='ink')
                side.label('PRESSURE   HULL',(x,2.824,.454),2.411,.233,m='frost')
            side.box('grey',(z*4.851,2.094,.283),(.372,4.362,.443),b=.074)
        side.box('steel',(0,4.46,.249),(10.319,.594,.599),b=.088)
        side.box('ochre',(0,4.436,.558),(9.91,.193,.027))
    for x in (-17.6,-14.65,-8.78,-2.97,2.97,8.78,14.65,17.6):
        s.box('grey',(x,2.13,-5.021),(.209,4.19,.165),b=.033)
        s.box('teal',(x,3.914,-5.062),(.474,.541,.318),b=.036)
        for z in (-4.143,4.143):
            s.box('carbon',(x,-1.292,z),(1.63,2.12,.724),b=.067)
            s.box('steel',(x,-2.407,z),(2.28,.53,1.54),b=.04)
            s.box('grey',(x,-1.62,z*1.066),(1.384,1.118,.233),b=.063)
            s.box('ochre',(x,-1.603,z*1.092),(.894,.122,.063))
    for x in (-12.,-6.,0.,6.,12.):
        s.box('grey',(x,-.152,-5.014),(5.908,.749,.397),b=.042)
        s.box('ice',(x,-.158,-5.222),(3.25,.052,.053))

def quarters(s):
    skin(s.child('Hab | shield blanket',(0,4.188,16)),4,8.73)
    for j in (-1,1):
        sinks(s.child('Thermal return',(j*2.845,4.434,18.352)))
        gauge(s,j*2.82,4.438,13.581,.947)
        # Deliberately leave the three actual window apertures clear.
        a=s.child('Hab outside',(6.32*j,0,16),(0,j*90,0))
        for i in range(5):
            x=(i-2)*1.961
            a.box('hull',(x,.466,.085),(1.933,.865,.19),b=.044)
            a.box('hull',(x,3.181,.085),(1.933,.814,.19),b=.044)
            a.box('orange',(x,3.141,.19),(1.89,.303,.066))
            a.box('steel',(x,3.641,.219),(1.98,.129,.42))
        a.cyl('grey',(-4.979,.461,.328),(4.979,.461,.328),.138,8)
        a.cyl('steel',(-4.979,.164,.328),(4.979,.164,.328),.103,8)
        for x in (-4.735,-1.38,1.38,4.735):
            a.box('ink',(x,1.924,.201),(.22,3.97,.37),b=.041)
            a.box('grey',(x,.313,.4),(.226,.832,.256))
        # Endcaps outside the through-going access tunnel.
        for side in (-1,1):
            g=s.child('HAB | exposed end',(j*4.572,0,16+side*5.045),(0,0 if side>0 else 180,0))
            if side>0 and j>0:continue
            g.box('grey',(0,1.785,.111),(3.364,3.798,.266),b=.084)
            g.box('hull',(0,1.834,.282),(3.116,3.61,.189),b=.048)
            g.box('teal',(0,2.798,.397),(2.953,.842,.073))
            g.label('HAB    03',(0,2.796,.442),2.541,.443,m='frost')
            for i in range(4):
                g.box('steel',(0,.552+i*.366,.439),(2.734,.274,.222),b=.043)
    for code,z in [('T1',8.),('E2',24.)]:
        q=s.child(code+' | external jacket',(0.,0.,z))
        for k in (-2.45,-1.475,-.5,.5,1.475,2.45):
            q.box('hull',(0,3.636,k),(5.329,.212,.934),b=.047)
            for side in (-1,1):
                if side>0 and code=='E2':continue
                q.box('hull',(side*2.696,1.694,k),(.195,3.747,.934),b=.054)
                q.box('teal',(side*2.814,1.436,k),(.08,.461,.889))
                q.box('grey',(side*2.598,3.516,k),(.759,.18,.947),(0,0,-side*37),b=.054)
        for sign in (-1,1):
            x=sign*1.063
            q.cyl('steel',(x,3.906,-3.112),(x,3.906,3.112),.124,8)
            for k in (-2.75,0.,2.75):
                q.box('ink',(x,3.866,k),(.405,.336,.176),b=.023)
            q.box('ochre',(x,4.047,0),(.188,.052,.187))
        if code=='E2':
            q.box('grey',(4.083,3.499,0),(2.921,.418,5.867),b=.079)
            q.box('hull',(5.525,1.672,0),(.319,3.644,5.84),b=.064)
            q.box('ink',(5.732,1.853,0),(.185,1.648,4.139),b=.047)
            q.label('SAMPLE  /  E2',(5.831,1.962,0),3.577,.381,(0,90,0),'ice')
            q.label('SEALED  TRANSFER',(5.831,1.536,0),3.375,.192,(0,90,0),'ochre')

def build(s):
    gallery(s.child('Exterior | observatory'))
    quarters(s.child('Exterior | habitation'))
