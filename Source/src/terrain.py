"""Terminator City • impact basin and regolith apron.

All coordinates in metres, +Y up. The distant landscape uses the same continuous
surface as the graded pad. Stratified points, local crater rings and surveyed
hard edges feed one Delaunay triangulation. No overlapping terrain skirts.

Run python terrain.py to audit the geometry without opening Unity.
"""
from math import cos, sin, pi, radians
from collections import defaultdict
import numpy as np
from scipy.spatial import Delaunay, ConvexHull, cKDTree

DATUM = -2.6
RADIUS = 844.
TRIANGLE_LIMIT = 184500
# centre x,z, half width, half depth, clear margin
PADS = ((0., -14., 31., 2.9, .115), (0., 10., 20., 17., .2),
        (0.,32.5,15.,5.5,.2),
        (-5.5,51.5,15.5,3.5,.14),  # South geology walk, x -21..10, z 48..55
        (-17.5,39.,2.5,9.,.12))    # ramp undercroft, x -20..-15, z 30..48
EAST_FOOTINGS = (35.,2.5,3.,31.5)


def _smooth(a, b, x):
    u = np.clip((x-a)/(b-a), 0., 1.)
    return u*u*(3.-2.*u)


def _unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.e-12)


def _clearance(x, z):
    return np.minimum.reduce([np.maximum(abs(x-a)-w, abs(z-b)-h)-gap
                              for a, b, w, h, gap in PADS])


# A fixed, wrapped lattice gives repeatable noise even when the tessellation changes.
_lattice = np.random.default_rng(197212).uniform(-1., 1., (1024, 1024))


def _noise(x, z, wavelength, seed):
    co, si = cos(seed*2.4), sin(seed*2.4)
    u = (x*co + z*si)/wavelength + seed*173.3
    v = (z*co - x*si)/wavelength - seed*68.2
    i, j = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    a, b = u-i, v-j
    a, b = a*a*(3.-2.*a), b*b*(3.-2.*b)
    p, q = i & 1023, j & 1023
    r, t = (i+1) & 1023, (j+1) & 1023
    return ((1-b)*((1-a)*_lattice[p,q]+a*_lattice[r,q]) +
            b*((1-a)*_lattice[p,t]+a*_lattice[r,t]))


def _impacts(rng):
    # x, z, radius, surviving depth, rim height. Several generations of impacts
    # overlap on the apron. The large, old depressions have mostly filled in.
    impacts = [(-2.8,-24.45,4.09,.293,.178), (-6.25,-22.8,1.13,.242,.122),
               (1.45,-22.3,.795,.212,.11), (4.1,-19.96,1.76,.302,.137),
               (7.9,-27.8,2.44,.285,.139), (-12.2,-28.13,3.31,.310,.137),
               (-13.26,-18.83,.85,.215,.128), (10.3,-21.45,.57,.182,.073),
               (-2.3,-9.08,.95,.251,.119), (2.16,-9.6,.51,.164,.072),
               (9.5,-8.95,.97,.235,.113), (-7.3,-8.75,.45,.157,.068),
               (-10.4,-10.,.63,.214,.064), (1.3,-27.,.6,.126,.061)]
    # The EVA deck faces a younger crater with a partially broken rim.
    impacts += [(0.,70.6,10.91,3.81,1.59),(-17.2,60.7,3.44,.326,.182),
                (6.24,46.25,1.84,.342,.237),(-8.3,57.65,.94,.225,.105),
                (1.82,41.8,.82,.229,.094),(.27,41.6,.39,.141,.064),
                (13.5,57.41,2.91,.313,.183),(-11.5,44.56,1.42,.281,.141),
                (-14.1,41.31,.91,.244,.127),(-3.2,56.95,.73,.203,.114),
                (24.44,2.7,2.61,.302,.225),(-27.34,-2.45,4.14,.34,.215),
                (-23.51,6.79,1.47,.324,.113),(30.58,6.34,1.23,.31,.142)]
    for n in range(64):
        x = rng.uniform(-22,22)
        z = rng.uniform(-32,-18.05) if n < 45 else rng.uniform(-10.55,-7.45)
        radius = rng.uniform(.11,.65)**1.23
        if _clearance(x,z) < radius*1.3:
            continue
        impacts.append((x,z,radius, radius*rng.uniform(.14,.38),radius*rng.uniform(.06,.145)))
    # Low, fresh secondaries just beyond the walking strip.
    impacts += [(-13.33,56.61,.41,.119,.057),(-13.98,56.45,.31,.104,.052),
                (-6.71,56.91,.72,.219,.092),(.79,56.58,.39,.126,.051),
                (4.46,57.49,1.02,.273,.129),(6.35,58.14,.57,.192,.076),
                (8.93,56.54,.45,.161,.071),(-1.09,46.69,.48,.162,.077)]
    return impacts


