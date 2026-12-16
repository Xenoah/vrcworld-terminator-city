"""Offline HLSL checks for the TerminatorCity Built-in shader.

Requires Python >=3.10, glslangValidator with HLSL support, spirv-val and
spirv-dis on PATH (or --bin), and Unity 2022.3.22f1's CGIncludes (--includes).
Optional --dxbin enables Microsoft dxc and dxv (DXIL, SM6.0).
No downloads, account access, project mutation or retained binary outputs.
Only the genuine CGPROGRAM blocks are compiled. This does not compile
ShaderLab, produce a working Vulkan pipeline, or replace Unity and PCVR tests.
"""
from pathlib import Path
import argparse,hashlib,itertools,json,re,shutil,subprocess,tempfile,sys

def ensure(test,reason):
    if not test: raise RuntimeError(reason)

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def run(cmd):
    p=subprocess.run(list(map(str,cmd)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60)
    ensure(p.returncode==0,' '.join(map(str,cmd))+'\n'+p.stdout[:2600])
    return p.stdout

def interfaces(disassembly,side):
    types={p:t for p,t in re.findall(r'(%\S+)\s*= OpTypePointer '+side+r' (%\S+)',disassembly)}
    loc=dict(re.findall(r'OpDecorate (%\S+) Location (\d+)',disassembly))
    built=dict(re.findall(r'OpDecorate (%\S+) BuiltIn (\w+)',disassembly))
    io={};sysvals=set()
    for var,t in re.findall(r'(%\S+)\s*= OpVariable (%\S+) '+side+r'\b',disassembly):
        if var in loc:
            ensure(loc[var] not in io,'duplicate interface location')
            io[loc[var]]=types[t]
        if var in built:sysvals.add(built[var])
    return io,sysvals

def variants(name):
    # Explicit selections, not a claim of all variants Unity can emit.
    forward=name=='ForwardBase'
    if forward:
        lights=[('none',[]),('screen',['SHADOWS_SCREEN']),('soft',['SHADOWS_SCREEN','SHADOWS_SOFT']),('projected',['SHADOWS_SCREEN','UNITY_NO_SCREENSPACE_SHADOWS'])]
    else:
        lights=[('depth',['SHADOWS_DEPTH']),('cube',['SHADOWS_CUBE'])]
    for stereo,instances,gamma,(light,defs) in itertools.product((False,True),(False,True),(False,True) if forward else (False,),lights):
        flags=['SHADER_API_D3D11','UNITY_PASS_'+name.upper()]+defs
        if forward:flags+=['DIRECTIONAL','LIGHTPROBE_SH']
        if instances:flags+=['INSTANCING_ON']
        if stereo:flags+=['STEREO_INSTANCING_ON']
        if gamma:flags+=['UNITY_COLORSPACE_GAMMA']
        label=f"{name}/{'stereo' if stereo else 'mono'}/{'instances' if instances else 'single'}/{'gamma' if gamma else 'linear'}/{light}"
        yield label,flags

def dx_signature(dis, direction):
    block=dis.split('; '+direction+' signature:',1)[-1].split('; shader hash:',1)[0].split('; Output signature:',1)[0]
    return {(name,int(index)):(mask,kind) for name,index,mask,kind in re.findall(r'^; (\w+)\s+(\d+)\s+([xyzw]+)\s+\d+\s+\w+\s+(\w+)',block,flags=re.M)}

def main(args):
    includes=args.includes.resolve()
    def tool(name):
        executable=shutil.which(name,path=str(args.bin.resolve()) if args.bin else None)
        ensure(executable, f'Missing executable {name}')
        return executable
    compiler,validator,disassembler=map(tool,['glslangValidator','spirv-val','spirv-dis'])
    shader=args.shader.read_text(encoding='utf-8-sig')
    ensure('#include "UnityCG.cginc"' in shader,'Expected UnityCG.cginc')
    headers=['HLSLSupport.cginc','UnityShaderVariables.cginc','UnityCG.cginc','UnityInstancing.cginc','AutoLight.cginc','UnityShadowLibrary.cginc']
    print('Shader:',args.shader.name,'SHA256',digest(args.shader))
    print('Tools:',run([compiler,'--version']).splitlines()[0],'/',run([validator,'--version']).splitlines()[0])
    if args.dxbin:
        dxc=shutil.which('dxc',path=str(args.dxbin.resolve()))
        dxv=shutil.which('dxv',path=str(args.dxbin.resolve()))
        ensure(dxc and dxv,'Need dxc + dxv in --dxbin')
        print('Microsoft DXIL SM 6.0, HLSL 2018',run([dxc,'--version']).strip())
    print('Expected headers: Unity 2022.3.22f1 revision 887be4894c44 Built-in CGIncludes')
    for f in headers:print('  ',f,digest(includes/f))
    print('Target: stand-alone Vulkan 1.0 SPIR-V modules, Unity D3D11 macro selection, automatic register mapping.')
    print('Scope: program bodies + automatic Unity support includes. No ShaderLab, Unity runtime, DX11 bytecode, GPU or headset verification.')
    ensure(not re.search(r'\b(?:CGINCLUDE|HLSLINCLUDE|HLSLPROGRAM)\b',shader),'Adapt extraction before testing shared includes or HLSLPROGRAM.')
    jobs=re.findall(r'"LightMode"\s*=\s*"(\w+)"(?:(?!CGPROGRAM|ENDCG).)*?CGPROGRAM(.*?)ENDCG',shader,re.S)
    ensure([p for p,b in jobs]==['ForwardBase','ShadowCaster'] and shader.count('CGPROGRAM')==len(jobs),'Expected two supported passes')
    results={};warnings=set();count=0;dxcount=0;stereocount=0
    # UNITY_VERSION is unused in the supplied shader and its support include tree.
    ensure(not re.search(r'\bUNITY_VERSION\b',shader),'Check version branch explicitly before testing this shader.')
    with tempfile.TemporaryDirectory(prefix='tc-shader-',dir='.') as temp:
        work=Path(temp)
        for name,body in jobs:
            src=work/(name+'.hlsl')
            src.write_text('#include "HLSLSupport.cginc"\n#include "UnityShaderVariables.cginc"\n'+body,encoding='utf8')
            target=re.search(r'#pragma\s+target\s+(\d+)\.(\d+)',body)
            ensure(target,'Missing shader target')
            common=['SHADER_TARGET='+target.group(1)+target.group(2)]
            ensure('#pragma multi_compile_instancing' in body,'Missing instancing pragma')
            ensure(('#pragma multi_compile_fwdbase' if name=='ForwardBase' else '#pragma multi_compile_shadowcaster') in body,'Missing shadow variant family')
            for label,flags in variants(name):
                dis={};size={};dx={};dxsize={}
                for stage,kind in [('vert','vertex'),('frag','fragment')]:
                    entry=re.search(r'#pragma\s+'+kind+r'\s+(\w+)',body)
                    ensure(entry,'Missing '+kind+' entry')
                    dest=work/(stage+'.spv')
                    defs=['-D'+s for s in common+flags+['SHADER_STAGE_'+kind.upper()]]
                    cmd=[compiler,'-D','-V','--target-env','vulkan1.0','--auto-map-bindings','--auto-map-locations','--hlsl-dx9-compatible','-S',stage,'-e',entry.group(1),'-I'+str(includes),'-I'+str(args.shader.resolve().parent),*defs,'-o',dest,src]
                    diagnostics=run(cmd)
                    warnings.update(s for s in diagnostics.splitlines() if 'WARNING' in s.upper())
                    run([validator,'--target-env','vulkan1.0',dest])
                    dis[stage]=run([disassembler,dest])
                    ensure(re.search(r'OpEntryPoint '+kind.title()+r' %\S+ "'+entry.group(1)+r'"',dis[stage]),'Missing compiled entry')
                    size[stage]=dest.stat().st_size
                    count+=1
                    if args.dxbin:
                        dxout=work/(stage+'.dxil')
                        targetprofile='vs_6_0' if stage=='vert' else 'ps_6_0'
                        log=run([dxc,'-T',targetprofile,'-E',entry.group(1),'-HV','2018','-I',includes,'-I',args.shader.resolve().parent,'-DUNITY_COMPILER_DXC',*defs,'-Fo',dxout,src])
                        warnings.update(line for line in log.splitlines() if 'warning:' in line.lower())
                        run([dxv,dxout])
                        dx[stage]=run([dxc,'-dumpbin',dxout])
                        dxsize[stage]=dxout.stat().st_size
                        dxcount+=1
                if args.dxbin:
                    dvin=dx_signature(dx['vert'],'Input')
                    dvout=dx_signature(dx['vert'],'Output')
                    dfin=dx_signature(dx['frag'],'Input')
                    dfout=dx_signature(dx['frag'],'Output')
                    ensure(('SV_Position',0) in dvout and ('SV_Target',0) in dfout,'Missing DirectX output '+label)
                    ensure(all(dvout.get(k)==v for k,v in dfin.items()),'DirectX varying mismatch '+label)
                    if 'STEREO_INSTANCING_ON' in flags:
                        ensure(('SV_InstanceID',0) in dvin and ('SV_RenderTargetArrayIndex',0) in dvout,'Missing DirectX instance or eye layer '+label)
                        if name=='ForwardBase':
                            ensure(('SV_RenderTargetArrayIndex',0) in dfin and 'unity_StereoWorldSpaceCameraPos' in dx['frag'],'Missing DirectX eye index '+label)
                            if 'SHADOWS_SCREEN' in flags and 'UNITY_NO_SCREENSPACE_SHADOWS' not in flags:
                                ensure(re.search(r'_ShadowMapTexture\s+texture\s+f32\s+2darray',dx['frag']),'Missing DirectX screen shadow array '+label)
                inputs,vsys=interfaces(dis['vert'],'Input')
                outputs,built=interfaces(dis['vert'],'Output')
                varyings,fbuilt=interfaces(dis['frag'],'Input')
                colors,_=interfaces(dis['frag'],'Output')
                ensure(all(outputs.get(k)==t for k,t in varyings.items()),'Varying location/type mismatch '+label)
                ensure('Position' in built and '0' in colors,'Missing position or color output '+label)
                if 'STEREO_INSTANCING_ON' in flags:
                    ensure('Layer' in built and 'InstanceIndex' in vsys,'No stereo layer or instance index '+label)
                    if name=='ForwardBase':
                        ensure('Layer' in fbuilt and 'unity_StereoWorldSpaceCameraPos' in dis['frag'],'Missing stereo eye use '+label)
                        if 'SHADOWS_SCREEN' in flags and 'UNITY_NO_SCREENSPACE_SHADOWS' not in flags:
                            ensure(re.search(r'OpTypeImage %float 2D 0 1 0 1',dis['frag']),'Missing array shadow sampler '+label)
                    stereocount+=1
                if name=='ForwardBase':
                    ensure('OpImageSampleExplicitLod' in dis['frag'] and '_SunAtlas' in dis['frag'],'Missing depth atlas sampling')
                    ensure('OpDPdx' in dis['frag'] and 'OpDPdy' in dis['frag'],'Missing surface derivatives')
                    if 'SHADOWS_SCREEN' in flags:
                        ensure('_ShadowMapTexture' in dis['frag'] and '4' in varyings,'Missing shadow or shadow coordinates')
                dxstats=f', DXIL V={dxsize["vert"]:5} F={dxsize["frag"]:5} B' if args.dxbin else ''
                print(f'PASS {label:<55} SPV V={size["vert"]:5} F={size["frag"]:5} B{dxstats}, varyings={len(varyings)}')
                results[name]=results.get(name,0)+1
    print('SUMMARY',json.dumps(dict(programPairs=results,glslangModules=count,spirvValPassed=count,dxcModules=dxcount,dxvPassed=dxcount,stereoPairs=stereocount,uniqueWarnings=len(warnings)),sort_keys=True))
    for w in sorted(warnings):print(w)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('shader',type=Path)
    p.add_argument('--includes',type=Path,required=True)
    p.add_argument('--bin',type=Path)
    p.add_argument('--dxbin',type=Path)
    try:main(p.parse_args())
    except Exception as ex:
        print('FAILED',ex,file=sys.stderr)
        raise SystemExit(1)
