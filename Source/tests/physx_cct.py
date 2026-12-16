"""Run an independent CPU PhysX capsule controller against the distributed Unity boxes.
From extracted Source:
npm install --prefix working/physics --ignore-scripts --no-save physx-js-webidl@2.9.1
python tests/physx_cct.py ../Assets/TerminatorCity ../Checks/route-check.json
The external engine is used as a test dependency only, not included in the ZIP.
"""
from pathlib import Path
import os,sys,json,hashlib,threading,functools,argparse
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from check_unity import array,documents
from scipy.spatial.transform import Rotation
import numpy as np
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def extract(root,route_path):
    doc=documents(root/'TerminatorCity.unity')
    route=json.loads(route_path.read_text())
    assert route['geometry_sha256']==sha(root/'TerminatorCity.unity')
    def get(ref):return doc[ref['fileID']][1]
    def transform(c):return get(get(c['m_GameObject'])['m_Component'][0]['component'])
    def world(t):
        assert np.allclose(array(t['m_LocalScale']),1.)
        p=array(t['m_LocalPosition'])
        r=Rotation.from_quat(array(t['m_LocalRotation'],'xyzw'))
        if not t['m_Father']['fileID']:return p,r
        x,q=world(get(t['m_Father']))
        return x+q.apply(p),q*r
    boxes=[]
    for kind,c in doc.values():
        if kind=='MonoBehaviour' and 'spawns' in c:spawn=world(get(c['spawns'][0]))[0]
        if kind!='BoxCollider':continue
        assert c['m_Enabled'] and not c['m_IsTrigger']
        p,r=world(transform(c))
        actor=p+r.apply(array(c['m_Center']))
        half=array(c['m_Size'])*.5
        assert (half>0).all()
        boxes.append(dict(label=get(c['m_GameObject'])['m_Name'],c=actor.tolist(),h=half.tolist(),q=r.as_quat().tolist()))
    assert len(boxes)==110
    path=[[x,-z] for x,z in route['route']]
    assert abs(spawn[0]-path[0][0])+abs(spawn[2]-path[0][1])<1.e-6 and path[0]==path[-1]
    return dict(boxes=boxes,path=path,spawn=spawn.tolist(),scene=route['geometry_sha256'],guide=sha(route_path))
