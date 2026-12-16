"""Play the distributed walking logic with simulated arrow and W key holds along the map.
This is a fixed-step movement test only. It does not measure rendering speed.
"""
from pathlib import Path
import sys,hashlib,json,os,argparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
js=r'''({points,fast,maxDt,irregular,backwards})=>{
  const hit=(code,down)=>window.dispatchEvent(new KeyboardEvent(down?'keydown':'keyup',{code,key:code==='KeyW'?'w':code}));
  const shift='ShiftLeft';
  let steps=0,pathLength=0,lowest=0,highest=0,peakError=0,peakRise=0,duration=0;
  let yaw=0,angleDistance=0;
  // "1" restores the public first preset, facing down the Z axis.
  for(const e of ['keydown','keyup'])window.dispatchEvent(new KeyboardEvent(e,{key:'1',code:'Digit1'}));
  function hold(key,sec){
    hit(key,true);duration+=sec;
    while(sec>1e-10){
      const dt=Math.min(sec,maxDt*(irregular?[.9,.29,.63,.51,1,.22][steps%6]:1));
      const before=tc.foot.clone();
      const pos=tc.step(dt);
      if(!tc.legal(pos[0],pos[2]))throw Error("outside walkable region");
      lowest=Math.min(lowest,pos[1]);highest=Math.max(highest,pos[1]);
      peakRise=Math.max(peakRise,Math.abs(pos[1]-before.y));
      pathLength+=before.distanceTo(tc.foot);steps++;sec-=dt;
    }
    hit(key,false);
  }
  const arrivals=[];
  if(backwards)points.reverse();
  if(fast)hit(shift,true);
  for(const [x,z] of points.slice(1)){
    let dx=x-tc.foot.x,dz=z-tc.foot.z,goal=Math.atan2(-dx,-dz);
    let delta=Math.atan2(Math.sin(goal-yaw),Math.cos(goal-yaw));
    hold(delta>0?'ArrowLeft':'ArrowRight',Math.abs(delta)/1.28);
    angleDistance+=Math.abs(delta);yaw+=delta;
    hold('KeyW',Math.hypot(dx,dz)/(fast?3.6:1.7));
    const err=Math.hypot(x-tc.foot.x,z-tc.foot.z);
    if(err>.001)throw Error('Missed endpoint '+[x,z]+' by '+err+'m');
    peakError=Math.max(peakError,err);
    arrivals.push(Number(pathLength.toFixed(3)));
  }
  if(fast)hit(shift,false);
  return {steps,arrivals,backwards,fast,maxDt,irregular,peakError,peakRise,duration,lowest,highest,pathLength};
}'''
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(file,route):
    plan=json.loads(route.read_text())
    requests=[];errors=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),headless=True,
            args=['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--no-sandbox'])
        browser=b.version
        page=b.new_page(viewport=dict(width=480,height=270),offline=True)
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('request',lambda r:requests.append(r.url) if r.url.startswith('http') else None)
        page.goto('about:blank#test')
        page.set_content(file.read_text(),wait_until='domcontentloaded',timeout=90000)
        page.wait_for_function('window.tc!=null',timeout=120000)
        assert page.evaluate('tc.views.length')==len(plan['stops'])
        results=[]
        for fast,dt,vary,reverse in [(False,1/60,False,False),(True,.065,False,False),(True,.065,True,True),(False,1/90,False,True)]:
            case=page.evaluate(js,dict(points=plan['route'],fast=fast,maxDt=dt,irregular=vary,backwards=reverse))
            assert abs(case['lowest']+2.6)<.001 and abs(case['highest'])<.001
            assert abs(case['pathLength']-plan['total_m'])<.1
            assert case['peakRise']<.16
            results.append(case)
        b.close()
    assert not errors and not requests,(errors,requests)
    return dict(browser=browser,sha_html=sha(file),sha_map_data=sha(route),
        test='Offline full preview. Keyboard events and tc.step with fixed or varied dt. Outer loop 4 passes. No graphics frame timing or Unity runtime test.',
        total_distance_m=round(sum(r['pathLength'] for r in results),3),steps=sum(r['steps'] for r in results),
        max_endpoint_error_m=max(r['peakError'] for r in results),closed_walks=results)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--web',type=Path,default=root/'deliver/TerminatorCity.html')
    p.add_argument('--route',type=Path,default=root/'working/route-check.json')
    opt=p.parse_args();print(json.dumps(run(opt.web,opt.route),indent=2))
