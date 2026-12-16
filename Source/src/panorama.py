"""Embed an unmodified 2:1 Blender panorama into a self-contained camera viewer."""
from pathlib import Path
from PIL import Image
import argparse,base64,hashlib,json
base=Path(__file__).resolve().parents[1]
def build(src,dest):
    with Image.open(src) as im:
        w,h=im.size
        assert w==2*h and im.format=='PNG'
        im.verify()
    html=(base/'src/panorama.html').read_text()
    assert html.count('IMAGE_DATA')==1
    data=src.read_bytes()
    out=html.replace('IMAGE_DATA',base64.b64encode(data).decode())
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(out)
    print(json.dumps(dict(source=src.name,projection='equirectangular',eyes=1,width=w,height=h,source_sha256=hashlib.sha256(data).hexdigest(),html_sha256=hashlib.sha256(dest.read_bytes()).hexdigest()),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,default=base/'deliver/Proof/TC_21_360.png')
    p.add_argument('--out',type=Path,default=base/'deliver/Observatory360.html')
    opt=p.parse_args()
    build(opt.input,opt.out)
