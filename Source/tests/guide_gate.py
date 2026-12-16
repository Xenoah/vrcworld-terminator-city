"""Exercise actual navigation controls from a locally served folder or extracted release."""
import argparse,functools,hashlib,json,os,sys,threading
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(directory,*,out=None,draft=False):
    if out:out.mkdir(parents=True,exist_ok=True)
    errors=[];requests=[];views=[]
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=directory))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url='http://127.0.0.1:%d/'%server.server_port
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),headless=True,
              args=['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--no-sandbox'])
        v=b.version
        page=b.new_page()
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.on('console',lambda e:errors.append(e.text[:240]) if e.type=='error' else None)
        page.on('request',lambda r:requests.append(r.url) if r.url.startswith('http') else None)
        page.goto(url+'START.html',wait_until='load')
        links=page.eval_on_selector_all('a','els=>els.map(e=>e.getAttribute("href"))')
        if not draft:
            assert all(not s.startswith(('/','..')) and (directory/s).is_file() for s in links),links
        seq=page.evaluate('stops.map(s=>s.n)')
        assert sorted(seq)==list(range(1,14)),seq
        def active():
            return int(page.locator('g[aria-pressed=true]').get_attribute('data-no'))
        def verify(n):
            assert active()==n
            page.wait_for_function('document.getElementById("photo").complete')
            u=page.eval_on_selector('#photo','img=>[img.src,img.naturalWidth,img.naturalHeight]')
            assert u==[url+'Views/shot%d.png'%(n-1),1600,900],u
            assert page.locator('#picture').get_attribute('href')=='Views/shot%d.png'%(n-1)
        for w,h in [(1440,960),(1024,768),(820,820),(390,845),(320,626)]:
            page.set_viewport_size(dict(width=w,height=h))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            verify(1)
            if out:page.screenshot(path=str(out/('guide-%d.png'%w)),full_page=True)
            boxes=page.eval_on_selector_all('#stops .ring','els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})')
            assert len(boxes)==13
            for i,(x,y,a,d) in enumerate(boxes):
                assert x>0 and x+a<w
                for X,Y,A,D in boxes[:i]:
                    assert (x-X)**2+(y-Y)**2>=(a+A)**2/4
            views.append(dict(viewport=[w,h],smallest_visible_marker_px=round(min(b[2] for b in boxes),2)))
        page.set_viewport_size(dict(width=1360,height=900))
        for n in reversed(seq):
            page.locator(f'[data-no="{n}"] .ring').click(position={'x':4,'y':12})
            verify(n)
        for i in range(len(seq)):
            page.locator('#next').click()
            verify(seq[(i+1)%len(seq)])
        page.keyboard.press('ArrowLeft');verify(seq[-1])
        page.keyboard.press('ArrowRight');verify(1)
        page.locator('[data-no="12"]').focus()
        page.keyboard.press('Enter');verify(12)
        page.locator('#back').click();verify(11)
        if out:page.screenshot(path=str(out/'guide-11.png'),full_page=True)
        if not draft:
            page.locator('#walk').click()
            page.wait_for_function('window.tc!=null',timeout=120000)
            page.wait_for_function('tc.time>.05',timeout=120000)
            page.keyboard.press('Space')
            assert page.evaluate('tc.views.length')==len(seq)
            ok=page.evaluate('tc.legal(tc.foot.x,tc.foot.z)')
            assert ok
            page.go_back()
            page.wait_for_selector('#walk')
        assert all(r.startswith(url) for r in requests)
        b.close()
    server.shutdown();server.server_close()
    assert not errors,errors
    return dict(guide_sha256=digest(directory/'START.html'),browser=v,draft=draft,external_requests=0,
       preset_images=[digest(directory/f'Views/shot{n}.png') for n in range(13)],arrows=True,keyboard=True,
       local_links=None if draft else len(links),walk_opened=None if draft else ok,dimensions=views,errors=errors)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',nargs='?',type=Path,default=Path(__file__).resolve().parents[1]/'deliver')
    p.add_argument('--out',type=Path);p.add_argument('--draft',action='store_true');q=p.parse_args()
    print(json.dumps(run(q.directory,draft=q.draft,out=q.out),indent=2))