def _points(rng, impacts):
    # Logarithmic radial spacing holds roughly constant angular resolution at distance.
    sectors, bands = 401, 88
    j,k = np.mgrid[0:bands,0:sectors]
    phi = 2*pi*(k+.5*(j%2)+rng.uniform(-.235,.235,j.shape))/sectors
    dist = (j+rng.uniform(-.26,.26,j.shape))/(bands-1)
    radius = 114.*(RADIUS/114.)**np.where(j == bands-1, 1., dist)
    sets = [np.c_[np.ravel(np.sin(phi)*radius),np.ravel(-np.cos(phi)*radius)]]

    def patch(x0,x1,z0,z1,pitch,retain):
        x,z = np.mgrid[x0:x1:pitch,z0:z1:pitch]
        x = x+rng.uniform(-.35,.35,x.shape)*pitch
        z = z+rng.uniform(-.35,.35,z.shape)*pitch
        mask = retain(x,z)
        sets.append(np.c_[x[mask],z[mask]])

    patch(-114,114,-114,114,2.92,
          lambda x,z: (np.hypot(x,z)<112.8)&((abs(x)>43)|(abs(z)>41)))
    patch(-43.,43.,-41.,41.,1.13,
          lambda x,z: (abs(x)>20)|(z<-32)|(z>-7))
    patch(-20.,20.,-32.,-7.,.355,
          lambda x,z: _clearance(x,z)>0.)
    patch(-19.,19.,38.,56.,.56,lambda x,z: _clearance(x,z)>0.)
    for sign in (-1.,1.):
        patch(sign*26.-5.8,sign*26.+5.8,-9.,10.,.71,lambda x,z: abs(x)>20)
    # Edge samples stop the interpolated surface intruding into any graded pad.
    for a,b,w,h,_ in PADS:
        w += .075
        h += .075
        for side in (-1.,1.):
            x = np.linspace(a-w,a+w, int(w*6)+2)
            z = np.linspace(b-h,b+h, int(h*6)+2)
            sets.extend([np.c_[x,np.full_like(x,b+side*h)],
                         np.c_[np.full_like(z[1:-1],a+side*w),z[1:-1]]])
    # Preserve the fine lip profile, even for the smallest pits.
    for x,z,r,d,h in impacts:
        count = int(np.clip(18*r+9., 9., 60.))
        rings = (0.,.41,.71,.9,1.,1.17,1.46,1.82) if r>.54 else (0.,.61,.97,1.31,1.69)
        for t in rings:
            size = max(1,int(min(1,t*1.4)*count))
            angle = (np.arange(size)+rng.uniform(-.12,.12,size)+rng.random())*2*pi/size
            rho = t*r*(1.+rng.uniform(-.025,.025,size))
            sets.append(np.c_[x+rho*np.cos(angle),z+rho*np.sin(angle)])
    # Concentrate the remaining samples on the main crater's near rim.
    patch(-21.8,10.8,55.16,59.9,.314,lambda x,z: z>55.13)
    # Coalesce nearly coincident points before triangulation, favouring crater details.
    points = np.concatenate(sets)
    gaps = np.clip(.0031*(np.hypot(points[:,0],points[:,1])-28.)+.027,.017,.82)
    pairs = cKDTree(points).query_pairs(.82,output_type='ndarray')
    keep = np.ones(len(points),bool)
    if pairs.size:
        u,v = pairs.T
        keep[u[np.linalg.norm(points[u]-points[v],axis=1)<gaps[u]]] = False
    return points[keep]


