"""Horizon Array / Metropolitan Lunar Survey. Walkable pressure shells."""
from math import sin,cos,pi
from fabricate import *

def panel(s,m,p,size,r=None,b=0,name='Bulkhead'):
    s.box(m,p,size,r,b)
    s.solid(name,p,size,r)

def arc(s,m,p,a,b,rad,tube,n=16):
    x,y,z=p
    s.pipe(m,[(x+rad*cos(t),y,z+rad*sin(t)) for t in np.linspace(a,b,n+1)],tube)

def strip(s,m,x1,z1,x2,z2,w,y=.007):
    d=np.array([x2-x1,z2-z1]); q=unit(d[::-1])*[1,-1]*w*.5
    a=np.array([x1,z1]);b=np.array([x2,z2])
    s.mesh(m,[(x,y,z) for x,z in [a-q,b-q,b+q,a+q]],[(0,1,2),(0,2,3)])

def hatch(s,x,y,z,w=3,h=2.65,t=.28):
    for j in (-1,1):
        s.box('ink',(x+j*(w/2+.23),y+h/2,z),(.46,h,t+.16),b=.036)
        s.box('hull',(x+j*(w/2+.27),y+h/2,z),(.26,h,t+.22),b=.04)
        s.box('ochre',(x+j*(w/2+.09),y+h*.47,z),(.07,h*.93,t+.223),b=.015)
        for k in (-1,1):
            s.box('carbon',(x+j*(w/2+.27),y+1.37,z+k*(t/2+.14)),(.155,.62,.09),b=.03)
            s.box('aqua',(x+j*(w/2+.27),y+1.44,z+k*(t/2+.191)),(.033,.31,.02))
        for q in [.29,2.19]:
            s.box('grey',(x+j*(w/2+.266),y+q,z),(.336,.173,t+.291),b=.017)
    s.box('seal',(x,y+h+.16,z),(w+.92,.32,t+.14),b=.04)
    s.box('hull',(x,y+h+.21,z),(w+.72,.24,t+.22),b=.03)
    s.box('lamp',(x,y+h+.035,z),(w-.65,.05,t+.159))
    s.box('steel',(x,y+.004,z),(w,.008,t+.41))
    for j in (-1,1):s.box('ochre',(x,y+.009,z+j*(t/2+.08)),(w,.005,.046))

def wall_exit(s,z,half,h,front,legend,sign_light=None):
    for j in (-1,1):
        panel(s,'grey',(j*(half+1.5)/2,h/2,z),(half-1.5,h,.28))
    panel(s,'ink',(0,(h+2.65)/2,z),(3,h-2.65,.28))
    hatch(s,0,0,z)
    facing=(0,180 if front<0 else 0,0)
    if sign_light is None:
        s.label(legend,(0,2.851,z+.253*front),2.79,.209,facing,'ink')
    else:
        sign=s.child('Lintel '+legend.split()[0],(0,2.851,z+.251*front),facing)
        sign.box('ink',(0,0,.011),(3.084,.221,.031),b=.007)
        _letterpress(sign,legend,(0,0,.029),2.671,.161,sign_light,resolution=3)

