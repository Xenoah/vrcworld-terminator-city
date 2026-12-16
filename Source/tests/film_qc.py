"""Read-only movie check, before and after encoding.
Usage: python tests/film_qc.py working/video --partial
       python tests/film_qc.py working/video
"""
import argparse,json,sys,subprocess,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def metrics(img):
    a=img[4::8,4::8,:3].astype('f')
    tone=np.einsum('ijk,k->ij',a,[.2126,.7152,.0722])
    assert np.isfinite(tone).all()
    return tone
def validate(folder,partial):
    config=json.loads((folder/'settings.json').read_text())
    meta=[json.loads(s) for s in (folder/'frames.jsonl').read_text().splitlines() if s]
    times=np.asarray(config['cut_s'])
    fps=config['fps'];w,h=config['width'],config['height']
    assert config['sha256']==digest(root/'deliver/TerminatorCity.html')
    assert len(meta)<=config['frames']
    if not partial:assert len(meta)==config['frames']
    seen=set()
    for i,row in enumerate(meta):
        assert row['seconds']==i/fps and row['name']=='%05d.png'%i
        assert row['shot']==np.searchsorted(times,i/fps,side='right')-1
        assert row['sha256'] not in seen
        seen.add(row['sha256'])
        if not partial:assert digest(folder/row['name'])==row['sha256']
    if not partial:
        film=root/'deliver/TerminatorCity_Tour.mp4'
        stream=subprocess.Popen(['ffmpeg','-loglevel','error','-threads','1','-i',str(film),'-map','0:v','-filter_threads','1','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
    labels=json.loads((root/'src/traverse.json').read_text())
    prev=None;stats=[];errors=[]
    for i,row in enumerate(meta):
        start=i==0 or meta[i-1]['shot']!=row['shot']
        if not partial:
            rgb=stream.stdout.read(w*h*3)
            assert len(rgb)==w*h*3,'short stream'
            frame=np.frombuffer(rgb,'u1').reshape(h,w,3)
            luma=metrics(frame)
            if start or i%fps==fps//2 or i==len(meta)-1:
                original=metrics(np.array(Image.open(folder/row['name'])))
                errors.append(float(np.mean(np.abs(luma-original))))
        elif start or i%12==0 or i==len(meta)-1:
            luma=metrics(np.array(Image.open(folder/row['name'])))
        else:continue
        stats.append([row['shot'],float(luma.mean()),float(luma.std()),-1. if start else float(np.mean(np.abs(luma-prev)))])
        prev=luma
    per=[]
    for shot in sorted(set(s[0] for s in stats)):
        filtered=[x for x in stats if x[0]==shot]
        light=np.array(filtered)[:,1:3];move=np.array(filtered)[1:,3]
        per.append(dict(shot=labels[shot][1],observations=len(light),brightness_255=[round(x,3) for x in [light[:,0].min(),light[:,0].max()]],
          min_contrast=round(float(light[:,1].min()),3),mean_frame_delta=round(float(move.mean()),3) if len(move) else None,
          max_frame_delta=round(float(move.max()),3) if len(move) else None))
    result=dict(source_html=config['sha256'],partial=partial,frames=len(meta),unique_png=len(seen),sampling='1/8 resolution luma, Rec.709 weights, cut boundaries omitted from temporal differences',shots=per)
    if not partial:
        assert not stream.stdout.read(1)
        assert stream.wait()==0
        result.update(movie_sha256=digest(film),checked_against_source=len(errors),worst_reference_L1_error_255=round(max(errors),3))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    assert all(k['min_contrast']>5 and k['brightness_255'][0]>3 and k['brightness_255'][1]<250 for k in per)
    if not partial:assert max(errors)<6 and all(k['max_frame_delta']<32 for k in per)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('--partial',action='store_true')
    args=p.parse_args();validate(args.folder,args.partial)
