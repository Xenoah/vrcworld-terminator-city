"""Exercise the 360° viewer offline and compare the projected rays to the input image."""
import argparse,base64,hashlib,json,io,os,math,re
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
def validate(source,web,dest=None):
    if dest:dest.mkdir(parents=True,exist_ok=True)
    content=web.read_text();errors=[];requests=[]
    raster=base64.b64decode(content.split('base64,')[1].split("'")[0])
    assert raster==source.read_bytes()
    bitmap=np.array(Image.open(source))[:,:,:3].astype(float)
    h,w=bitmap.shape[:2];assert w==2*h
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),headless=True,
          args=['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--no-sandbox'])
        v=b.version;page=b.new_page(viewport={'width':960,'height':540},offline=True)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda e:errors.append(e.text) if e.type=='error' else None)
        page.on('request',lambda req:requests.append(req.url) if req.url.startswith('http') else None)
        page.goto('about:blank#test')
        page.set_content(content,wait_until='domcontentloaded',timeout=120000)
        page.wait_for_function('document.getElementById("load").hidden',timeout=30000)
        def wait():
            page.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))')
        def snap(name,yaw,pitch=0,fov=62):
            wait()
            url=page.evaluate("document.querySelector('canvas').toDataURL()")
            pic=base64.b64decode(url.split(',')[1])
            if dest:(dest/(name+'.png')).write_bytes(pic)
            image=np.asarray(Image.open(io.BytesIO(pic)))[:,:,:3].astype(float)
            height,width=image.shape[:2]
            # Pixel centre rays in camera space, then pitch and yaw into the sphere.
            y,x=np.mgrid[7:height:11,7:width:11]
            a=math.tan(math.radians(fov)/2)*(x+.5-width/2)*2/height
            c=math.tan(math.radians(fov)/2)*(height/2-y-.5)*2/height
            u=math.radians(pitch)
            ell=np.arctan2(a,math.cos(u)-c*math.sin(u))+math.radians(yaw)
            phi=np.arcsin((math.sin(u)+c*math.cos(u))/np.sqrt(1+a*a+c*c))
            ix=np.floor((.5+ell/(math.pi*2))*w).astype(int)%w
            iy=np.clip(np.floor((.5-phi/math.pi)*h).astype(int),0,h-1)
            rx=bitmap[iy,ix];seen=image[y,x]
            corr=float(np.corrcoef(rx.ravel(),seen.ravel())[0,1])
            assert corr>.93,(name,corr)
            heading=page.locator('#dir').text_content()
            assert int(heading[-4:-1])==round(yaw)%360,(yaw,heading)
            return dict(pose=name,heading_deg=yaw,pitch_deg=pitch,vfov_deg=fov,width=width,height=height,
                samples=int(x.size),rgb_correlation=round(corr,5),sha_canvas=hashlib.sha256(pic).hexdigest())
        samples=[snap('north',0)]
        for n in range(2):page.locator('#east').click()
        samples.append(snap('east',90))
        for n in range(2):page.locator('#east').click()
        samples.append(snap('south',180))
        for n in range(2):page.locator('#east').click()
        samples.append(snap('west',270))
        for n in range(4):page.keyboard.press('ArrowUp')
        samples.append(snap('ceiling',270,40))
        page.locator('#closeup').click();samples.append(snap('zoom',270,40,62/1.2))
        page.locator('#home').click();samples.append(snap('reset',0))
        assert samples[0]['sha_canvas']==samples[-1]['sha_canvas']
        page.mouse.move(440,234);page.mouse.down();page.mouse.move(280,299);page.mouse.up();wait()
        assert page.locator('#dir').text_content()[-4:-1]!='000'
        page.keyboard.press("r");page.set_viewport_size({'width':390,'height':840})
        samples.append(snap('portrait',0))
        page.locator('#screen').click();assert page.evaluate("document.body.classList.contains('hidden')")
        page.keyboard.press('h');assert not page.evaluate("document.body.classList.contains('hidden')")
        b.close()
    assert not errors and not requests,(errors,requests)
    return dict(source_sha256=hashlib.sha256(raster).hexdigest(),html_sha256=hashlib.sha256(web.read_bytes()).hexdigest(),
        browser=v,offline=True,width=w,height=h,drag=True,portrait=True,keyboard=True,toggle_toolbar=True,external_requests=0,
        comparison='Nearest texel sampled along independent 3D rays vs WebGL projected colors. Monoscopic only.',poses=samples)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--pano',type=Path,default=base/'deliver/Proof/TC_21_360.png')
    p.add_argument('--web',type=Path,default=base/'deliver/Observatory360.html')
    p.add_argument('--out',type=Path)
    q=p.parse_args()
    print(json.dumps(validate(q.pano,q.web,q.out),indent=2))