def freight_port(g):
    # Inside the sample airlock, glass is 80 mm west of the bay.
    g.solid('Freight window',(0,1.71,.228),(6.,3.42,.43))
    g.box('glass',(0,1.726,.082),(4.482,2.22,.031))
    for j in (-1,1):
        g.box('ink',(j*2.585,1.66,.056),(.83,3.39,.227),b=.033)
        g.box('grey',(j*2.412,1.66,.144),(.371,3.39,.222),b=.038)
        g.box('ochre',(j*2.205,1.734,.227),(.072,2.17,.093),b=.013)
        g.box('steel',(j*2.68,1.729,.245),(.17,2.04,.167),b=.032)
        for y in (.77,1.09,2.35,2.67):
            g.cyl('nickel',(j*2.694,y,.308),(j*2.694,y,.349),.043,6)
    for y,h in ((.309,.74),(3.086,.632)):
        g.box('grey',(0,y,.074),(4.41,h,.26),b=.032)
        g.box('seal',(0,y,.212),(4.32,h*.88,.082),b=.02)
        g.box('steel',(0,y,.249),(4.21,h*.76,.093),b=.017)
    g.box('ink',(0,3.021,.315),(3.43,.319,.042))
    g.label('S A M P L E   T R A N S F E R    /    0 2',(0,3.017,.34),3.28,.184,m='ice')
    g.box('ochre',(0,.59,.303),(4.412,.052,.167))
    g.box('warm',(0,2.814,.274),(4.383,.048,.124))
    g.cyl('nickel',(-2.49,.703,.399),(2.49,.703,.399),.039)
    for x in (-2.39,-1.2,0,1.2,2.39):
        g.cyl('ink',(x,.488,.144),(x,.709,.404),.047)
    g.label('PRESSURE BOUNDARY     /     AUTOMATIC CYCLING',(0,.322,.301),3.73,.126,m='frost')


def lock(s,z,code):
    # Open central transit lane, moving actuator and indicators run in the service recess.
    def zc(v):return z+v
    s.box('ink',(0,-.205,z),(5.3,.36,6))
    s.solid('Transit floor',(0,-.18,z),(5.3,.36,6))
    panel(s,'grey',(0,3.41,z),(5.3,.32,6),name='Transit shell')
    for j in (-1,1):
        p=s.child('Service '+str(j),(2.54*j,0,z),(0,90 if j==-1 else -90,0))
        if j==1 and code=='E2':
            freight_port(p)
            continue
        panel(p,'seal',(0,1.62,0),(6,3.48,.19))
        for i in range(4):
            x=i*1.5-2.25
            p.box('hull',(x,1.66,.16),(1.456,3.22,.13),b=.047)
            p.box('grey',(x,.348,.267),(1.464,.59,.13),b=.033)
            p.box('ink',(x,2.99,.32),(1.48,.22,.33),b=.042)
            p.box('warm',(x,2.897,.503),(1.24,.039,.08))
            p.box('ochre',(x,2.72,.245),(1.431,.071,.04))
        for y in (.118,.721,2.46):p.cyl('nickel',(-2.932,y,.343),(2.932,y,.343),.043)
        for i in range(7):
            p.cyl('ink',(i-3,.721,.15),(i-3,.721,.343),.055)
        p.box('carbon',(0,1.604,.256),(2.609,1.401,.17),b=.042)
        p.label('S E A L   /   '+code,(0,2.136,.35),1.8,.159,m='warm')
        p.box('grey',(0,1.54,.351),(2.33,.72,.036),b=.018)
        p.box('ink',(0,1.54,.377),(2.28,.67,.025))
        for i in range(28):
            p.box('teal' if i>22 else 'aqua',(-1.064+.078*i,1.652,.403),(.059,.206,.03))
        marker=p.child('Flow '+code+' '+str(j),(-1.066,1.36,.414))
        marker.box('amber',(0,0,0),(.092,.092,.017),r=(0,0,45))
        marker.animate('z',[(0,0),(5.4,2.13*j),(6,2.13*j),(11.4,0),(12,0)])
        p.label('O2  20.9    CO2  412    T  21.4',(0,1.042,.35),2.09,.13,m='ice')
        p.solid('Service rail',(0,1.43,.35),(6,2.9,.34))
    for i in range(8):
        s.box('grating',(0,-.029,z+(i-3.5)*.75),(4.41,.059,.732),b=.017)
    for x in [-1.46,1.46]:
        s.box('ochre',(x,.005,z),(.113,.007,5.6))
        s.box('aqua',(x*.88,.005,z),(.022,.008,5.6))
    for i in (-2.46,-1.22,0,1.22,2.46):
        s.box('grey',(0,3.17,zc(i)),(4.56,.21,.159),b=.021)
        s.box('lamp',(0,3.061,zc(i)),(2.39,.028,.113))
    for i in (-1.4,1.4):s.light((0,2.74,zc(i)),'#f0f8ff',6,5)
    for k in (-1,1):wall_exit(s,z+k*2.91,2.649,3.6,k,'HAB 03' if (z<15 and k<0 or z>15 and k>0) else ('OBSERVATORY' if z<15 else 'EVA   /   SOUTH'))