def _heights(points, impacts):
    x,z = points.T
    r = np.hypot(x,z)
    phi = np.arctan2(x,-z)
    # Lower, rolled and graded interior. The rover track and pressure modules
    # get precisely planar footings, including a small strip outside the edges.
    y = (.088*_noise(x,z,6.5,1)+.059*_noise(x,z,2.5,2)+.041*_noise(x,z,.93,3)+
         .021*_noise(x,z,.37,4)+.009*_noise(x,z,.18,5))
    tree = cKDTree(points)
    fresh = np.zeros_like(y)
    for i,(a,b,rad,depth,lip) in enumerate(impacts):
        indices = tree.query_ball_point([a,b],rad*2.55)
        dx,dz = x[indices]-a,z[indices]-b
        az = np.arctan2(dz,dx)
        q = np.hypot(dx,dz)/rad
        q *= 1.+.047*np.sin(az*3+i)+.029*np.cos(az*5+i*3.7)+.024*np.sin(az*9-i*.63)
        # Soft parabolic floor, narrow broken rim, then tapering ejecta blanket.
        bowl = -depth*np.maximum(0., 1.-q*q)**1.44
        rim = np.exp(-((q-1.035)/np.where(q<1.035,.205,.391))**2)
        raised = lip*(.83*rim+.17*np.exp(-((q-1.18)/.58)**2))
        raised *= 1.+.21*np.sin(7*az+1.5*i)+.15*np.cos(4*az+i)
        if rad>8.:
            # The younger southern bedrock lip was breached toward the
            # deck, leaving a view of the stepped inner scarp opposite it.
            breach = _smooth(-.92,.22,np.sin(az))
            slump = .51*np.exp(-((q-.76)/.079)**2) * (.55+.27*np.cos(6.*az))
            fresh[indices] += bowl+raised*(.18+.82*breach)+breach*slump
        else:
            y[indices] += bowl+raised
    # Narrow fans of ejecta on the near side of the new geology walk.
    # A low, irregular double crest breaks up the foreground without blocking
    # the line of sight to the large crater's interior.
    drift = z-56.43+.26*np.cos(x*.69)+.22*_noise(x,z,1.06,55)
    drift_window = _smooth(-23.,-20.,x)*_smooth(12.,8.,x)
    crest = .10*np.exp(-((drift-.63)/.52)**2)+.056*np.exp(-((drift+.36)/.23)**2)
    y += drift_window*crest*(.71+.73*_noise(x,z,1.7,39))
    y = .347*np.tanh(y/.347)*_smooth(0.,1.05,_clearance(x,z))
    edge = np.maximum.reduce([abs(x)-95., -z-100.,z-57.])
    # Faulted, staggered massifs. Disturb both horizontal coordinates before
    # sampling ridges to break up the otherwise concentric silhouettes.
    xx = x+43.*_noise(x,z,124.,22)+12.*_noise(x,z,48.,25)
    zz = z+37.*_noise(x,z,164.,23)+16.*_noise(x,z,54.,26)
    rho = np.hypot(xx,zz)
    roll = 1. + .24*np.sin(4*phi+.68)+.14*np.sin(11*phi+.34)
    near = 40.*np.exp(-((rho-230.-36.*np.sin(5.*phi))/89.)**2)
    near *= .78 + .31*np.sin(phi*7.+.61) + .25*_noise(xx,zz,63.,31)
    ridge = 112.*np.exp(-((rho-455.-59.*np.cos(4*phi+.14))/137.)**2)
    ridge *= .96+.24*np.sin(5*phi-.44)+.15*np.cos(11.*phi+1.)
    far = 143.*np.exp(-((rho-688.-33.*np.sin(4*phi))/96.)**2)
    far *= .93+.28*np.sin(7*phi+.95)-.13*np.cos(16.*phi+2.2)
    field = np.maximum.reduce([near,ridge,far]) + .21*(near+ridge+far)
    relief = (20.*_noise(xx,zz,127.,29)+10.*_noise(xx,zz,71.,34) +
              4.5*_noise(xx,zz,32.,37)+2.5*_noise(xx,zz,19.,52))
    for seed,scale,amp in [(7,81.,18.),(8,42.,9.),(9,23.,5.),(10,12.,2.4),(11,7.,1.15)]:
        relief += amp*(.41-abs(_noise(xx,zz,scale,seed)))
    field = .86*field*roll+relief
    # Cross-cutting scarps and irregular broken summits continue above
    # the large-scale massifs. Lower troughs catch short narrow shadows.
    fissure = np.zeros_like(x)
    for seed,scale,amp in [(20,44.,11.),(21,26.,8.5),(14,12.,4.6),(17,8.,2.7)]:
        scar = _noise(.62*xx+.38*x,.62*zz+.38*z,scale,seed)
        fissure += amp*(.29-abs(scar))
    # Beyond the city, smaller ridges are lower and less eroded. Reserve a
    # low pass at the Earth bearing. The limiter is smooth at the crest.
    delta = abs(np.arctan2(np.sin(phi-np.arctan(.12)),np.cos(phi-np.arctan(.12))))
    high = _smooth(radians(6.),radians(22.),delta)
    field *= .27+.73*high
    limit = r*(.097+.285*high)
    field = limit*np.tanh(field/np.maximum(limit,.1))
    field += fissure*(.23+.77*high)
    grading = np.maximum.reduce([abs(x)-135.,-z-145.,z-85.])
    apron = _smooth(0.,107.,grading)
    y += (field*apron+1.4*np.tanh(field/18.)*(1.-apron))*_smooth(0.,61.,edge)*_smooth(860.,774.,r)
    y += fresh*_smooth(57.,60.,z)
    # Leave the eastern utility line surveyed flat under a potential catwalk.
    lane = np.maximum(abs(x-24.)-5.,abs(z-13.5)-22.5)
    y *= .29+.71*_smooth(0.,1.92,lane)
    supports = np.maximum(abs(x-35.)-3.,abs(z-2.5)-31.5)
    y *= .44+.56*_smooth(0.,1.8,supports)
    return DATUM+y


