"""Verify GitHub archive and distribution checksums, Windows-safe names, local links and nested package bytes.
Run with  python Source/tests/archive.py path/to/vrcworld-terminator-city-main.zip
"""
import posixpath,argparse,hashlib,io,json,re,tarfile,unicodedata,zipfile
from pathlib import Path,PurePosixPath
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
def sha(data):return hashlib.sha256(data).hexdigest()
def canonical(name):
    path=PurePosixPath(name)
    assert str(path)==name and '..' not in path.parts and not path.is_absolute()
    for part in path.parts:
        assert not re.search(r'[:\\"*?<>|\x00-\x1f]',part) and not part.endswith((' ','.')) and not part.startswith('.'),part
        assert not re.match(r'^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)',part,re.I),part
        assert len(part.encode('utf-16-le'))//2<=255
    return unicodedata.normalize('NFC',name).casefold()
class Anchors(HTMLParser):
    def __init__(self):super().__init__();self.urls=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('a','img','source','video','script','link'):
            for k,v in attrs:
                if k in ('href','src') and v:self.urls.append(v)
def check(path):
    with zipfile.ZipFile(path) as z:
        if not __debug__: raise RuntimeError('Verification needs Python without -O')
        raw=z.namelist()
        root='' if 'SHA256SUMS.txt' in raw else next(n[:-len('SHA256SUMS.txt')] for n in raw if n.endswith('/SHA256SUMS.txt'))
        assert not root or (root.count('/')==1 and canonical(root[:-1]))
        assert all(n.startswith(root) for n in raw)
        files=[i for i in z.infolist() if not i.is_dir()]
        assert all(i.external_attr>>28 in (0,8) for i in files)
        names=[i.filename[len(root):] for i in files if i.filename[len(root):] not in ('.gitattributes','.gitignore')]
        datafiles={n for n in names if n!='SHA256SUMS.txt'}
        assert len({canonical(n) for n in names})==len(names)
        def item(name):return z.read(root+name)
        longest=max(names,key=len)
        hashes=[line.split('  ',1) for line in item('SHA256SUMS.txt').decode().splitlines()]
        assert len(hashes)==len(datafiles) and set(n for h,n in hashes)==datafiles
        count=0;external=0
        for digest,name in hashes:
            data=item(name)
            assert digest==sha(data)
            if name.endswith('.md'):links=re.findall(r'\]\(([^)]+)\)',data.decode())
            elif name in ('START.html','Cycles/index.html'):
                parser=Anchors();parser.feed(data.decode());links=parser.urls
            else:continue
            for link in links:
                v=urlsplit(link)
                if v.scheme in ('http','https'):
                    external+=1
                    assert name.endswith('.md'),link
                elif v.scheme=='data':continue
                else:
                    assert not v.scheme and not v.netloc
                    wanted=posixpath.normpath((PurePosixPath(name).parent/unquote(v.path)).as_posix()) if v.path else name
                    assert canonical(wanted)
                    assert wanted in datafiles or any(n.startswith(wanted+'/') for n in datafiles),(name,wanted)
                    count+=1
        members={}
        with tarfile.open(fileobj=io.BytesIO(item('TerminatorCity.unitypackage')),mode='r:gz') as package:
            for f in package:
                assert f.isfile() or f.isdir()
                if f.isdir():continue
                uid,kind=f.name.strip('/').split('/')
                assert re.fullmatch('[a-f0-9]{32}',uid) and kind in {'pathname','asset','asset.meta'}
                assert kind not in members.setdefault(uid,{})
                members[uid][kind]=package.extractfile(f).read()
        matched=set()
        for uid,record in members.items():
            key=record['pathname'].decode().strip()
            assert key.startswith('Assets/TerminatorCity') and canonical(key)
            assert re.search(('^guid: '+uid+'$').encode(),record['asset.meta'],re.M)
            for field,n in [('asset.meta',key+'.meta'),('asset',key)]:
                if field in record:
                    assert n not in matched and n in datafiles and sha(record[field])==sha(item(n)),n
                    matched.add(n)
                else:assert field=='asset' and b'folderAsset: yes' in record['asset.meta']
        assert matched=={n for n in datafiles if n.startswith('Assets/')}
        return dict(file_sha256=sha(path.read_bytes()),zip_entries=len(raw),checked_entries=len(names),uncompressed=sum(i.file_size for i in z.infolist()),
            size=path.stat().st_size,sha256_matches=len(hashes),casefold_unique=True,largest_relative_path=longest,
            utf16_units_longest_path=max(len(n.encode('utf-16-le'))//2 for n in names),
            matched_local_links=count,external_doc_links_unread=external,unitypackage_records=len(members),identical_assets=len(matched),active_scene=next(n for n in names if n.endswith('.unity')))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('archive',type=Path)
    print(json.dumps(check(p.parse_args().archive),indent=2))