def _letterpress(panel, text, centre, width, height, finish, *, depth=.0, tracking=1., resolution=3):
    """Form Blender Bfont faces in panel coordinates. Local +Z faces the reader."""
    # The lightweight preflight path can still inspect the transit graph
    # with Python alone. The authoritative .blend uses native text outlines.
    try:
        import bpy
    except ModuleNotFoundError:
        panel.label(text, centre, width, height, m=finish)
        return
    font=bpy.data.curves.new('Concourse master type', 'FONT')
    font.body=text
    font.align_x='CENTER'
    font.align_y='CENTER'
    font.space_character=tracking
    font.resolution_u=resolution
    font.fill_mode='FRONT'
    font.extrude=depth*.5
    # No staging objects are linked into the scene. Transfer the evaluated
    # curves to the same editable BMesh assembly as the surrounding cabin.
    letters=bpy.data.objects.new('Concourse master type', font)
    try:
        mesh=letters.to_mesh()
        mesh.calc_loop_triangles()
        v=np.array([tuple(a.co) for a in mesh.vertices],float)
        faces=np.array([tuple(f.vertices) for f in mesh.loop_triangles],np.int32)
        lo=v.min(0); hi=v.max(0)
        v[:,:2]=(v[:,:2]-(lo[:2]+hi[:2])*.5)*[width,height]/(hi-lo)[:2]
        v[:,2]-=lo[2]
        v+=centre
        a,b,c=v[faces].transpose(1,0,2)
        normal=np.cross(b-a,c-a)
        front=normal[:,2]>1.e-10
        # A non-emissive return edge gives the raised lettering visible depth.
        for m,mask in ((finish,front),('steel',~front)):
            subset=faces[mask]
            if len(subset):
                ids, remap=np.unique(subset.ravel(), return_inverse=True)
                panel.mesh(m,v[ids],remap.reshape(-1,3))
    finally:
        letters.to_mesh_clear()
        bpy.data.objects.remove(letters)
        bpy.data.curves.remove(font)


def _concourse_identity(p, wing):
    # The truss ends at local +0.1815 m. The dark enamel crosses its front,
    # while the base nests into the original wall. No change to walk bounds.
    plate=p.child('Identity '+wing,(0,2.244,0))
    plate.box('steel',(0,0,.155),(8.158,1.101,.125),b=.037)
    plate.box('ink',(0,0,.214),(8.031,.994,.033),b=.011)
    _letterpress(plate,'TERMINATOR',(-.797,.133,.231),5.417,.447,'lamp',
                 depth=.018,tracking=1.24)
    _letterpress(plate,'METROPOLITAN LUNAR SURVEY',(-.797,-.273,.233),
                 5.414,.175,'ice',tracking=1.16)
    plate.box('amber',(2.26,0,.239),(.072,.817,.023),(0,0,-18),b=.006)
    _letterpress(plate,'03',(3.107,0,.231),1.091,.713,'amber',depth=.018,resolution=4)
    for end in (-1,1):
        x=3.891*end
        plate.box('teal',(x,0,.232),(.046,.509,.008))
        for top in (-1,1):
            plate.cyl('nickel',(x,.393*top,.229),(x,.393*top,.247),.032,6)