def _normals(vertices,faces):
    a,b,c = vertices[faces].transpose(1,0,2)
    crosses = np.cross(b-a,c-a)
    # Angle weighting keeps fine crater rings from inheriting a large
    # neighbourhood's average normal along the transition to coarse ground.
    normal = _unit(crosses)
    dst = np.zeros_like(vertices)
    for i,(u,v,w) in enumerate(((a,b,c),(b,c,a),(c,a,b))):
        angle = np.arccos(np.clip((_unit(v-u)*_unit(w-u)).sum(1),-1.,1.))
        np.add.at(dst,faces[:,i],normal*angle[:,None])
    return _unit(dst)


def _terrain_uv(points,y):
    # A rotated tile interrupted by frequency bands of lateral movement.
    # Raise texel density along visible slopes with a radial correction.
    x,z = points.T
    radius = np.hypot(x,z)
    uv = points * (.74+.26/(1.+(radius/167.)**1.22))[:,None]
    for seed,pitch,amp in [(31,5.36,.67),(34,13.9,1.41),(24,33.,3.11)]:
        uv += amp*np.c_[_noise(x,z,pitch,seed),_noise(x,z,pitch,seed+1)]
    slope = .13*_smooth(150.,280.,radius)*(y-DATUM)
    uv += points*(slope/np.maximum(radius,1.))[:,None]
    return uv@np.array([[.943,-.3328],[.3328,.943]])/8.


