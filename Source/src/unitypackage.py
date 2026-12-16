"""Package the staged Unity files and .meta records without contacting Unity.
Verify every GUID, pathname, byte and folder independently of scene inspection.
Input paths are restricted to this world, with no scripts or external dependencies copied.
"""
from pathlib import Path,PurePosixPath
import hashlib,io,sys,gzip,re,json,tarfile,tempfile,os
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'staging'
PACKAGE=ROOT/'deliver'/'TerminatorCity.unitypackage'
prefix='Assets/TerminatorCity'
def checksum(data):return hashlib.sha256(data).hexdigest()
def metas(path):
    for f in sorted((path/'Assets').rglob('*.meta')):
        entry=f.with_suffix('')
        x=f.read_bytes()
        guid=re.search(rb'(?m)^guid: ([0-9a-f]{32})$',x).group(1).decode('ascii')
        name=entry.relative_to(path).as_posix()
        assert name==prefix or name.startswith(prefix+'/')
        assert entry.exists() and not entry.is_symlink()
        assert entry.is_dir() or entry.suffix in ('.unity','.asset','.shader','.controller','.mat','.anim','.png')
        yield guid,name,x,None if entry.is_dir() else entry.read_bytes()
def create():
    PACKAGE.parent.mkdir(exist_ok=True,parents=True)
    with PACKAGE.open('wb') as outf,gzip.GzipFile(fileobj=outf,filename='',mode='wb',compresslevel=6,mtime=0) as gz,tarfile.open(fileobj=gz,mode='w|',format=tarfile.USTAR_FORMAT) as tar:
        for gid,name,meta,body in metas(SRC):
            d=tarfile.TarInfo(gid+'/')
            d.type=tarfile.DIRTYPE;d.mode=0o755;tar.addfile(d)
            for sub,buf in [('pathname',name.encode('utf8')),('asset.meta',meta),('asset',body)]:
                if buf is None:continue
                file=tarfile.TarInfo(gid+'/'+sub);file.size=len(buf);file.mode=0o644
                tar.addfile(file,io.BytesIO(buf))
def verify(package,source):
    mapped={};lookup=set();folders=0;files=0;payload=0
    with tarfile.open(package,'r:gz') as tar:
        for item in tar:
            aspath=PurePosixPath(item.name);parts=aspath.parts
            assert re.fullmatch(r'[0-9a-f]{32}',parts[0]),item.name
            if item.isdir():
                assert len(parts)==1 and parts[0] not in mapped
                mapped[parts[0]]={}
            else:
                assert item.isfile() and len(parts)==2 and parts[0] in mapped
                gid,leaf=parts
                assert leaf in ('pathname','asset.meta','asset') and leaf not in mapped[gid]
                mapped[gid][leaf]=tar.extractfile(item).read()
    for gid,group in mapped.items():
        path=group['pathname'].decode('utf-8');meta=group['asset.meta']
        assert path not in lookup
        assert path==prefix or path.startswith(prefix+'/')
        assert '..' not in PurePosixPath(path).parts and not os.path.isabs(path)
        lookup.add(path)
        assert ('guid: '+gid+'\n').encode() in meta
        assert (source/(path+'.meta')).read_bytes()==meta
        if 'folderAsset: yes' in meta.decode('utf8'):
            assert (source/path).is_dir() and 'asset' not in group
            folders+=1
        else:
            assert (source/path).read_bytes()==group['asset']
            files+=1;payload+=len(group['asset'])
    original={p.relative_to(source).as_posix() for p in (source/'Assets').rglob('*') if p.suffix!='.meta'}
    assert original==lookup
    assert sum(p.endswith('.unity') for p in lookup)==1
    return dict(file=package.name,sha256=checksum(package.read_bytes()),bytes=package.stat().st_size,
      unique_guids=len(mapped),folders=folders,files=files,payload_bytes=payload,matching_meta_and_assets=True,unity_import='not run')
if __name__=='__main__':
    create()
    info=verify(PACKAGE,SRC)
    print(json.dumps(info,indent=2))
    (ROOT/'working'/'unitypackage-check.json').write_text(json.dumps(info,indent=2))
