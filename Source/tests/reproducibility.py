"""Read-only archive comparison after running the regeneration procedures.
Usage: python tests/reproducibility.py unpacked_folder --from-blend path --from-recipes path
Each path is a separate Source directory after a rebuild. The first needs Unity output.
"""
from pathlib import Path
import argparse,hashlib,json
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tree(p):
    values={f.relative_to(p).as_posix():digest(f) for f in sorted(p.rglob('*')) if f.is_file()}
    return dict(entries=len(values),sha256=hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest())
def compare(root,a,b):
    source=tree(root/'Assets')
    checked=[dict(origin=origin,**tree(path)) for origin,path in [('unpacked',root/'Assets'),('master',a/'staging/Assets'),('from_empty_blender',b/'staging/Assets')]]
    assert all(item['sha256']==source['sha256'] for item in checked)
    pairs={'unitypackage':[root/'TerminatorCity.unitypackage',a/'deliver/TerminatorCity.unitypackage',b/'deliver/TerminatorCity.unitypackage'],
        'html':[root/'Preview/TerminatorCity.html',b/'deliver/TerminatorCity.html'],
        'glb':[root/'Exchange/TerminatorCity.glb',b/'working/glb/TerminatorCity.glb']}
    for items in pairs.values():assert len(set(map(digest,items)))==1
    one=json.loads((root/'Checks/blender-check.json').read_text())
    two=json.loads((a/'working/blender-check.json').read_text())
    three=json.loads((b/'working/blender-check.json').read_text())
    assert one==two
    assert all(one[key]==three[key] for key in one if key!='sha256')
    assert digest(a/'working/authored.json')==digest(b/'working/authored.json')
    assert digest(a/'working/world.bin')==digest(b/'working/world.bin')
    assert digest(a/'working/runtime/world.bin')==digest(b/'working/runtime/world.bin')
    record=dict(assets=checked,matching_outputs={item:dict(matched_files=len(paths),sha256=digest(paths[0])) for item,paths in pairs.items()},
      source_blend=one['sha256'],new_blend=three['sha256'],blender_version=one['blender'],
      evaluated_object_counts_equal=True,rig_json_sha256=digest(a/'working/authored.json'),
      canonical_geometry_sha256=digest(a/'working/world.bin'),runtime_geometry_sha256=digest(a/'working/runtime/world.bin'),
      note='Fresh Blender saves embed session-specific state. Compare evaluated data and finished files, not the serialized .blend container.')
    return record
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--from-blend',type=Path,required=True);p.add_argument('--from-recipes',type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(compare(args.root,args.from_blend,args.from_recipes),indent=2))