def _pad_indices(points,faces,a,b,w,h):
    # Flatten every face whose projected bounds touch the surveyed pad, even
    # when the three corners themselves lie just outside its perimeter.
    x,z = points[faces].transpose(2,0,1)
    touches = ((x.min(1)<=a+w)&(x.max(1)>=a-w)&
               (z.min(1)<=b+h)&(z.max(1)>=b-h))
    return np.unique(faces[touches])


def _surface(s):
    impacts = _impacts(np.random.default_rng(829))
    points = _points(np.random.default_rng(7023), impacts)
    y = _heights(points,impacts)
    triangulation = Delaunay(points)
    # Counter-clockwise XZ triangles have downward normals in XYZ.
    faces = triangulation.simplices[:,[0,2,1]]
    for a,b,w,h,_ in PADS:
        y[_pad_indices(points,faces,a,b,w,h)] = DATUM
    vertices = np.c_[points[:,0],y,points[:,1]]
    norm = _normals(vertices,faces)
    uv = _terrain_uv(points,y)
    s.mesh('regolith',vertices,faces,uv=uv,normals=norm)
    return triangulation,y,impacts,len(faces)


def _rubble(rng,impacts):
    # Anchor groups record the principal blocks. Most smaller clasts are
    # satellites or ejecta rather than a uniform field of independent points.
    piles = [(-8.84,-21.25,2.18),(-10.17,-21.31,1.12),(-23.49,48.71,2.43),
             (8.77,-23.62,.85),(10.3,-26.05,.78),(6.39,-29.42,1.31),
             (-5.09,-28.17,1.28),(-2.9,-29.01,.67),(1.47,-26.43,.75),
             (13.18,-19.77,1.4),(-16.75,-24.12,2.8),(-19.85,-27.15,1.26),
             (-15.9,-30.2,1.37),(-4.81,-19.1,.68),(3.68,-22.81,.73),
             (-5.04,-9.25,.56),(4.89,-9.27,.54),(6.2,-8.48,.4),
             (-12.62,-9.53,.79),(16.1,-9.37,.81),
             (-26.67,-24.4,2.27),(27.12,-21.55,2.78),(-34.31,-8.92,2.5)]
    piles += [(-10.43,46.69,1.39),(-8.34,46.97,.96),(3.86,43.71,.78),
              (12.18,49.53,1.83),(11.71,48.17,1.46),(13.2,42.72,.84),
              (15.82,51.18,2.37),(-10.29,57.87,1.38),(-1.8,56.51,.73),
              (-4.7,41.61,.44),(-2.87,39.86,.34),(7.23,39.29,.33),
              (-25.31,1.91,1.72),(-30.43,7.93,1.19),(-34.15,-2.94,2.42),
              (22.72,6.77,.84),(27.38,-4.92,1.71),(31.86,3.31,1.86),
              (30.24,19.77,2.44),(-26.43,28.86,2.27),(18.7,32.42,1.68)]
    piles += [(-18.81,56.78,.96),(-16.13,56.67,.48),(-12.71,57.25,.74),
              (-7.47,56.27,.53),(-3.02,57.81,.68),(.72,57.34,.29),
              (4.41,56.37,.43),(7.71,57.44,.79),(9.04,57.26,.84)]
    groups = list(piles)
    for x,z,d in piles:
        for j in range(19):
            a = rng.random()*2*pi
            t = d*(.38 + rng.gamma(1.9,.57))
            r = d*(.025+.31*rng.random()**3.9)
            groups.append((x+cos(a)*t,z+sin(a)*t,r))
    for x,z,rad,depth,lip in impacts:
        axis = rng.random()*2*pi
        for j in range(int(6+20*rad)):
            a = rng.normal(axis,.46) if j%3 else rng.random()*2*pi
            t = rad*rng.uniform(.77,2.27)
            d = min(rad,1.4)*(.033+.223*rng.random()**3.7)
            groups.append((x+cos(a)*t,z+sin(a)*t,d))
    for j in range(2040):
        u = rng.random()
        if j < 1050:
            x,z = rng.uniform(-18.,18.),rng.uniform(-31.25,-7.05)
            d = .029+.255*u**4.5
        elif j < 1600:
            x,z = rng.uniform(-18.,18.),rng.uniform(38.2,55.)
            d = .052+.246*u**3.7
        elif j < 1870:
            x,z = rng.choice((-1.,1.))*rng.uniform(20.,39.),rng.uniform(-11.,33.)
            d = .085+.385*u**3.6
        else:
            x,z = rng.uniform(-37.,37.),rng.uniform(-30.5,-7.05)
            d = .044+.348*u**4.9
        groups.append((x,z,d))
    # A graded shoulder transitions to ejecta. Keep the entire landing clear.
    for j in range(258):
        x = rng.uniform(-21.7,10.5)
        z = 55.2+3.8*rng.random()**1.47
        groups.append((x,z,.031+.119*rng.random()**3.2))
    # Drop fragments close to a larger neighbour before modelling them.
    cells = defaultdict(list)
    accepted = []
    groups.sort(key=lambda stone:stone[-1],reverse=True)
    for x,z,d in groups:
        if d<.029 or abs(x)>41 or z< -31.3 or z>91.:
            continue
        if _clearance(x,z)<.6*d+.032 or z-.6*d < -31.7:
            continue
        if -29.4-.55*d<z<34.4+.55*d and 31.6-.55*d<x<38.4+.55*d and d>.132:
            continue
        if -9.42<z<36.65 and 18.62<x<29.57 and d>.139:
            continue
        if z< -17.3 and 5.6<x<23.6 and d>.179:
            continue
        # A relatively clear service shoulder has only low pebbles.
        if -11.<z<0. and abs(x)<18 and d>.6:
            continue
        i,j = int(np.floor(x/1.5)),int(np.floor(z/1.5))
        if any((x-a)**2+(z-b)**2 < (.405*(d+q))**2
               for u in range(i-1,i+2) for v in range(j-1,j+2)
               for a,b,q in cells.get((u,v),())):
            continue
        cells[i,j].append((x,z,d))
        accepted.append((x,z,d))
    # Preserve a sample of the smallest stones under a fixed triangle budget.
    important = sum(1 for a,b,d in accepted if d>.24)
    small = accepted[important:]
    rng.shuffle(small)
    return np.array(accepted[:important]+small)


