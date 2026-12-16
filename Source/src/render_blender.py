"""Render the actual reopened Blender master in Cycles. No external artwork."""
import bpy,sys,math,os,time,json,argparse
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
p=argparse.ArgumentParser();p.add_argument('--master',default=str(P/'working/TerminatorCity.blend'))
p.add_argument('--views',default='1,2,3,4,5,6,7');p.add_argument('--samples',type=int,default=32)
p.add_argument('--width',type=int,default=1600);p.add_argument('--out',type=Path,default=P/'working/cycles')
p.add_argument('--panorama',action='store_true',help='2:1 full spherical Cycles image')
p.add_argument('--threads',type=int,default=2);p.add_argument('--raw',action='store_true');opt=p.parse_args(args)
opt.out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(opt.master),load_ui=False)
scene=bpy.context.scene
scene.render.resolution_x=opt.width
scene.render.resolution_y=opt.width//2 if opt.panorama else round(opt.width*9/16)
scene.render.resolution_percentage=100;scene.render.engine='CYCLES'
scene.cycles.samples=opt.samples;scene.cycles.use_denoising=not opt.raw
scene.cycles.sample_clamp_indirect=3.5
scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.025
scene.render.threads_mode='FIXED';scene.render.threads=opt.threads
scene.render.use_persistent_data=True;scene.render.image_settings.file_format='PNG'
scene.render.film_transparent=False
scene.world.name='Vacuum';scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=0
cams=sorted([x for x in scene.objects if x.type=='CAMERA'],key=lambda o:o.name)
T=[0,0,0,0,0,29.4,7.5]
def xyz(q):return Vector((q[0],-q[2],q[1]))
def make_camera(title,p,target,fov,t=0):
    data=bpy.data.cameras.new(title)
    data.clip_start=.045;data.clip_end=2200;data.angle=math.radians(fov)
    ob=bpy.data.objects.new(title,data);scene.collection.objects.link(ob)
    ob.location=xyz(p);ob.rotation_euler=(xyz(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    cams.append(ob);T.append(t)
make_camera('08 | Services',(-12.8,-.74,-6.34),(-.5,2.64,-21),78,.4)
make_camera('09 | Route',(-9.6,-.87,-8.94),(1.4,2.06,-21),86,.8)
make_camera('10 | Rim',(-3.,1.85,-5.56),(1.5,1.92,-26),94,1.1)
make_camera('11 | Field team',(10,-.17,-7.14),(-3.04,1.4,-18.47),86,6.34)
make_camera('12 | Arc',(-27,8.137,-15.59),(3,3.11,-44),102,1.7)
make_camera('13 | Chamber',(0,1.62,4.654),(0,1.4,16),89,5.9)
make_camera('14 | Seedlings',(0,1.62,14.6),(4,1.35,16.45),90,7.8)
make_camera('15 | Survey base',(-4.,-.88,53.53),(-16,1.57,28.),84,4)
make_camera('16 | Cabin',(7.6,1.62,-3.41),(14.,1.58,4.86),90)
make_camera('17 | Nursery',(.875,1.53,18.135),(3.35,1.36,15.55),81)
make_camera('18 | Core',(-1.07,-.97,52.73),(-3.63,-1.405,57.03),77.)
make_camera('19 | Dish',(-4.05,-.39,-27.41),(12.59,1.74,-22.77),89,13)
make_camera('20 | Pilot',(34.17,1.57,-22),(-10.,5.6,-29.45),92,3)
make_camera('21 | Terminator City',(.04,1.61,-1.58),(.04,1.61,-31),87,1.4)
make_camera('22 | Ibis 12',(46.90,1.71,39.94),(66.73,3.85,62.3),56)
make_camera('23 | Aerial',(37.9,20.6,42.76),(4.35,7.36,-32.19),79,3.23)
make_camera('24 | Kestrel 06',(-3.518,.146,-13.73),(-2.554,-.24,-13.908),94)
make_camera('25 | Survey tool',(32.19,-.75,-10.68),(29.34,-1.23,-14),91,26.65)
make_camera('26 | Outer transect',(-3.6,-.98,52.77),(-.75,-1.83,64.25),93)
def render(i):
    i-=1
    scene.camera=cams[i]
    frame=1+T[i]*scene.render.fps;scene.frame_set(int(frame),subframe=frame-int(frame))
    if opt.panorama:
        scene.camera.data.type='PANO'
        scene.camera.data.panorama_type='EQUIRECTANGULAR'
    scene.render.filepath=str(opt.out/(('TC_%02d_360.png' if opt.panorama else 'TC_%02d.png')%(i+1)))
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    info={'view':i+1,'frame':round(frame,4),'camera':cams[i].name,'seconds':round(time.monotonic()-t,2),'projection':('equirectangular' if opt.panorama else 'perspective'),'samples':opt.samples,'width':opt.width,'height':scene.render.resolution_y,'denoise':not opt.raw,'Blender':bpy.app.version_string,'engine':'Cycles CPU'}
    print('RENDER_OK',json.dumps(info),flush=True)
    with (opt.out/'render.jsonl').open('a') as f:f.write(json.dumps(info)+'\n')
for i in opt.views.split(','):render(int(i))
