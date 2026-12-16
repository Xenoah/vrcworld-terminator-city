"""Build the route diagram from actual Unity BoxCollider walkability and the WebGL presets.
Run after src/unity.py. Outputs a self-contained HTML map referencing sibling screenshots.
"""
from pathlib import Path
import sys,ast,re,json,hashlib,math,argparse
import numpy as np
from scipy.ndimage import distance_transform_edt,map_coordinates
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'tests'))
from check_unity import validate
f=base/'src/view.js'
scenes=ast.literal_eval('['+f.read_text().split('const views=[')[1].split('];')[0]+']')
# All inputs use the right handed horizontal XZ plane. South positive on the diagram.
names=['展望回廊','保守車線','深宇宙通信局','与圧通路・北口','ラウンジ','水耕栽培室','南デッキ','与圧通路 T1','試料搬送室 E2','東展望台','調査区への坂','第7クレーター','東補給場']
captions=[
 '正面の小さな地球と、足元を横切る6輪の保守車を探してください。右手の大きな白い皿が通信アンテナです。',
 'ローバーは100秒で1往復します。両端で一度足を止め、前方のアームを伸ばして路面を点検します。',
 '通信アンテナ DS-04 は、基台の旋回と皿の上下が別々に動きます。窓沿いに東へ進むと連絡橋が見えます。',
 '最初の窓に背を向け、床の目印をたどってください。エアロックを通ると居住棟に着きます。',
 '木のテーブルと窓際のソファが目印です。配膳カウンターの向かい側には緑の栽培棚があります。',
 '栽培棚を照らす2台の照明は、23秒と24秒で往復します。生育記録の走査線も見てみてください。',
 '西のスロープは月面へ、東の連絡橋は補給場を見渡せる歩廊へ通じます。居住棟に戻るには北へ。',
 '与圧区画をつなぐ通路です。壁の圧力表示に沿って動く小さな目印を探してください。',
 '観覧窓の奥で試料台が2枚の扉の間を往復します。搬送中は片方が閉じ、もう片方が開きます。',
 '東の橋の北端です。通信設備の先にドームと居住棟が並びます。同じ橋を南へ進むと補給場を望めます。',
 '西側の折れ角から高低差2.6mを下ります。坂の下で東へ向かうと調査地点です。',
 '月面の岩片と直径約22mの衝突痕を近くで観察できます。歩行区間はロープの内側です。',
 '東南側の手すり越しに、太陽電池を開いた補給船 Ibis 12 とその着陸脚が見えます。']
# Displace labels only, never the corresponding camera location.
labels=[(0,-10),(-9,-9),(11,-10),(-10,8),(-10,17),(11,13),(0,38),(7,8),(8,24),(26,-23),(-10,40),(-1,46),(34.5,39)]
order=[1,2,3,10,13,7,11,12,9,5,6,8,4]
stops={i+1:(float(cam[0][0]),float(cam[0][2])) for i,cam in enumerate(scenes)}
waypoints=[1,2,3,(10.8,0),(34.45,0),10,13,7,11,(-17.5,52),(-1.12,52),12,(-1.12,52),(-17.5,52),11,(0,32),9,5,6,8,4,1]
approach=dict(stops)
for i in [2,3]:approach[i]=(stops[i][0],-3.4)
route=[approach[w] if isinstance(w,int) else w for w in waypoints]
assert sorted(order)==list(stops) and len(captions)==len(names)==len(labels)==len(order)
def floorpath(grid,x0,z0):
    # RLE along horizontal rows, combine identical rectangles. Coordinates in centimetres.
    rects=[];spans={}
    for j,row in enumerate(grid):
        a,b=np.flatnonzero(np.diff(np.r_[False,row,False].astype('i1'))).reshape(-1,2).T
        current=set(zip(a,b))
        for pair in sorted(set(spans)-current):
            i=spans.pop(pair);left,right=pair
            X=round(100*x0+5*left);Y=round(100*z0+5*i)
            rects.append(f'M{X},{Y}h{5*(right-left)}v{5*(j-i)}H{X}Z')
        for pair in current:
            if pair not in spans:spans[pair]=j
    assert not spans
    return ''.join(rects)
class Plan:
    def __init__(self):self.cases={}
    def test(self,x,z,level,allowed,radius,height):
        allpoints=[];indices=[]
        for k,(a,b) in enumerate(zip(route,route[1:])):
            indices.append(len(allpoints))
            N=int(math.ceil(math.dist(a,b)/.025))
            allpoints.extend(np.linspace(a,b,N,endpoint=False))
        allpoints.append(route[-1])
        q=np.array(allpoints)
        col=np.rint((q[:,0]-x[0,0])*20).astype(int)
        row=np.rint((-q[:,1]-z[0,0])*20).astype(int)
        inside=allowed[row,col]
        y=map_coordinates(level,[(-q[:,1]-z[0,0])*20,(q[:,0]-x[0,0])*20],order=1)
        assert np.isfinite(y).all()
        d=np.sqrt(np.diff(q[:,0])**2+np.diff(q[:,1])**2+np.diff(y)**2)
        assert inside.all(),(radius,q[~inside][:10],q[~inside][-10:])
        if radius==.29:
            self.path=floorpath(allowed[::-1],x[0,0],-z[-1,0])
            self.meters=np.r_[0,np.cumsum(d)]
            self.arrivals={i:float(round(self.meters[indices[waypoints.index(i)]],1)) for i in order}
        self.cases[radius]=dict(height_m=height,covered=int(inside.sum()),samples=len(q),max_interval_m=float(np.max(d).round(5)),
            min_extra_clearance_grid_m=float((distance_transform_edt(allowed)[row,col].min()*.05).round(4)))
    def write(self,scene,dest):
        data=[dict(n=i,title=names[i-1],text=captions[i-1],id=scenes[i-1][3].split('/')[-1].strip(),distance=self.arrivals[i],
            anchor=stops[i],waypoint=approach[i],label=labels[i-1]) for i in order]
        info=dict(geometry_sha256=hashlib.sha256((scene/'TerminatorCity.unity').read_bytes()).hexdigest(),
            source_view_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),coordinate_system='horizontal plane X east / Z south, in metres',
            meaning='Human-guided route, heights interpolated on the 5 cm Unity collider grid. Distance to the nearest blocked grid point is in addition to the body radius.',
            itinerary=order,samples=self.cases,route=route,total_m=round(float(self.meters[-1]),1),stops=data)
        shell=(base/'src/route.html').read_text()
        replacements={'FLOOR_PATH':self.path,'STOPS_DATA':json.dumps(data,ensure_ascii=False),
           'FULL_LENGTH':f"{self.meters[-1]:.0f}",'ROUTE_PATH':' '.join(f'{x*10:.2f},{z*10:.2f}' for x,z in route)}
        for key,value in replacements.items():
            assert key in shell
            shell=shell.replace(key,value)
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_text(shell)
        info['html_sha256']=hashlib.sha256(dest.read_bytes()).hexdigest()
        print(json.dumps(info,indent=2,ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('scene',type=Path,nargs='?',default=base/'staging/Assets/TerminatorCity')
    p.add_argument('--out',type=Path,default=base/'deliver/START.html')
    opt=p.parse_args();plan=Plan()
    validate(opt.scene,sweep=plan)
    plan.write(opt.scene,opt.out)