def _fragment(rng,diam):
    # Angular, tilted blocks with a different aspect ratio and shearing for
    # each fragment. Subdivide only the handful of nearest large silhouettes.
    n = 27 if diam>.69 else (17 if diam>.34 else (12 if diam>.16 else 8))
    i = np.arange(n)
    y = 1.-(2.*i+1.)/n
    r = np.sqrt(1.-y*y)
    a = 2.39996323*i+rng.uniform(0.,6.28)+rng.uniform(-.37,.37,n)
    q = np.c_[r*np.cos(a),y,r*np.sin(a)]
    q = np.sign(q)*abs(q)**rng.uniform(.54,.97)
    q *= rng.uniform(.81,1.17,(n,1))
    # One or two hard parting planes; steeper, older slabs are more eroded.
    q[:,1] = np.minimum(q[:,1],rng.uniform(.36,1.)+q[:,0]*rng.uniform(-.5,.5))
    q[:,0] -= .27*q[:,1]
    q[:,1] *= rng.uniform(.44,1.12)
    q[:,2] *= rng.uniform(.53,1.02)
    alpha = rng.random()*2*pi
    q = q @ np.array([[cos(alpha),0.,sin(alpha)],[0.,1.,0.],[-sin(alpha),0.,cos(alpha)]])
    hull = ConvexHull(q)
    f = hull.simplices.copy()
    a,b,c = q[f].transpose(1,0,2)
    reverse = (np.cross(b-a,c-a)*hull.equations[:,:3]).sum(1)<0.
    f[reverse]=f[reverse,::-1]
    for generation in range(2 if diam>2.41 else (1 if diam>.70 else 0)):
        a,b,c = f.T
        edges = np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=1)
        unique, idx = np.unique(edges,axis=0,return_inverse=True)
        mid = q[unique].mean(axis=1)
        mid *= rng.uniform(.886 if generation==0 else .959,
                           1.098 if generation==0 else 1.042,(len(mid),1))
        ab,bc,ca = np.split(idx.ravel()+len(q),3)
        f = np.concatenate((np.c_[a,ab,ca],np.c_[ab,b,bc],
                            np.c_[ca,bc,c],np.c_[ab,bc,ca]))
        q = np.concatenate([q,mid])
    q[:,[0,2]] -= q[:,[0,2]].mean(axis=0)
    q[:,1] -= np.percentile(q[:,1],rng.uniform(16.,43.))
    q *= diam/(2.*np.linalg.norm(q[:,[0,2]],axis=1).max())
    # Clip-plane intersections can leave interior points unused by the hull.
    used,remap = np.unique(f.ravel(),return_inverse=True)
    return q[used],remap.reshape(-1,3)


