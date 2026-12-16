"""Open both shipped media links like a visitor. Serve a private test copy over loopback only."""
import json,sys,os,functools,threading,hashlib
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
class Local(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
    def handle(self):
        try:return super().handle()
        except (BrokenPipeError,ConnectionResetError):pass
def inspect(folder):
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Local,directory=folder))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{server.server_port}/"
    errors=[];requests=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),headless=True,
                          args=['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--no-sandbox'])
        page=b.new_page(viewport={'width':800,'height':450})
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.on('request',lambda req:requests.append(req.url) if req.url.startswith('http') else None)
        page.goto(base+'START.html')
        page.locator('a[href$="Observatory360.html"]').click()
        page.wait_for_function('document.getElementById("load").hidden',timeout=40000)
        page.locator('#east').click()
        page.wait_for_function('document.getElementById("dir").textContent.endsWith("045°")')
        page.go_back()
        page.wait_for_selector('#film')
        codec=page.evaluate('''document.createElement('video').canPlayType('video/mp4;codecs="avc1.64001f"')''')
        print('Codec:',codec,file=sys.stderr)
        if codec:
            page.locator('#film').click()
            page.wait_for_selector('video',timeout=30000)
            page.evaluate("""async()=>{const v=document.querySelector('video');v.muted=true;await v.play()}""")
            page.wait_for_function('document.querySelector("video").currentTime>1.25',timeout=45000)
            video=page.evaluate("""()=>{const v=document.querySelector('video');v.pause();return {
                 width:v.videoWidth,height:v.videoHeight,duration:v.duration,position:v.currentTime,
                 decodedFrames:v.getVideoPlaybackQuality().totalVideoFrames,readyState:v.readyState,error:v.error
            }}""")
            assert not video['error'] and video['decodedFrames']>0 and video['duration']==54
        else:video=None
        assert not errors and all(req.startswith(base) for req in requests),errors
        v=b.version;b.close()
    server.shutdown();server.server_close()
    return dict(html_sha256=hashlib.sha256((folder/'START.html').read_bytes()).hexdigest(),browser=v,
                pano_turned_45=True,video=video,native_mp4_support=codec,errors=errors,external_requests=0)
if __name__=='__main__':print(json.dumps(inspect(Path(sys.argv[1])),indent=2))
