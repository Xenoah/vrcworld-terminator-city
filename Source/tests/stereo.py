"""Independent parallel-camera single-eye images and expected disparity from geometry.
This tests the WebGL scene at a 64mm baseline. It does not run the VRChat client or an HMD.
"""
import sys,math,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
from look import view, render
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from optics import Scene,unit
work=root/'working';output=work/'stereo'
w,h=1024,576;baseline=.064
def render_pair(page,i):
    p,target,fov,title=page.evaluate(f'tc.views[{i}]')
    p=np.array(p);target=np.array(target)
    forward=unit(target-p);right=unit(np.cross(forward,[0,1,0]));up=np.cross(right,forward)
    L=right*(baseline*.5)
    a=output/('eye%02d_L.png'%(i+1));b=output/('eye%02d_R.png'%(i+1))
    for sign,f in [(-1,a),(1,b)]:
        step=sign*L
        render(page,f,t=0,index=None,p=(p+step).tolist(),target=(target+step).tolist(),fov=fov)
    focal=h*.5/math.tan(math.radians(fov)*.5)
    return title,p-L,focal,forward,up,right,a,b
def match(scene,q):
    label,eye,f,fw,up,right,lpath,rpath=q
    left,rightimg=[np.asarray(Image.open(p).convert('RGB'),dtype='f').mean(axis=2) for p in (lpath,rpath)]
    y,x=np.mgrid[30:h-30:14,56:w-56:14].reshape(2,-1)
    rays=fw+right*(x[:,None]+.5-w*.5)/f-up*(y[:,None]+.5-h*.5)/f
    lengths=np.linalg.norm(rays,axis=1)
    d=scene.solid.run(np.broadcast_to(eye,rays.shape).astype('f'),np.ascontiguousarray(unit(rays),'f'),query='DISTANCE')
    disparity=f*baseline/(d/lengths)
    uy,ux=np.mgrid[-4:5,-5:6].reshape(2,-1)
    patch=left[y[:,None]+uy,x[:,None]+ux]
    ok=(d<500.)&(disparity<38.)&(patch.std(axis=1)>10.)
    patch,x,y,disparity=(a[ok] for a in [patch,x,y,disparity])
    assert len(disparity)>10
    def diff(dx,dy=0):
        vals=rightimg[y[:,None]+uy+dy,x[:,None]+ux-dx]
        return np.mean(abs(vals-patch),axis=1)
    shifts=np.arange(-40,41)
    errors=np.stack([diff(k) for k in shifts],axis=1)
    choice=np.argmin(errors,axis=1);dx=shifts[choice]
    vert=np.stack([diff(dx[:,None],j) for j in range(-3,4)],axis=1)
    # Keep unambiguous textured matches. The reference contains rigid opaque surfaces,
    # excluding decals, glass and dynamic geometry. Report all surviving estimates.
    least=np.min(errors,axis=1)
    alternative=np.min(np.where(abs(shifts[None,:]-dx[:,None])>2,errors,np.inf),axis=1)
    valid=(least<9.)&(alternative>least*1.8+1.3)&(abs(dx)<40)
    residual=abs(disparity-dx)[valid];dy=(np.argmin(vert,axis=1)-3)[valid]
    result=dict(view=label,parallel_rad=0.,focal_pixels=round(f,3),textured_candidates=len(ok.nonzero()[0]),distinct_matches=len(dy),
        median_predicted_px=round(float(np.median(disparity[valid])),4),median_observed_px=round(float(np.median(dx[valid])),4),
        median_absolute_residual_px=round(float(np.median(residual)),4),within_one_pixel=round(float(np.mean(residual<=1)),4),
        zero_vertical_offset=round(float(np.mean(dy==0)),4),eyes=[dict(name=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in [lpath,rpath]])
    return result
def main():
    output.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser,page=view(p,w=w,h=h)
        poses=[render_pair(page,index) for index in (4,7,12)]
        browser.close()
    scene=Scene()
    proof=dict(html_sha256=hashlib.sha256((root/'deliver/TerminatorCity.html').read_bytes()).hexdigest(),
        renderer='Chromium SwiftShader, two mono WebGL draws; no headset or Unity stereo rendering',
        eye_separation_m=baseline,image_size=[w,h],frame_s=0,method='11 x 9 luminance patch matching at 14 px sample spacing. Compare unambiguous horizontal integer displacements with predicted depth from the same rigid opaque geometry, excluding glass, text and moving bodies.',results=[match(scene,q) for q in poses])
    print(json.dumps(proof,ensure_ascii=False,indent=2))
    (work/'stereo-check.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
    for r in proof['results']:
        assert r['distinct_matches']>40 and r['within_one_pixel']>.82 and r['zero_vertical_offset']>.94,r
if __name__=='__main__':main()