def _height_at(tri,y,pts):
    simplex = tri.find_simplex(pts)
    if np.any(simplex < 0):
        raise ValueError("Sample beyond the triangulated surface")
    uvw = tri.transform[simplex]
    bary = np.einsum('ijk,ik->ij',uvw[:,:2,:],pts-uvw[:,2,:])
    return (np.c_[bary,1.-bary.sum(1)]*y[tri.simplices[simplex]]).sum(1)


def _scatter(s,tri,y,impacts,budget):
    rng = np.random.default_rng(197602)
    rubble = _rubble(rng,impacts)
    base = _height_at(tri,y,rubble[:,:2])
    by_mat = defaultdict(list)
    for (x,z,diam),h in zip(rubble,base):
        q,f = _fragment(rng,diam)
        if len(f)>budget:
            break
        budget -= len(f)
        q += np.array([x,h-.04*diam,z])
        u = rng.random()
        mat = 'dust' if u<.312 else ('basalt' if u<.55 else 'stone')
        by_mat[mat,diam<.116].append((q,f))
    for (m,tiny),stones in by_mat.items():
        offsets = np.cumsum([0]+[len(v) for v,f in stones])
        v = np.concatenate([v for v,f in stones])
        f = np.concatenate([f+off for off,(q,f) in zip(offsets,stones)])
        # Small pebbles can share normals and vertices. Larger stones
        # keep their ridges and use box projection to avoid stretched UVs.
        if tiny:
            uv = v[:,[0,2]]+v[:,1:2]*np.array([.63,.31])
            s.mesh(m,v,f,uv=uv,normals=_normals(v,f))
            continue
        # Preserve fractured faces but allow a little wrap on the granular surface.
        vv = v[f]
        normal = _unit(np.cross(vv[:,1]-vv[:,0],vv[:,2]-vv[:,0]))
        faces = np.arange(len(f)*3).reshape(-1,3)
        n = _unit(.775*normal[:,None,:]+.225*_normals(v,f)[f])
        # Dominant-plane mapping avoids texture stretching on near-vertical faces.
        axis = abs(normal).argmax(1)
        u = np.where((axis==0)[:,None],vv[:,:,2],vv[:,:,0])
        w = np.where((axis==1)[:,None],vv[:,:,2],vv[:,:,1])
        uv = np.stack([u,w],axis=-1)
        s.mesh(m,vv.reshape(-1,3),faces,uv=uv.reshape(-1,2),normals=n.reshape(-1,3))


