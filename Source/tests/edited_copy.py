"""End-to-end authoring exercise using a separate temporary test copy.
From the extracted Source directory:
python tests/edited_copy.py --master ../Blender/TerminatorCity.blend --output working/edit-test
The output directory must not exist. The test copy is never installed or uploaded.
"""
import sys,json,subprocess,argparse,re,hashlib,shutil,os
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve()
FOLDER=HERE.parents[1]
POINT=(66.123,-62.217,9.02)
SIZE=(.342,.561,.217)
COLOR=(55,182,144)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def variant(dest):
    import bpy,bmesh
    from mathutils import Matrix,Vector
    assert not dest.exists()
    scene=bpy.context.scene
    scene.frame_set(1)
    parent=next(o for o in scene.objects if o.get('tc_module')=='lander')
    material=next(m for m in bpy.data.materials if 'tc_mat' in m and json.loads(m['tc_mat'])=='orange').copy()
    tint=material.node_tree.nodes['TC_Tint'].outputs[0]
    tint.default_value=tuple(((v/255+.055)/1.055)**2.4 for v in COLOR)+(1.,)
    shader=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Metallic'].default_value=.56
    shader.inputs['Roughness'].default_value=.29
    mesh=bpy.data.meshes.new('Test plate')
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1.)
    bmesh.ops.scale(bm,vec=Vector(SIZE),verts=bm.verts[:]);bm.to_mesh(mesh);bm.free();mesh.update()
    obj=bpy.data.objects.new('Edit test plate',mesh);mesh.materials.append(material)
    parent.users_collection[0].objects.link(obj);obj.parent=parent
    obj.matrix_basis=parent.matrix_world.inverted()@Matrix.Translation(Vector(POINT))
    bevel=obj.modifiers.new('Edge round','BEVEL');bevel.width=.017;bevel.segments=2
    ob=next(o for o in scene.objects if o.get('tc_name')=='HAB_GrowthHistory' and 'tc_channel' in o)
    assert ob['tc_channel']=='x'
    curve=ob.animation_data.action.fcurves.find('location',index=0)
    start=curve.keyframe_points[0].co.y
    span=max(pt.co.y for pt in curve.keyframe_points)-min(pt.co.y for pt in curve.keyframe_points)
    for key in curve.keyframe_points:
        values=[(pt.x,start+.8*(pt.y-start)) for pt in [key.handle_left,key.co,key.handle_right]]
        key.co=values[1];key.handle_left=values[0];key.handle_right=values[2]
    curve.update()
    scene.frame_set(1)
    result=bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,copy=True,relative_remap=False)
    assert result=={'FINISHED'}
    (dest.parent/'expected.json').write_text(json.dumps(dict(previous_travel=span,target_travel=span*.8)))
def inspect(output,master):
    from check_unity import documents,array
    from PIL import Image
    assets=output/'staging/Assets/TerminatorCity'
    working=output/'working'
    palette=np.array(Image.open(assets/'Maps/palette.png'))
    slots=np.flatnonzero((palette[0,:,:3]==COLOR).all(1))
    assert len(slots)==1,slots
    slot=int(slots[0]);assert np.array_equal(palette[1,slot],[56,29,0])
    clouds=[];triangle_count=0
    for f in (assets/'Meshes').glob('*.asset'):
        txt=f.read_text()
        vertices=bytes.fromhex(re.search('_typelessdata: ([0-9a-f]+)',txt)[1])
        values=np.frombuffer(vertices,'<f4').reshape(-1,10)
        match=np.rint(values[:,9]*128-.5).astype(int)==slot
        if not match.any():continue
        faces=bytes.fromhex(re.search('m_IndexBuffer: ([0-9a-f]+)',txt)[1])
        idx=np.frombuffer(faces,'<u4' if 'm_IndexFormat: 1' in txt else '<u2').reshape(-1,3)
        assert (match[idx].any(1)==match[idx].all(1)).all()
        triangle_count+=int(match[idx].all(1).sum())
        clouds.append(values[match,:3].copy())
    v=np.vstack(clouds)
    center=.5*(v.min(axis=0)+v.max(axis=0));extent=np.ptp(v,axis=0)
    assert triangle_count>12
    assert np.allclose(center,np.array(POINT)[[0,2,1]],atol=2e-5,rtol=0)
    assert np.allclose(extent,np.array(SIZE)[[0,2,1]],atol=2e-5,rtol=0)
    clip=documents(assets/'Motion/Quarters_12s.anim')[7400000][1]
    channel=next(c for c in clip['m_PositionCurves'] if c['path']=='HAB_GrowthHistory')
    x=np.array([array(k['value'])[0] for k in channel['curve']['m_Curve']])
    exp=json.loads((output/'expected.json').read_text())
    assert abs(np.ptp(x)-exp['target_travel'])<.00001
    pixels=palette[0,slot].tolist()
    package=output/'deliver/TerminatorCity.unitypackage'
    check=json.loads((working/'unitypackage-check.json').read_text())
    assert check['sha256']==digest(package)
    return dict(blender=json.loads((working/'blender-check.json').read_text())['blender'],
        original_blend=digest(master),edited_copy=digest(output/'Edit.blend'),exercise_package=digest(package),
        extra_plate_triangles=triangle_count,material=dict(srgb=pixels,metallic=.56,roughness=.29),
        centre_unity_m=center.astype(float).round(5).tolist(),size_unity_m=extent.astype(float).round(5).tolist(),
        chart_initial_span_m=round(exp['previous_travel'],5),chart_revised_span_m=round(float(np.ptp(x)),5),
        note='This separate test variant was not distributed. It was reopened and exported to an isolated Unity asset tree. No Unity Editor was launched.')
def test(master,output):
    master=master.resolve(strict=True);target=output.resolve()
    original=digest(master)
    target.mkdir(exist_ok=False,parents=True)
    shutil.copytree(FOLDER/'src',target/'src',ignore=shutil.ignore_patterns('__pycache__'))
    def run(*cmd):
        print('Testing',*cmd,file=sys.stderr,flush=True)
        with (target/'log.txt').open('a') as out:subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT,cwd=target,env=dict(os.environ,PWD=str(target)),check=True)
    run('blender','-b',master,'-t','2','--python-exit-code','1','--python',HERE,'--','--variant',target/'Edit.blend')
    assert digest(master)==original
    run('blender','-b',target/'Edit.blend','-t','2','--python-exit-code','1','--python',target/'src/blender_export.py')
    assert json.loads((target/'working/blender-check.json').read_text())['sha256']==digest(target/'Edit.blend')
    run(sys.executable,'src/build.py','--shadow','4096','--ao','32')
    run(sys.executable,'src/scatter.py','--samples','96')
    run(sys.executable,'src/optics.py','--samples','2')
    for name in ('runtime','unity','unitypackage'):run(sys.executable,'src/'+name+'.py')
    run(sys.executable,HERE.parent/'check_unity.py','staging/Assets/TerminatorCity')
    report=inspect(target,master)
    assert report['original_blend']==original
    print(json.dumps(report,indent=2))
if __name__=='__main__':
    if '--' in sys.argv and '--variant' in sys.argv:
        variant(Path(sys.argv[sys.argv.index('--variant')+1]))
    else:
        p=argparse.ArgumentParser()
        p.add_argument('--master',type=Path,required=True)
        p.add_argument('--output',type=Path,required=True)
        q=p.parse_args();test(q.master,q.output)
