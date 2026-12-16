"""Check deliberate in-memory mutations of the actual scene. No project is changed."""
import sys,re,hashlib
from pathlib import Path
from verify_sdk import check_scene
root=Path(__file__).resolve().parents[1]
path=Path(sys.argv[1]) if len(sys.argv)>1 else root/'staging/Assets/TerminatorCity/TerminatorCity.unity'
data=path.read_bytes();src=data.decode('utf-8-sig')
mi,m,di,d=check_scene(src)
cam=d['ReferenceCamera']['fileID'];spawn=d['spawns'][0]['fileID']
print('SOURCE',path.name,hashlib.sha256(data).hexdigest())
def change(before,after):
    assert src.count(before)==1,before
    return src.replace(before,after)
def reject(label,s):
    try:check_scene(s)
    except ValueError as e:
        print('PASS',label,'rejected',e)
        return
    raise AssertionError(label)
reject('camera type',change('ReferenceCamera: {fileID: %d}'%cam,'ReferenceCamera: {fileID: %d}'%spawn))
block='--- !u!114 &%d\n'%mi
assert src.count(block)==1
reject('missing manager',re.sub(r'(?ms)^'+re.escape(block)+r'.*?(?=^--- !u!|\Z)','',src))
reject('duplicate file ID',change(block,'--- !u!114 &%d\n'%di))
reject('spawn type',change('spawns:\n  - {fileID: %d}'%spawn,'spawns:\n  - {fileID: %d}'%cam))
reject('already linked',change('  blueprintId:\n','  blueprintId: local-negative-control\n'))
reject('respawn height',change('RespawnHeightY: -12','RespawnHeightY: 1'))
reject('bad descriptor GUID',change(d['m_Script']['guid'],'00000000000000000000000000000000'))
check_scene(change('RespawnHeightY: -12','RespawnHeightY: -11'))
print('PASS valid height -11 accepted')
assert path.read_bytes()==data