def _generate(s):
    tri,y,impacts,used = _surface(s)
    _scatter(s,tri,y,impacts,TRIANGLE_LIMIT-used)
    return tri,impacts


def build(s):
    _generate(s)


def audit():
    """Test the float32 geometry that enters the shared asset compiler."""
    from fabricate import Part
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    part = Part("TerrainAudit")
    tri,impacts = _generate(part)
    v,f,uv,_ = part.meshes["regolith"][0]
    # The shared binary rounds UVs to 1/8192. Check orientation after this
    # quantization to catch folds in distorted terrain tiles.
    a,b,c = np.rint(uv[f]*8192.).astype(np.int64).transpose(1,0,2)
    assert np.all((b[:,1]-a[:,1])*(c[:,0]-a[:,0]) >
                  (b[:,0]-a[:,0])*(c[:,1]-a[:,1]))
    assert part.count() <= TRIANGLE_LIMIT
    for a,b,w,h,_ in PADS:
        idx = _pad_indices(v[:,[0,2]],f,a,b,w,h)
        assert len(idx)>0 and np.all(v[idx,1] == np.float32(DATUM))
    support_idx = _pad_indices(v[:,[0,2]],f,*EAST_FOOTINGS)
    support_relief = float(np.max(abs(v[support_idx,1]-DATUM)))
    assert support_relief < .45
    x,y,z = v.T
    theta = np.arctan2(x,1.-z)
    angle = np.degrees(np.arctan2(y-1.62,np.hypot(x,1.-z)))
    earth = float(angle[abs(theta-np.arctan(.12)) <= radians(6.)].max())
    assert earth<6. and 8. < angle.max() < 20.
    rock_count = 0
    for material,meshes in part.meshes.items():
        for vertices,faces,uv,normals in meshes:
            a,b,c = vertices[faces].transpose(1,0,2)
            crosses = np.cross(b-a,c-a)
            assert np.isfinite(uv).all()
            assert np.allclose(np.linalg.norm(normals,axis=1),1.,atol=1.e-5)
            assert np.all((crosses[:,None,:]*normals[faces]).sum(2)>0.)
            if material == "regolith":
                continue
            support_rocks = _pad_indices(vertices[:,[0,2]],faces,*EAST_FOOTINGS)
            if len(support_rocks):
                support_relief = max(support_relief,float(np.max(abs(vertices[support_rocks,1]-DATUM))))
            for a,b,w,h,_ in PADS:
                assert not len(_pad_indices(vertices[:,[0,2]],faces,a,b,w,h))
            # Weld just for this test. One connected component is one stone,
            # including where creases split normals or UVs in the render mesh.
            q,remap = np.unique(vertices,axis=0,return_inverse=True)
            a,b,c = remap.ravel()[faces].T
            links = (np.r_[a,b,c],np.r_[b,c,a])
            graph = coo_matrix((np.ones(len(links[0])),links),shape=(len(q),len(q)))
            count,ids = connected_components(graph,directed=False)
            heights = q[:,1]-_height_at(tri,y,q[:,[0,2]])
            bottom,top = np.full(count,np.inf),np.full(count,-np.inf)
            np.minimum.at(bottom,ids,heights)
            np.maximum.at(top,ids,heights)
            assert np.all(bottom<0.) and np.all(top>0.)
            assert np.all(_clearance(q[:,0],q[:,2])>0.)
            rock_count += count
    assert support_relief < .45
    return dict(triangles=part.count(),graded_pads=len(PADS),rocks_straddling_surface=rock_count,
                landing_m2=4.*PADS[3][2]*PADS[3][3],east_relief_m=round(support_relief,4),
                impact_profiles=len(impacts),earth_sector_max_deg=round(earth,3),
                highest_summit_deg=round(float(angle.max()),3))


if __name__ == "__main__":
    import json
    print(json.dumps(audit(),indent=2))
