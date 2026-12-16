"""Bundle completed, original Blender Cycles frames and a small local viewing index.
Usage: python src/album.py --out deliver/Catalogue deliver/Proof deliver/Detail
"""
import sys,json,hashlib,shutil,html,argparse
from pathlib import Path
from PIL import Image
here=Path(__file__).resolve().parent
records={
    1: ('展望回廊','窓越しに見える保守車、通信アンテナ、その奥の地球。'),
    23:('居住区を上空から','手前に与圧棟、奥に都市の中枢部。外側の歩廊をたどると、通信局の側面へ出られます。'),
    6: ('試料搬送室 E2','居住区に戻る試料の搬送台と、室内の圧力を示す指針。'),
    8: ('保守車線','地表近くから見上げる保守車と通信塔。'),
    3: ('HAB 03','窓から差し込む光と、テーブルを囲む談話席。'),
    14:('水耕栽培室','生育を記録する表示器と、栽培棚の照明。'),
    25:('点検のための停車','Kestrel 06 の前面アームと月面を照らすセンサー。'),
    24:('操縦席','機体の内側から、運転用パネルと車道を見下ろします。'),
    22:('Ibis 12','補給船が太陽電池を広げた着陸地点。'),
    26:('第7クレーター','調査区の地表と、斜面の下に落ちる影。'),
    21:('全周の展望回廊','一周を横長に展開した画像です。球面表示に切り替えて、回廊の前後を見渡せます。')}
def checksum(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def select(dirs):
    items={}
    for source in dirs:
        log=source/'render.jsonl'
        if not log.exists():continue
        for line in log.read_text().splitlines():
            record=json.loads(line)
            n=record['view']
            if n not in records:continue
            if n in items and record['samples']<=items[n][1]['samples']:continue
            png=source/('TC_%02d'%n+('_360.png' if record['projection']=='equirectangular' else '.png'))
            with Image.open(png) as im:
                assert im.size==(record['width'],record['height']) and im.format=='PNG'
                im.verify()
            items[n]=(png,record)
    return items
def album(source,dst):
    items=select(source)
    assert 21 in items and 1 in items
    dst.mkdir(exist_ok=True,parents=True)
    docs=[];index=[];slides=[]
    for key,(title,caption) in records.items():
        if key not in items:continue
        png,rec=items[key];n=len(docs)+1
        shutil.copyfile(png,dst/png.name)
        assert checksum(png)==checksum(dst/png.name)
        doc=dict(**rec,filename=png.name,sha256=checksum(png))
        docs.append(doc)
        index.append(f'<a href="#p{key}"><small>{n:02d}</small>{title}</a>')
        option={1:'<a href="../Views/shot0.png">同じ窓からの歩行版を見る</a>',21:'<a href="../Preview/Observatory360.html">球面で見渡す</a>'}.get(key,'')
        camera=html.escape(rec['camera'].replace(' | ',' / '))
        slides.append(f'''<figure id="p{key}">
        <div><small>CAM {camera}</small><a href="#top">一覧へ ↑</a></div>
        <a href="{png.name}"><img src="{png.name}" width="{rec['width']}" height="{rec['height']}" alt="{title}"></a>
        <figcaption>
         <div><h2>{title}</h2><small>{rec['width']} × {rec['height']}　/　{rec['samples']} spp</small></div>
         <p>{caption}　{option}</p>
        </figcaption></figure>''')
    render=(here/'album.html').read_text().replace('INDEX_LIST','\n'.join(index)).replace('ALL_FRAMES','\n'.join(slides))
    (dst/'index.html').write_text(render)
    (dst/'Cycles.json').write_text(json.dumps(docs,indent=2))
    return dict(images=list(v['filename'] for v in docs),count=len(docs),album_sha=checksum(dst/'index.html'),data_sha=checksum(dst/'Cycles.json'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path('deliver/Catalogue'))
    p.add_argument('dirs',nargs='+',type=Path)
    q=p.parse_args();print(json.dumps(album(q.dirs,q.out),indent=2))