script=r'''async ({boxes,path,spawn})=>{
  const {default:init}=await import('./physx-js-webidl.mjs')
  const P=await init()
  const T=P.PxTopLevelFunctions.prototype
  const v=P.PHYSICS_VERSION
  const allocator=new P.PxDefaultAllocator()
  const errors=new P.PxDefaultErrorCallback()
  const foundation=T.CreateFoundation(v,allocator,errors)
  const scale=new P.PxTolerancesScale()
  const sdk=T.CreatePhysics(v,foundation,scale)
  if(!T.InitExtensions(sdk))throw Error('No PhysX extensions')
  const sd=new P.PxSceneDesc(scale)
  sd.gravity=new P.PxVec3(0,-9.81,0)
  sd.cpuDispatcher=T.DefaultCpuDispatcherCreate(0)
  sd.filterShader=T.DefaultFilterShader()
  if(!sd.isValid())throw Error('Scene invalid')
  const scene=sdk.createScene(sd),mat=sdk.createMaterial(.55,.48,0)
  for(const {c,h,q} of boxes){
    const p=new P.PxVec3(...c),r=new P.PxQuat(...q)
    const pose=new P.PxTransform(p,r),box=new P.PxBoxGeometry(...h)
    if(!pose.isValid())throw Error('Invalid placement')
    const actor=sdk.createRigidStatic(pose)
    const shape=sdk.createShape(box,mat,true)
    if(!actor.attachShape(shape))throw Error('Shape could not be attached')
    shape.release()
    scene.addActor(actor)
    ;[pose,box,p,r].forEach(x=>P.destroy(x))
  }
  const manager=T.CreateControllerManager(scene,false)
  manager.setPreciseSweeps(true)
  function execute(radius,h,fps,speed,reverse,wall=false){
    const desc=new P.PxCapsuleControllerDesc()
    desc.radius=radius
    desc.height=h-2*radius
    desc.contactOffset=.02
    desc.stepOffset=.20
    desc.slopeLimit=Math.cos(Math.PI/4)
    desc.material=mat
    desc.upDirection=new P.PxVec3(0,1,0)
    desc.position=new P.PxExtendedVec3(spawn[0],spawn[1]+.5*h+.02,spawn[2])
    if(!desc.isValid())throw Error('Capsule invalid')
    const player=manager.createController(desc)
    if(!player.ptr)throw Error('No controller')
    const filters=new P.PxControllerFilters(),move=new P.PxVec3(0,0,0)
    const dt=1/fps
    const where=()=>{const p=player.getFootPosition();return [p.x,p.y,p.z]}
    const step=(x,y,z)=>{
      move.x=x;move.y=y;move.z=z
      const f=player.move(move,1e-6,dt,filters)
      return [f.isSet(P.eCOLLISION_DOWN),f.isSet(P.eCOLLISION_SIDES),f.isSet(P.eCOLLISION_UP)]
    }
    let start=where(),frames=0
    for(let i=1;i<=fps;i++){frames=i;if(step(0,-9.81*dt*dt*i,0)[0])break}
    const landed=where()
    if(Math.abs(landed[1])>.005)throw Error('Missed floor '+JSON.stringify(landed))
    let points=reverse?[...path].reverse():path
    if(wall){
      points=points.slice(0,wall[0]+1)
      const end=points[points.length-1]
      points.push([end[0],end[1]+12*wall[1]])
    }
    let steps=0,supported=0,sides=0,up=0,low=landed[1],high=low,maxDy=0,maxError=0,distance=0
    const arrivals=[]
    let run=0,longest=0
    for(const [x,z] of points.slice(1)){
      const incoming=where(),size=Math.hypot(x-incoming[0],z-incoming[2])
      const blocked=wall && arrivals.length===points.length-2
      const max=blocked?fps*6:Math.ceil(size*fps/speed*1.3)+fps
      for(let i=0;i<max;i++){
        const p=where()
        const dx=x-p[0],dz=z-p[2],dist=Math.hypot(dx,dz)
        if(dist<.002)break
        const amount=Math.min(speed*dt,dist)
        const [down,side,head]=step(dx*amount/dist,-1.5*dt,dz*amount/dist)
        supported+=Number(down);sides+=Number(side);up+=Number(head);steps++
        run=down?0:run+1;longest=Math.max(longest,run)
        const next=where()
        low=Math.min(low,next[1]);high=Math.max(high,next[1])
        maxDy=Math.max(maxDy,Math.abs(next[1]-p[1]))
        distance+=Math.hypot(...p.map((d,k)=>d-next[k]))
        if(size>1.e-6)maxError=Math.max(maxError,Math.abs((x-incoming[0])*(next[2]-incoming[2])-(z-incoming[2])*(next[0]-incoming[0]))/size)
        if(!Number.isFinite(distance)||next[1]<-3.)throw Error('Unsupported '+JSON.stringify(next))
      }
      const finish=where()
      if(!blocked && Math.hypot(x-finish[0],z-finish[2])>=.002)throw Error('Blocked '+JSON.stringify({radius,speed,x,z,finish,sides}))
      arrivals.push(finish)
    }
    const finish=where()
    player.release()
    ;[filters,desc,move].forEach(x=>P.destroy(x))
    return {radius,h,fps,speed,reverse,wall,start,landed,frames,arrivals,steps,supported,sides,up,low,high,maxDy,maxError,distance,longest,finish}
  }
  const loops=[]
  const walls=[]
  for(const [r,h] of [[.29,1.85],[.35,2.15],[.45,2.35]]){
    for(const [fps,speed] of [[90,1.6],[72,3.2],[60,4.]])for(const reverse of [false,true])loops.push(execute(r,h,fps,speed,reverse))
    for(const stop of [[0,1,'Observatory sill'],[5,1,'East overlook guard'],[7,-1,'South deck rail'],[11,-1,'Crater guard']]){
      walls.push(execute(r,h,90,1.6,false,stop))
    }
  }
  manager.release()
  scene.release()
  mat.release()
  T.CloseExtensions()
  sdk.release()
  foundation.release()
  return {v,loops,walls}
}'''
class Served(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        if self.path=='/':
            data=b'<!doctype html><title>PhysX walk test</title><link rel="icon" href="data:,">'
            self.send_response(200);self.send_header('Content-Type','text/html')
            self.send_header('Content-Length',str(len(data)));self.end_headers()
            self.wfile.write(data);return
        super().do_GET()
def main(root,route_path,lib):
    package=json.loads((lib/'package.json').read_text())
    assert package['version']=='2.9.1'
    sample=extract(root,route_path)
    srv=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Served,directory=lib))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    errors=[];outside=[]
    try:
        with sync_playwright() as pl:
            b=pl.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
            page=b.new_page();host='http://127.0.0.1:%d/'%srv.server_port
            page.on('request',lambda r:outside.append(r.url) if not r.url.startswith(host) else None)
            page.on('console',lambda m:errors.append(m.text) if m.type in ('warning','error') else None)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(host)
            raw=page.evaluate(script,sample)
            browser=b.version;b.close()
    finally:srv.shutdown();srv.server_close()
    assert not errors and not outside
    assert raw['v']==0x050c0000 and len(raw['loops'])==18 and len(raw['walls'])==12
    summaries=[];fixtures=[]
    for test in raw['loops']+raw['walls']:
        assert test['frames']>0 and abs(test['start'][1]-.09)<.0001
        assert abs(test['landed'][1])<.005
        assert test['steps']==test['supported'] and test['up']==test['longest']==0
        assert test['maxDy']<.015
        if test['wall']:
            assert test['sides']>100
            k,sign,name=test['wall']
            x,y,z=test['finish']
            stop=z+sign*(test['radius']+.02)
            nearby=[b for b in sample['boxes'] if abs(b['q'][3])>.999999 and abs(x-b['c'][0])<b['h'][0]
                and abs(stop-(b['c'][2]-sign*b['h'][2]))<.001]
            assert len(nearby)==1,(x,y,z,stop,nearby)
            b=nearby[0];face=b['c'][2]-sign*b['h'][2]
            fixtures.append(dict(name=name,collider=b['label'],radius=test['radius'],side_hits=test['sides'],
                                 stop_z=round(z,6),face_z=round(face,6),error_mm=round(abs(stop-face)*1000,5)))
        else:
            points=sample['path'][::-1] if test['reverse'] else sample['path']
            assert len(test['arrivals'])==len(points)-1 and test['sides']==0
            errors=np.array(test['arrivals'])[:,[0,2]]-np.array(points[1:])
            assert np.linalg.norm(errors,axis=1).max()<.002
            assert abs(test['low']+2.6)<.001 and abs(test['high'])<.001
            assert abs(test['distance']-295.7)<.1 and test['maxError']<.002
            summaries.append({k:round(test[k],7) if type(test[k]) is float else test[k]
                          for k in ['radius','h','fps','speed','reverse','frames','steps','supported','sides','up','maxDy','low','high','maxError','distance']})
    return dict(chromium=browser,physx='5.12.0',package=package['version'],package_name=package['name'],
        wasm_sha256=sha(lib/'physx-js-webidl.wasm'),javascript_sha256=sha(lib/'physx-js-webidl.mjs'),
        scene=sample['scene'],route=sample['guide'],script=sha(Path(__file__)),boxes=len(sample['boxes']),spawn=sample['spawn'],
        gravity_m_s2=9.81,contact_offset_m=.02,step_offset_m=.20,slope_limit_deg=45,
        method='Standalone PhysX WASM capsule controller. 110 static Unity boxes. Drop from spawn with gravity. Steer towards successive XZ waypoints and request 1.5 m/s downward displacement during each move for floor contact. No teleports. Separate tests against four guard faces. Fixed time steps, not a display rate. No Unity, avatar, jumping, HMD, or VRChat client.',
        total_route_steps=sum(t['steps'] for t in summaries),route_distance_m=round(sum(t['distance'] for t in summaries),4),
        route_reports=summaries,barrier_tests=fixtures,external_requests=0,errors=[])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('assets',type=Path);p.add_argument('guide',type=Path)
    p.add_argument('--lib',type=Path,default=Path('working/physics/node_modules/physx-js-webidl'))
    q=p.parse_args();print(json.dumps(main(q.assets,q.guide,q.lib),indent=2))
