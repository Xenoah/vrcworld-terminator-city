"""Count physical WebGL draw submissions by framebuffer. Estimate uncompressed input bytes separately."""
from pathlib import Path
from PIL import Image
import numpy as np
import argparse,sys,json,re,hashlib,contextlib
import yaml
from playwright.sync_api import sync_playwright
from look import view
home=Path(__file__).resolve().parents[1]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def footprint(assets):
    tex=[]
    for png in sorted((assets/'Maps').glob('*.png')):
        m=yaml.safe_load(png.with_suffix('.png.meta').read_text())['TextureImporter']
        with Image.open(png) as pic:w,h=pic.size
        levels=[w*h*4]
        if m['mipmaps']['enableMipMap']:
            while w>1 or h>1:
                w,h=max(1,w//2),max(1,h//2)
                levels.append(w*h*4)
        tex.append(dict(file=png.name,dimensions=list(pic.size),mip_levels=len(levels),rgba8_bytes=sum(levels)))
    vc=ic=tc=mc=0
    for mesh in (assets/'Meshes').glob('*.asset'):
        content=mesh.read_text()
        n=int(re.search('m_DataSize: ([0-9]+)',content)[1]);mc+=1
        v=int(re.search('m_VertexCount: ([0-9]+)',content)[1])
        count=int(re.search('indexCount: ([0-9]+)',content)[1]);assert count%3==0
        width=2+int(re.search('m_IndexFormat: ([01])',content)[1])*2
        assert n==v*40
        vc+=n;ic+=width*count;tc+=count//3
    return dict(scene_sha256=digest(assets/'TerminatorCity.unity'),
        input_estimate='Unity mesh payload and hypothetical RGBA8 texture storage including declared mip levels, excluding compression, alignment, engine objects, render targets, additional texture copies and avatars. No runtime memory measurement.',
        meshes=mc,triangles=tc,vertex_bytes=vc,index_bytes=ic,textures=tex,
        total_bytes=vc+ic+sum(d['rgba8_bytes'] for d in tex))
def render(source):
    with sync_playwright() as pl,contextlib.redirect_stdout(sys.stderr):
        b,page=view(pl,source,480,270)
        init=page.evaluate(r'''()=>{
          const gl=tc.renderer.getContext();
          const result={device:gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL),
            max_texture:gl.getParameter(gl.MAX_TEXTURE_SIZE),
            presets:tc.views.map(a=>a[3])};
          const names=['drawElements','drawArrays','drawElementsInstanced','drawArraysInstanced'];
          let stats,off=gl.getParameter(gl.FRAMEBUFFER_BINDING)!==null;
          const bind=gl.bindFramebuffer.bind(gl);
          gl.bindFramebuffer=(target,fb)=>{if(target===gl.FRAMEBUFFER||target===gl.DRAW_FRAMEBUFFER)off=!!fb;return bind(target,fb)};
          for(const name of names){
            const draw=gl[name].bind(gl);
            gl[name]=(...a)=>{
              if(a[0]!==gl.TRIANGLES)throw Error('Expected triangle draw');
              if(!stats)throw Error('draw outside the test interval');
              const q=off?stats.offscreen:stats.main;
              const count=a[name.startsWith('drawElements')?1:2];
              const instances=name.endsWith('Instanced')?a.at(-1):1;
              q.draws++;q.triangles+=instances*count/3;
              return draw(...a);
            };
          }
          window.measure=(which)=>{
            stats={main:{draws:0,triangles:0},offscreen:{draws:0,triangles:0}};
            const info=tc.frame(0,which);
            const pix=new Uint8Array(4);
            gl.readPixels(128,64,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pix);
            if(gl.getError()!==gl.NO_ERROR||gl.isContextLost())throw Error('WebGL error');
            if(info.calls!==stats.main.draws||info.triangles!==stats.main.triangles)throw Error('Unexpected framebuffer totals');
            return {name:tc.views[which][3],...stats};
          };
          return result;
        }''')
        observations=[page.evaluate('i=>measure(i)',i) for i in range(len(init['presets']))]
        assert len(observations)==13 and all(min(o['main']['draws'],o['offscreen']['draws'])>0 for o in observations)
        b.close()
    limits={}
    for pass_name in ['main','offscreen','both']:
        limits[pass_name]={}
        for key in ['draws','triangles']:
            vals=[o[pass_name][key] if pass_name!='both' else o['main'][key]+o['offscreen'][key] for o in observations]
            limits[pass_name][key]=dict(min=min(vals),median=int(np.median(vals)),max=max(vals))
    return dict(html_sha256=digest(source),device=init['device'],viewport=[480,270],max_supported_texture_edge=init['max_texture'],
        method='Actual WebGL draw submissions at timeline 0, grouped by default and offscreen framebuffer. Software rendering. No timing or Unity draw estimate.',
        ranges=limits,observations=observations)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--web',type=Path,default=home/'deliver/TerminatorCity.html')
    p.add_argument('--assets',type=Path,default=home/'staging/Assets/TerminatorCity')
    opt=p.parse_args()
    report=dict(unity_inputs=footprint(opt.assets),browser=render(opt.web.resolve()))
    print(json.dumps(report,indent=2))
