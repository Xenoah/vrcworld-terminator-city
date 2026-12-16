"""Exercise the same HTML bytes served from an ephemeral local address and loaded offline."""
import os,time,threading,json,tempfile,functools,sys,platform,argparse,hashlib
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from pathlib import Path
home=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
def gate(file):
    errors=[];requests=[];timing=[]
    w=800;h=450
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=file.parent))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    url=f'http://127.0.0.1:{server.server_port}/'+file.name
    with sync_playwright() as play:
        b=play.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),headless=True,args=['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--no-sandbox'])
        version=b.version
        page=b.new_page(viewport={'width':w,'height':h})
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda s:errors.append(s.text[:500]) if s.type=='error' else None)
        page.on('request',lambda r:requests.append(r.url[:200]) if r.url.startswith('http') else None)
        page.goto(url,wait_until='domcontentloaded',timeout=90000)
        page.wait_for_function('window.tc!=null',timeout=90000)
        page.wait_for_function('window.tc.time>.02',timeout=90000)
        page.keyboard.press('Space')
        p0=page.evaluate('tc.time');page.evaluate('tc.frame(tc.time,0)')
        assert page.evaluate('tc.time')==p0
        tour=page.evaluate('''()=>{
          const home=tc.foot.toArray(),at=tc.time;
          const button=document.querySelector('#tour');button.click();
          const started=tc.touring;
          const entries=tc.film.slice(0,-1).map(([t,name],i)=>{
             const q=tc.plan(t),p=tc.plan(tc.film[i+1][0]-.001);
             if(q.i!==i||q.label!==name||p.i!==i||!p.p.every(Number.isFinite))throw new Error('shot mismatch '+i);
             return q.label
          });
          button.click();
          return {starts:started,shots:entries,duration:tc.endTime,restored:!tc.touring&&tc.time===at&&tc.foot.toArray().every((x,i)=>Math.abs(x-home[i])<1e-6)};
        }''')
        assert tour['starts'] and tour['restored'] and len(tour['shots'])>=10 and tour['duration']==54
        gpu=page.evaluate("()=>{const gl=tc.renderer.getContext();return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)}")
        assert page.evaluate('tc.legal(tc.foot.x,tc.foot.z)')
        page.keyboard.down('s')
        trail=page.evaluate('Array.from({length:535},()=>tc.step(0.05))')
        page.keyboard.up('s')
        assert 36.15<trail[-1][2]<36.7,trail[-1]
        page.keyboard.down('w')
        back=page.evaluate('Array.from({length:545},()=>tc.step(0.05))')
        page.keyboard.up('w')
        assert -4.11<back[-1][2]<-3.60,back[-1]
        spot=[]
        for i in range(9):
            page.keyboard.press(str(i+1));spot.append(page.evaluate('tc.legal(tc.foot.x,tc.foot.z)'))
        spot.extend(page.evaluate('tc.views.slice(9).map(v=>tc.legal(v[0][0],v[0][2]))'))
        assert all(spot),spot
        page.evaluate('tc.frame(1,10)')
        page.keyboard.down('w')
        descent=page.evaluate('Array.from({length:290},()=>tc.step(.05))')
        page.keyboard.up('w')
        assert abs(descent[-1][1]+2.6)<1e-5 and 54<descent[-1][2]<54.8,descent[-1]
        page.keyboard.down('s')
        climb=page.evaluate('Array.from({length:290},()=>tc.step(.05))')
        page.keyboard.up('s')
        assert abs(climb[-1][1])<1e-5 and 30<climb[-1][2]<31,climb[-1]
        page.locator('#next').click()
        page.locator('#prev').click()
        def frame(t):
            stats=page.evaluate('''t=>{
                let start=performance.now();let r=tc.frame(t,0);
                let gl=tc.renderer.getContext(),pix=new Uint8Array(4);gl.readPixels(20,20,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pix);
                return {draws:r.calls,triangles:r.triangles,elapsed_ms:performance.now()-start,joints:tc.moving.map(([o,b])=>[o.name,o.position.toArray(),o.quaternion.toArray()])}
            }''',t)
            timing.append({k:v for k,v in stats.items() if k!='joints'});return stats['joints']
        a=frame(0);m=frame(4.71);n=frame(27.85);c=frame(0)
        assert a==c
        changed=[p[0] for p,q,r in zip(a,m,n) if p!=q or p!=r]
        if len(changed)<len(a):
            extras=[frame(t) for t in [8.15,13.44,17.12,23.39,32.42,37.82]]
            changed=[item[0] for i,item in enumerate(a) if any(sample[i]!=item for sample in [m,n]+extras)]
        assert len(changed)==len(a),(len(changed),[p[0] for p in a if p[0] not in changed])
        page.set_viewport_size({'width':428,'height':762})
        page.wait_for_function('document.querySelector("canvas").width===428')
        frame(14)
        assert all(x==url for x in requests),requests
        server.shutdown();server.server_close()
        page.close()
        ctx=b.new_context(offline=True,has_touch=True,viewport={'width':w,'height':h})
        page=ctx.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('about:blank#test')
        page.set_content(file.read_text(),wait_until='domcontentloaded',timeout=90000)
        page.wait_for_function('window.tc!=null',timeout=90000)
        assert page.evaluate("tc.moving.length")==len(changed)
        assert page.evaluate('tc.frame(0,0).triangles')>1000
        stick=page.locator('#stick')
        bounds=stick.bounding_box()
        assert bounds is not None and bounds['width']>=90
        px=bounds['x']+bounds['width']/2;py=bounds['y']+bounds['height']/2
        page.mouse.move(px,py);page.mouse.down();page.mouse.move(px,py+32)
        origin,after=page.evaluate('[tc.foot.z,Array.from({length:12},()=>tc.step(.05))[11][2]]')
        page.mouse.up()
        stop=page.evaluate('tc.step(.05)[2]')
        assert .99<after-origin<1.04 and stop==after
        b.close()
    assert not errors,errors
    return dict(browser=version,renderer=gpu,os=platform.platform(),html_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),external_requests=0,
                local_http='PASS',tour=tour,offline_loaded_html='PASS',direct_file_url='blocked by managed Chromium policy, not tested',
                presets_safe=len(spot),ramp_vertical_m=round(climb[-1][1]-descent[-1][1],4),distance_round_trip_m=round(trail[-1][2]-trail[0][2]+back[0][2]-back[-1][2],3),
                extremes_z=[back[-1][2],trail[-1][2]],moving_joints_observed=changed,rewind_0_4_27_0_equal=True,portrait_resize=True,coarse_pointer_joystick_m=round(after-origin,4),
                frames_800x450=timing[:4],portrait_frame_428x762=timing[-1],performance_note='Chromium software rasterizer. Synchronous readback. Preview render pass only. Not a GPU or VRChat frame rate.',errors=errors)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',nargs='?',type=Path,default=home/'deliver'/'TerminatorCity.html')
    print(json.dumps(gate(p.parse_args().html),indent=2))
