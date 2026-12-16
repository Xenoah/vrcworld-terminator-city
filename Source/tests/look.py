from playwright.sync_api import sync_playwright
from pathlib import Path
import io,os,sys,argparse,json,time
from PIL import Image
home=Path(__file__).resolve().parents[1]
def view(play,source='deliver/TerminatorCity.html',w=1280,h=720,args=None):
    b=play.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),headless=True,args=['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--no-sandbox']+(args or []))
    page=b.new_page(viewport={'width':w,'height':h})
    page.on('pageerror',lambda e:print('page error',e,flush=True))
    page.on('console',lambda s:print(s.type,s.text[:1500],flush=True) if s.type in ['error','warning'] else None)
    page.goto('about:blank#test')
    page.set_content((home/source).read_text(),wait_until='domcontentloaded',timeout=90000)
    page.wait_for_function('window.tc!=null',timeout=90000)
    page.add_style_tag(content='#nav,#hud{display:none!important}')
    return b,page
def render(page,path,t=0,index=0,p=None,target=None,fov=55):
    import base64
    start=time.monotonic()
    stats,raw=page.evaluate('''args=>{const info=tc.frame(...args);return [info,document.querySelector('canvas').toDataURL('image/png').split(',')[1]]}''',[t,index,p,target,fov])
    path.write_bytes(base64.b64decode(raw))
    print(path.name,'draws',stats['calls'],'tris',stats['triangles'],'elapsed',round(time.monotonic()-start,2),flush=True)
    return stats
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--width',type=int,default=1280);a.add_argument('--height',type=int,default=720)
    a.add_argument('--indices',type=str,default='0,1,2,3,4,5,6,7');a.add_argument('--t',type=float,default=0)
    a.add_argument('--out',default='working/caps')
    opt=a.parse_args();dest=home/opt.out;dest.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as pl:
        b,page=view(pl,w=opt.width,h=opt.height)
        for i in map(int,opt.indices.split(',')):
            render(page,dest/f'shot{i}.png',opt.t,i)
        b.close()
