"""Procedural surface plates, environment and optics. No downloaded texture maps."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates
from fabricate import *

P={
'hull':('dbd8ca',.18,.40),'frost':('f7f6ee',.16,.34),'grey':('879098',.44,.46),
'steel':('8e9394',.72,.38),'nickel':('d0d9da',.81,.19),'carbon':('292d32',.23,.59),
'seal':('16191a',.04,.71),'ink':('2c3540',.33,.48),'gold':('e7a84b',.76,.32),
'ochre':('f0ae3a',.18,.44),'orange':('e96529',.19,.42),'red':('bc2f27',.23,.39),
'teal':('1b6471',.25,.46),'blue':('203059',.52,.29),'visor':('1a303e',.55,.14),
'glass':('75bdca',.22,.11),'regolith':('837f7b',.01,.98),'stone':('a29789',.04,.96),
'dust':('807870',.01,.97),'basalt':('585554',.06,.9),'grating':('596169',.47,.57),
'deck':('7c8387',.32,.47),'wood':('c59664',.02,.64),'leaf':('538247',.06,.58),
'ice':('a0e7ff',0,.38),'warm':('ffda93',0,.38),'amber':('ffac42',0,.38),
'alert':('ff5345',0,.38),'aqua':('51f9e8',0,.38),'lamp':('fff6e5',0,.38),
'weave':('ddd9cd',.015,.82),'hide':('b77851',.017,.55),
'earth':('ffffff',0,1)}
emit={'ice':1.75,'warm':2.0,'amber':1.9,'alert':1.8,'lamp':2.7,'aqua':1.31,'earth':1}
def mat(m):
    key,override=m if isinstance(m,tuple) else (m,None)
    label=key.startswith('type_')
    name=key.removeprefix('type_')
    col,met,rough=P[name];col=override.lstrip('#') if override else col
    tex='alloy'
    if name in ['stone','dust','basalt','regolith']:tex='fines'
    if name in ['deck','grating','gold','wood','blue','earth']:tex=name
    if name in emit and name!='earth' or name in ['glass','visor','nickel','leaf','seal']:tex=''
    if name=='weave':tex='weave'
    if name=='hide':tex='calf'
    if label:tex='glyph'
    return dict(id=key+('_'+col if override else ''),color='#'+col,metal=met,rough=rough,emission=emit.get(name,0),tex=tex,opacity=.042 if name=='glass' else 1)
def noise(seed,N):
    rng=np.random.default_rng(seed); v=rng.standard_normal((N,N))
    def field(x,y=None):
        q=gaussian_filter(v,(x,x if y is None else y),mode='wrap')
        return (q-q.mean())/q.std()
    return field
def texture(path,source):
    if source.ndim==2:source=np.repeat(source[:,:,None],3,axis=2)
    Image.fromarray(np.clip(source,0,255).astype('uint8')).save(path)
def glyphs(path):
    atlas=Image.new('RGBA',(16*76,6*110),(255,255,255,0))
    draw=ImageDraw.Draw(atlas)
    font=ImageFont.truetype('DejaVuSansMono-Bold.ttf',104)
    for k in range(96):
        draw.text((k%16*76+38,k//16*110+93),chr(32+k),font=font,fill=(255,255,255,255),anchor='ms')
    atlas.save(path)
def generate(path):
    path=Path(path);path.mkdir(exist_ok=True,parents=True)
    glyphs(path/'glyph.png')
    N=512;Y,X=np.mgrid[:N,:N]
    n=noise(721,N)
    scratches=np.clip(n(16,.34)-2.49,0,2)
    scratch2=np.clip(n(.39,28)-2.37,0,2)
    plain=241+n(.33)*4+n(3)*2.1+n(18)*3.23-scratches*28-scratch2*19
    texture(path/'alloy.png',plain)
    deck=plain-7-np.clip(n(3)-1.559,0,2.4)*14-scratches*14-scratch2*14
    for a in [10,13]:
        deck[(X==a)|(Y==a)]-=29 if a==10 else -16
    texture(path/'deck.png',deck)
    # Alternating warp and weft, fibre flecks, slight dye variation.
    row=np.where(((X//4+Y//4)%2)==0,np.cos(X*np.pi/2),np.cos(Y*np.pi/2))
    warp=np.cos(.5*np.pi*X)*np.cos(.5*np.pi*Y)
    texture(path/'weave.png',222.+row*11.+warp*6.+n(.57)*5.+n(4)*3.+n(22)*2.6)
    pores=np.maximum(0.,np.abs(n(1.)+.47*n(2.9))-.93)
    texture(path/'calf.png',238.+n(.37)*3.8+n(8)*3.5-pores*16.-np.exp(-abs(n(4.14))*14.)*14.)
    u=(X+Y)%64-32;v=(X-Y)%64-32
    d=np.minimum((u/22)**2+(v/5)**2,((abs(v)-32)/22)**2+((abs(u)-32)/5)**2)
    texture(path/'grating.png',plain-34+np.clip((1-d)*65,0,68)-np.gradient(d.clip(0,1.3))[0]*210)
    grad=abs(n(.74)*.36+n(3)*.52+n(8)*.74+n(20))
    texture(path/'gold.png',232-26*grad+np.clip((.19-grad)*158,0,27)-np.gradient(grad)[0]*48)
    texture(path/'wood.png',229+14*n(14,.7)+10*n(64,2.4)+n(.4)*5)
    solar=206+n(32)*14+n(.25)
    solar[((X%128)<4)|((Y%64)<3)]=92
    solar[((X%128)==6)|((Y%64)==4)]=255
    solar[(X%8)==4]+=22
    texture(path/'blue.png',solar)
    N=1024;n=noise(2718,N)
    fine=n(.32)*.43+n(1.17)*.25+n(3.44)*.23+n(11)*.24+n(38)*.19+n(102)*.18
    y,x=np.mgrid[:N,:N];rng=np.random.default_rng(12)
    for _ in range(1800):
        a,b=rng.integers(0,N,2);r=min(36,1.2*rng.pareto(1.6)+1.5);w=int(1.9*r)
        j,i=np.mgrid[-w:w+1,-w:w+1]; d=(i*i+j*j)**.5/r
        dent=-np.maximum(0,1-d*d)**1.35+np.exp(-((d-1)/.23)**2)*.27
        fine[(a+j)%N,(b+i)%N]+=dent*np.sqrt(r)*.33
    texture(path/'fines.png',217+fine*25+(np.roll(fine,1,axis=1)-fine)*30)
    planet(path/'earth.png')
def planet(path):
    # Synthetic, sunlit offshore limb. Hand-defined continents under sheared cloud belts.
    N=512;y,x=np.mgrid[0:N,0:N]/(N-1)*2-1;r=x*x+y*y
    z=np.sqrt(np.clip(1-r,0,1)); n=noise(291,N)
    sea=np.stack([.035+.035*z,.114+.163*z,.317+.237*z],axis=-1)
    polygon=Image.new('L',(N,N));d=ImageDraw.Draw(polygon)
    for t in [[(-.43,-.28),(-.34,-.4),(-.15,-.38),(-.04,-.335),(.095,-.32),(.16,-.151),(.256,-.04),(.33,-.07),(.2,.089),(.17,.22),(.1,.335),(.087,.445),(-.037,.535),(-.115,.375),(-.173,.259),(-.128,.195),(-.21,.025),(-.35,.02),(-.45,-.074)], [(-.497,-.44),(-.302,-.464),(-.235,-.653),(-.09,-.8),(.27,-.862),(.68,-.77),(.94,-.51),(.87,-.225),(.69,-.01),(.58,-.174),(.493,-.094),(.382,-.29),(.253,-.19),(.148,-.357),(-.14,-.49),(-.215,-.406),(-.275,-.461)],[(.235,-.32),(.384,-.243),(.272,-.128),(.169,-.265)]]:
        d.polygon([((a+1)*N*.5,(b+1)*N*.5) for a,b in t],fill=255)
    land=(map_coordinates(np.array(polygon,dtype=float),[(y+1)*N*.5+n(1)*2+n(6)*3,(x+1)*N*.5+n(2)*2+n(9)*3])>127)
    desert=np.exp(-((y+.211)/.144)**2)
    ground=np.stack([.23+.4*desert,.33+.2*desert,.208+.18*desert],axis=-1)+n(2)[...,None]*.053
    base=np.where(land[...,None],ground,sea)
    cloud=n(.55)*.45+n(2)*.49+n(6,15)*.57+n(19)*.76
    cloud=map_coordinates(cloud,[(y+1)*N*.5+12*n(33),(x+1)*N*.5+12*n(25)],mode='wrap')
    blend=np.clip(.42+.39*cloud+.15*n(.8)+1.6*np.maximum(0,abs(y)-.66),0,1)
    base=base*(1-blend[...,None])+blend[...,None]*np.array([.97,.992,1])
    illum=np.maximum(0,-x*.724-y*.35+z*.595)
    scatter=np.power(1-z,3)*np.maximum(0,illum)**.35
    out=base*illum[...,None]**.49+scatter[...,None]*[.31,.63,.91]
    out*=np.clip((1-r)*N*.25,0,1)[...,None]
    texture(path,out*255)
def sky(s):
    # Reference camera far clip 2200 m, virtual Earth diameter 1.91 deg.
    p=np.array([.12,.192,-1.])*1620
    r=27.65
    R=basis(-p)
    R=Rotation.align_vectors([unit(-p),[0,1,0]],[[0,0,1],[0,1,0]],weights=[1e8,1])[0].as_matrix()
    uv=np.array([[0,0],[1,0],[1,1],[0,1]])
    s.mesh('earth',p+np.column_stack([(2*uv-1)*r,np.zeros(4)])@R.T,[[0,1,2],[0,2,3]],uv)

if __name__ == '__main__':
    generate(Path(__file__).resolve().parents[1]/'working'/'maps')