def gallery(s):
    s.box('ink',(0,-.312,0),(36,.57,10))
    s.solid('Observatory floor',(0,-.29,0),(36,.58,10))
    panel(s,'ink',(0,4.475,0),(36,.45,10),name='Observatory overhead')
    wall_exit(s,4.86,18,4.27,-1,'HAB 03   /   TRANSIT','warm')
    for sign in (-1,1):
        e=s.child('View '+str(sign),(sign*17.9,0,0),(0,-90*sign,0))
        if sign==1:
            wall_exit(e,0,5,4.25,1,'EVA 02   /   EAST WALK','ice')
            e.label('OBSERVATORY',(0,2.851,-.253),2.72,.209,(0,180,0),'ink')
            for side in (-1,1):
                e.box('hull',(3.327*side,1.85,.201),(2.428,3.691,.15),b=.04)
                e.box('ink',(3.327*side,1.739,.299),(1.944,1.431,.106),b=.049)
                e.box('ochre',(3.327*side,2.301,.359),(1.858,.129,.021))
                e.label('02',(3.327*side,1.738,.359),1.221,.819,m='ice')
                e.label('OUTER   /   WALK',(3.327*side,1.221,.359),1.773,.154,m='warm')
            continue
        panel(e,'glass',(0,2.24,0),(9.96,3.42,.15),name='Port glass')
        panel(e,'hull',(0,.324,.06),(10,.65,.26))
        panel(e,'grey',(0,4.02,.06),(10,.48,.26))
        for i in (-4.72,0,4.63):e.box('ink',(i,2.065,.2),(.196,4.13,.31),b=.039)
        e.cyl('nickel',(-4.68,.92,.458),(4.68,.92,.458),.038)
        e.solid('Port rail',(0,.49,.348),(9.8,.98,.237))
    panel(s,'glass',(0,2.116,-4.865),(35.75,3.32,.10),name='Panorama glass')
    panel(s,'carbon',(0,.286,-4.793),(36,.58,.487),b=.051)
    panel(s,'grey',(0,3.986,-4.773),(36,.57,.467),b=.055)
    s.box('steel',(0,.615,-4.54),(35.91,.078,.63),b=.025)
    s.box('aqua',(0,.351,-4.532),(35.9,.045,.062))
    s.solid('Sill',(0,.35,-4.349),(35.8,.7,.35))
    for x in [-17.6,-14.65,-8.78,-2.97,2.97,8.78,14.65,17.6]:
        v=s.child('Truss '+str(x),(x,0,-4.77))
        v.box('ink',(0,2.125,.025),(.204,4.25,.366),b=.041)
        v.box('grey',(0,2.125,.207),(.12,4.25,.047),b=.013)
        for y in (.42,3.63):
            v.box('nickel',(0,y,.159),(.26,.288,.449),b=.018)
            v.box('ochre',(0,y,.387),(.24,.113,.015))
        v.box('hull',(0,3.92,.47),(.251,1.121,.21),(45,0,0),b=.021)
        v.box('ink',(0,4.11,4.88),(.309,.419,9.16),b=.041)
        v.box('grey',(0,2.07,9.361),(.309,4.14,.307),b=.038)
        v.box('hull',(0,3.58,8.965),(.254,1.36,.22),(-45,0,0),b=.042)
        for i in (-1,1):
            v.box('ochre',(0,1.21+i*.32,9.186),(.227,.158,.091),b=.008)
        s.box('ink',(x,-1.3,0),(1.23,2.18,7.96))
    for i in range(24):
        x=i*1.5-17.25
        for j in range(5):
            z=j*2-4
            s.box('deck' if abs(z)<4 else 'grating',(x,-.022,z),(1.477,.045,1.983),b=.013)
            s.box('grey' if j!=2 else 'seal',(x,4.18,z),(1.465,.147,1.948),b=.039)
        for j in (-1,1):
            s.box('seal',(x,4.045,j*2.75),(1.498,.145,.644),b=.02)
            s.box('lamp',(x,3.968,j*2.75),(1.253,.025,.246),b=.008)
            s.box('steel',(x,.004,j*2.44),(1.488,.008,.144))
            s.box('ochre',(x,.009,j*2.44),(1.431,.002,.058))
        for x1 in [x-.32,x+.32]:
            s.box('carbon',(x1,4.055,0),(.093,.094,1.923))
    for z in [-1.14,1.14]:
        for i in (-1,1):
            s.box('ice',(i*9.76,.004,z),(14.44,.006,.021))
            s.box('teal',(i*9.76,.004,z*1.07),(14.44,.006,.084))
    for x in (-1.243,1.243):
        s.box('ochre',(x,.005,3.42),(.076,.006,2.732))
    for x in (-15,-9,-3,3,9,15):
        for z in (-2.36,2.36):
            s.light((x,3.61,z),'#d5ecff' if z<0 else '#ffebd3',11,6.9)
    for j in (-1,1):
        sign=j
        p=s.child('Concourse '+str(j),(j*9,0,4.619),(0,180,0))
        for i in range(8):
            x=(i-3.5)*1.66
            p.box('hull',(x,1.94,0),(1.627,3.89,.256),b=.051)
            p.box('ink',(x,.375,.152),(1.635,.67,.13),b=.025)
            p.box('teal',(x,3.24,.138),(1.643,.309,.04))
            p.box('grey',(x,3.63,.216),(1.632,.35,.342),b=.046)
            p.box('warm',(x,3.45,.324),(1.492,.036,.083))
        p.box('ink',(0,1.05,.245),(4.10,.66,.25),b=.037)
        p.solid('Orientation panel',(0,1.05,.332),(4.93,1.106,.475))
        p.solid('Concourse wall',(0,1.92,.073),(13.36,3.84,.31))
        _concourse_identity(p,'East' if j>0 else 'West')
        for u in (-4.91,4.91):
            p.box('ink',(u,.326,.661),(2.84,.56,.869),b=.073)
            p.box('teal',(u,.758,.374),(2.74,.893,.258),(-9,0,0),b=.085)
            p.box('ochre',(u,.465,.782),(2.78,.165,.757),b=.067)
            p.solid('Bench',(u,.547,.725),(2.89,1.094,1.06))
        p.light((0,2.9,1.77),'#fff4dc',8,4.39)

