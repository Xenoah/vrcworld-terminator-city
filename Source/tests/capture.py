"""Capture the bundled WebGL canvas at deterministic timestamps. Optional H.264 output.
Usage: python tests/capture.py --proof (one frame per cut)
       python tests/capture.py --fps 24 --width 1280 --video
"""
import argparse,base64,hashlib,json,os,time,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
from look import view
base=Path(__file__).resolve().parents[1]
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def record(args):
    movie=base/'deliver'/'TerminatorCity_Tour.mp4'
    src=(base/args.input).resolve();width=args.width;height=round(width*9/16)
    assert width%2==height%2==0
    key=digest(src)
    out=(base/args.out if args.out else base/'working'/('film'+str(width)+'_'+key[:7])).resolve()
    out.mkdir(exist_ok=True,parents=True)
    started=time.monotonic()
    cuts=json.loads((base/'src/traverse.json').read_text())
    N=round(cuts[-1][0]*args.fps)
    if args.proof:
        frames=[('sample%02d.png'%(i+1),.5*(a[0]+b[0])) for i,(a,b) in enumerate(zip(cuts,cuts[1:]))]
    elif args.times:
        frames=[('pose%02d.png'%i,float(t)) for i,t in enumerate(args.times.split(','))]
    else:
        frames=[('%05d.png'%f,f/args.fps) for f in range(N)]
    settings={'sha256':key,'width':width,'height':height,'frames':len(frames),'fps':args.fps,'source':'WebGL 2, direct canvas readback, no HUD or post-processing',
       'playback_s':cuts[-1][0],'cut_s':[q[0] for q in cuts]}
    if (out/'settings.json').exists():
        old=json.loads((out/'settings.json').read_text());assert old==settings,'Choose another output path for changed settings.'
    (out/'settings.json').write_text(json.dumps(settings,indent=2))
    with sync_playwright() as pl:
        b,page=view(pl,src,width,height)
        assert page.evaluate('tc.film')==cuts
        progress=out/'frames.jsonl'
        with progress.open('a') as log:
            for i,(name,t) in enumerate(frames):
                fp=out/name
                if fp.exists():continue
                shot,stats,data=page.evaluate("""t=>{let stats=tc.filmFrame(t);
                   return [tc.plan(t),stats,document.querySelector('canvas').toDataURL('image/png').split(',')[1]]}""",t)
                assert stats['triangles']>1000
                temp=fp.with_suffix('.wip')
                temp.write_bytes(base64.b64decode(data))
                im=Image.open(temp)
                assert im.size==(width,height)
                im.verify()
                temp.rename(fp)
                elapsed=round(time.monotonic()-started,3)
                record={'name':name,'seconds':t,'shot':shot['i'],'draws':stats['calls'],'triangles':stats['triangles'],'elapsed_s':elapsed,'sha256':digest(fp)}
                log.write(json.dumps(record)+'\n');log.flush()
                if args.proof or i%24==0:print('FRAME',i,'/',len(frames),elapsed,shot['label'],flush=True)
        b.close()
    if args.video:
        assert not args.proof and not args.times
        verify={row['name']:row for row in map(json.loads,(out/'frames.jsonl').read_text().splitlines())}
        assert len(verify)==N and all(digest(out/name)==verify[name]['sha256'] and t==verify[name]['seconds'] for name,t in frames)
        subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate',str(args.fps),'-i',str(out/'%05d.png'),'-an','-vcodec','libx264',
         '-crf','16','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-threads','2','-preset','medium','-movflags','+faststart','-metadata','title=Terminator City | Mare Sector 03',str(movie)],check=True)
        check=subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_name,width,height,duration,nb_read_frames,pix_fmt,avg_frame_rate','-of','json',str(movie)])
        info=json.loads(check)['streams']
        assert len(info)==1 and int(info[0]['nb_read_frames'])==N and info[0]['codec_name']=='h264' and abs(float(info[0]['duration'])-cuts[-1][0])<.01
        settings['video_stream']=info[0];settings['mp4_sha256']=digest(movie);settings['bytes']=movie.stat().st_size
        (base/'working/film-check.json').write_text(json.dumps(settings,indent=2))
        print(json.dumps(settings))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--proof',action='store_true');p.add_argument('--video',action='store_true')
    p.add_argument('--times');p.add_argument('--fps',type=int,default=24);p.add_argument('--width',type=int,default=1280)
    p.add_argument('--input',default='deliver/TerminatorCity.html');p.add_argument('--out',type=Path)
    record(p.parse_args())
