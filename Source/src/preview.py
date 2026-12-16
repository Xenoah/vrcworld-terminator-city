from pathlib import Path
import subprocess,json,base64,zlib
root=Path(__file__).resolve().parents[1]
src=root/'src';work=root/'working';out=root/'deliver'
out.mkdir(parents=True,exist_ok=True)
def b64(data):return base64.b64encode(data).decode()
subprocess.run([str(work/'node_modules/.bin/esbuild'),str(src/'view.js'),'--bundle','--minify','--target=chrome120','--outfile='+str(work/'view.min.js')],check=True)
bundle=(work/'view.min.js').read_text()
data=dict(meta=json.loads((work/'runtime'/'world.json').read_text()),data=b64(zlib.compress((work/'runtime'/'world.bin').read_bytes(),5)),textures={x.stem:b64(x.read_bytes()) for x in (work/'maps').glob('*.png')})
html=(src/'view.html').read_text().replace('DATA_REPLACE',json.dumps(data,separators=(',',':'))).replace('JS_REPLACE',bundle)
license=(work/'node_modules/three/LICENSE').read_text()
glyph=src/'LICENSE-Fonts.txt'
(out/'TerminatorCity.html').write_text(html+'\n<!--\n'+license+'\n'+glyph.read_text()+'\n-->')