def eva(s):
    s.box('steel',(0,-.333,32),(27,.596,10))
    s.solid('South EVA floor',(0,-.298,32),(27,.596,10))
    for i in range(18):
        x=(i-8.5)*1.5
        s.box('grating',(x,-.053,32),(1.48,.107,9.94),b=.023)
        s.box('carbon',(x,-1.7,32),(.473,2.67,8))
    def rail(g,w):
        g.solid('Edge protection',(0,1.91,0),(w,3.82,.219))
        for x in np.linspace(-w/2,w/2,int(w/2)+1):
            g.box('steel',(x,.572,0),(.09,1.142,.103))
            g.box('amber',(x,1.16,0),(.118,.052,.121))
        for y in (.47,1.104):g.cyl('ochre',(-w/2,y,0),(w/2,y,0),.042)
        g.box('ink',(0,.107,0),(w,.218,.172))
    rail(s.child('South',(0,0,36.83)),26.71)
    for j in (-1,1):
        for v in (-1,1):
            rail(s.child('Side '+str(j)+' '+str(v),(13.34*j,0,32+v*3.3175),(0,90,0)),3.035)
        rail(s.child('Rear '+str(j),(7.92*j,0,27.15)),10.81)
    for x in (-1.65,1.65):s.box('ochre',(x,.004,31.757),(.136,.008,9.366))

def build(s):
    gallery(s.child('Far sight'))
    lock(s.child('Transit'),8,'T1')
    lock(s.child('EVA'),24,'E2')
    eva(s.child('Apron'))
    s.box('hull',(0,3.91,16),(12.99,.51,10.009),b=.14)
    s.box('carbon',(0,-.409,16),(12.92,.471,10.011))
    for z in (8,16,24):
        s.box('grey',(0,-1.58,z),(4.76,2.61,5.17))
    for x in (-5.3,5.3):s.box('grey',(x,-1.58,16),(1.34,2.61,8.86))
