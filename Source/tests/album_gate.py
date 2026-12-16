"""Verify selected Cycles frames, captions and private local image paths."""
import argparse,functools,hashlib,json,os,sys,threading
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
def check(folder,dest=None):
    album=folder/'Cycles'
    if dest:dest.mkdir(exist_ok=True,parents=True)
    shots=json.loads((album/'Cycles.json').read_text())
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=folder))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base='http://127.0.0.1:%d/'%server.server_port
    errors=[];requests=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
        version=b.version;page=b.new_page(viewport=dict(width=1280,height=912))
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:requests.append(r.url) if r.url.startswith('http') else None)
        page.goto(base+'START.html',wait_until='load')
        page.locator('a[href="Cycles/index.html"]').click()
        page.wait_for_load_state('load')
        assert page.url==base+'Cycles/index.html',page.url
        links=page.eval_on_selector_all('a','els=>els.map(a=>a.href)')
        assert all(u.startswith(base) and (folder/u.split('#')[0][len(base):]).is_file() for u in links)
        for width,height in [(320,680),(768,820),(1280,912)]:
            page.set_viewport_size(dict(width=width,height=height))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            if dest:page.screenshot(path=str(dest/f'album-{width}.png'))
            jpgs=page.eval_on_selector_all('figure img','els=>els.map(e=>[e.getAttribute("src"),e.naturalWidth,e.naturalHeight,e.alt])')
            assert len(jpgs)==len(shots)
            for (img,w,h,title),meta in zip(jpgs,shots):
                assert (img,w,h)==(meta['filename'],meta['width'],meta['height']) and title
                assert hashlib.sha256((album/img).read_bytes()).hexdigest()==meta['sha256']
                assert int(meta['samples'])>0 and meta['engine']=='Cycles CPU'
                fragment='p'+str(meta['view'])
                page.locator('.index a[href="#'+fragment+'"]').click()
                assert page.url.endswith('#'+fragment)
                assert page.locator('#'+fragment+' h2').text_content()==title
                page.locator('#'+fragment+' a[href="#top"]').click()
        b.close()
    server.shutdown();server.server_close()
    assert not errors and all(r.startswith(base) for r in requests)
    return dict(browser=version,index_sha=hashlib.sha256((album/'index.html').read_bytes()).hexdigest(),
        widths=[320,768,1280],links=len(links),navigations=3*len(shots),external_requests=0,titles=[v[-1] for v in jpgs],errors=errors)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('--out',type=Path)
    x=p.parse_args();print(json.dumps(check(x.folder,x.out),ensure_ascii=False,indent=2))
