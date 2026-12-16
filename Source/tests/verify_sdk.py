"""Independent static check of SDK component identities, field names and local links.
Python 3.10+ with PyYAML. Optionally pass a scene and/or a local official SDK pair.
No SDK downloads, installs or account access. Does not run Unity or VRChat.
"""
from pathlib import Path
from zipfile import ZipFile
import argparse, hashlib, re
import yaml

KNOWN = {
    "base": ("da629dd08857007ad8f1dcb26938a17a9d673a74b6a3f664f384f3e17f352171", "VRCCore-Editor.dll", -1427037861, "4ecd63eff847044b68db9453ce219299"),
    "worlds": ("be95c256bd98693cd64e3d5735dbe528f82cdd7f25308e07199350c788417aff", "VRCSDK3.dll", -17141911, "661092b4961be7145bfbe56e1e62337b"),
}
def require(test, description):
    if not test: raise ValueError(description)

def parse(src):
    records={}
    chunks=re.split(r'(?m)^--- !u!(\d+) &(-?\d+)(?: stripped)?\s*$',src)
    for cls, uid, block in zip(chunks[1::3],chunks[2::3],chunks[3::3]):
        fileid=int(uid)
        require(fileid not in records and fileid!=0, f"Duplicate/null local ID {fileid}")
        if int(cls) in (1,4,20,114):
            node=yaml.load(block, Loader=getattr(yaml,'CSafeLoader',yaml.SafeLoader))
            name,props=next(iter(node.items()))
            require({1:"GameObject",4:"Transform",20:"Camera",114:"MonoBehaviour"}[int(cls)]==name, f"Class mismatch {fileid}")
            records[fileid]=name,props
        else:
            records[fileid]=cls,{}
    return records

def pair(records):
    def component(pkg):
        _,_,script,guid=KNOWN[pkg]
        target={"fileID":script,"guid":guid,"type":3}
        matches=[(i,d) for i,(name,d) in records.items() if name=="MonoBehaviour" and d.get("m_Script")==target]
        require(len(matches)==1,f"Expected one {pkg} component with {target}")
        uid,d=matches[0]
        require(d["m_Enabled"],f"{pkg} inactive")
        return uid,d
    mi,m=component("base")
    di,d=component("worlds")
    require(m["m_GameObject"]==d["m_GameObject"],"Descriptor and manager must share a GameObject")
    require(m.get("contentType")==1 and not m.get("blueprintId"),"Expected an unlinked world")
    require(len(d.get("spawns",[]))>=1,"No spawns")
    return mi,m,di,d

def check_scene(src, allow_null_camera=False):
    r=parse(src)
    mi,m,di,d=pair(r)
    def obj(ref,expected):
        uid=ref["fileID"]
        require(uid in r and r[uid][0]==expected, f"Expected {expected} at local reference {uid}")
        return r[uid][1]
    def components(go):
        return [i['component']['fileID'] for i in go["m_Component"]]
    holder=obj(d['m_GameObject'],"GameObject")
    require(holder['m_IsActive'] and {mi,di} <= set(components(holder)), "Back-reference or activity failure on world root")
    for ref in d["spawns"]:
        t=obj(ref,"Transform")
        parent=obj(t["m_GameObject"],"GameObject")
        require(parent["m_IsActive"] and ref['fileID'] in components(parent),"Inactive or unlinked spawn")
        if not t['m_Father']['fileID']:
            require(t["m_LocalPosition"]["y"]>d['RespawnHeightY'],"Spawn below respawn height")
    if d['ReferenceCamera']['fileID'] or not allow_null_camera:
        cam=obj(d["ReferenceCamera"],"GameObject")
        cameras=[r[u][1] for u in components(cam) if r[u][0]=='Camera']
        require(len(cameras)==1 and cameras[0]['m_GameObject']==d["ReferenceCamera"],"Invalid camera reference")
    return mi,m,di,d

def check_archives(base,worlds):
    for pkg,path in (("base",base),("worlds",worlds)):
        expected,dll,_,guid=KNOWN[pkg]
        require(hashlib.sha256(path.read_bytes()).hexdigest()==expected,f"Official 3.10.7 digest mismatch in {pkg}")
        with ZipFile(path) as z:
            meta=z.read("Runtime/VRCSDK/Plugins/"+dll+".meta").decode("utf-8-sig")
            require(f'guid: {guid}' in meta, f"Unexpected {dll} GUID")
            print("PASS",pkg,"3.10.7",expected,dll,guid)
    with ZipFile(worlds) as z:
        for asset in ('Editor/VRCSDK/SDK3/VRCDefaultWorldScene.unity', 'Samples/UdonExampleScene/Prefabs/VRCWorld.prefab'):
            _,m,_,d=check_scene(z.read(asset).decode("utf-8-sig"),asset.endswith('prefab'))
            print("PASS",asset,"VRCSceneDescriptor + PipelineManager, spawn transform and camera reference")
    return m,d

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene",nargs="?",type=Path)
    parser.add_argument("--sdk",nargs=2,type=Path,metavar=("BASE_ZIP","WORLDS_ZIP"))
    parser.add_argument("--fragment",type=Path)
    a=parser.parse_args()
    if not(a.scene or a.sdk or a.fragment):parser.error("Provide a scene, --sdk or --fragment")
    official=check_archives(*a.sdk) if a.sdk else None
    for path,validator in ((a.fragment,lambda src:pair(parse(src))),(a.scene,check_scene)):
        if not path:continue
        _,m,_,d=validator(path.read_text(encoding='utf-8-sig'))
        if official:
            for record,ref in zip((m,d),official):
                require(set(record)<=set(ref),f"Unexpected fields {set(record)-set(ref)}")
        print('PASS',path.name,'component IDs and fields',len(m),len(d),'spawns',len(d['spawns']),'respawn Y',d.get('RespawnHeightY'))
    print('Static YAML checks only. Run Unity, ClientSim and SDK Build & Test separately.')

if __name__=='__main__':main()
