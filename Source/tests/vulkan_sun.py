"""Exercise the two actual shader bodies together against the distributed Unity scene.
Standalone offscreen CPU Vulkan. A single orthographic frustum and our own bias are
used here; this does not reproduce Unity's shadow distance, cascades or its player.
Usage matches vulkan_draw.py. See HLSL-checks.ja.md.
"""
from vulkan_draw import *
from embreex import rtcore_scene,mesh_construction
def programs(shader,headers,tools,work):
    out=[];off={}
    for caster in (True,False):
        body=shader.read_text().split('CGPROGRAM')[2 if caster else 1].split('ENDCG')[0]
        name='ShadowCaster' if caster else 'ForwardBase'
        source=work/(name+'.hlsl')
        source.write_text('#include "HLSLSupport.cginc"\n#include "UnityShaderVariables.cginc"\n'+body)
        pair={};bindings={}
        flags=(['UNITY_PASS_SHADOWCASTER','SHADOWS_DEPTH'] if caster else
            ['UNITY_PASS_FORWARDBASE','DIRECTIONAL','LIGHTPROBE_SH','SHADOWS_SCREEN','UNITY_NO_SCREENSPACE_SHADOWS'])
        for stage,macro,ubo,sam in [('vert','VERTEX',0,10),('frag','FRAGMENT',16,26)]:
            dest=work/(stage+'.spv')
            cmd=[tools/'glslangValidator','-D','-V','--target-env','vulkan1.0','--auto-map-bindings','--auto-map-locations','--hlsl-dx9-compatible',
                '--shift-UBO-binding',str(ubo),'--shift-texture-binding',str(sam),'--shift-sampler-binding',str(sam),'-S',stage,'-e',stage,
                '-I'+str(headers),'-DSHADER_TARGET=35','-DSHADER_API_D3D11',*['-D'+f for f in flags],'-DSHADER_STAGE_'+macro,'-o',dest,source]
            subprocess.run(cmd,check=True,stdout=sys.stderr)
            subprocess.run([tools/'spirv-val','--target-env','vulkan1.0',dest],check=True)
            dis=subprocess.check_output([tools/'spirv-dis',dest],text=True)
            names={(s,n):name for s,n,name in re.findall(r'OpMemberName %(\S+) (\d+) "([^"]+)"',dis)}
            for s,n,i in re.findall(r'OpMemberDecorate %(\S+) (\d+) Offset (\d+)',dis):
                member=names[(s,n)]
                assert off.get(member,int(i))==int(i)
                off[member]=int(i)
            types=dict(re.findall(r'%(\S+) = OpVariable %_ptr_Uniform_(\S+) Uniform\b',dis))
            for var,binding in re.findall(r'OpDecorate %(\S+) Binding (\d+)',dis):
                key=types.get(var,var)
                bindings[int(binding)]=key
            pair[stage]=dest.read_bytes()
        if caster:assert bindings=={0:'UnityLighting',1:'UnityShadows',2:'UnityPerDraw',3:'UnityPerFrame'},bindings
        else:assert bindings=={0:'UnityShadows',1:'UnityPerDraw',2:'UnityPerFrame',10:'_Palette',16:'UnityPerCamera',
            17:'UnityShadows',18:'_Global',26:'_ShadowMapTexture',27:'sampler_ShadowMapTexture',28:'_Reflections',29:'_MainTex',30:'_SunAtlas'},bindings
        out.append((pair,bindings))
    return out,off

def lighting(root,parts):
    scene=documents(root/'TerminatorCity.unity')
    def instance(d):return d['m_GameObject']['fileID']
    cast={instance(mr):mr['m_CastShadows'] for tag,mr in scene.values() if tag=='MeshRenderer'}
    for p in parts:
        p['cast']=bool(cast[instance(p['transform'])])
    assert sum(p['cast'] for p in parts)==105
    light,=[data for tag,data in scene.values() if tag=='Light']
    node,=[data for tag,data in scene.values() if tag=='Transform' and instance(data)==instance(light)]
    sun=Rotation.from_quat(array(node['m_LocalRotation'],'xyzw')).as_matrix()
    assert np.allclose(-sun[:,2],parts[0]['material']['properties']['_Sun'][:3]*[1,1,-1],atol=1.e-6)
    return sun

W,H=4096,2048
SX,SY=84.,42.
RANGE=180.
class Sun(Renderer):
    def setup_pass(self):
        super().setup_pass()
        self.sun=color=self.image(W,H,COLOR,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT)
        self.sunDepth=depth=self.image(W,H,DEPTH,VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT|VK_IMAGE_USAGE_SAMPLED_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT)
        self.sunFb=self.create(vkCreateFramebuffer,vkDestroyFramebuffer,VkFramebufferCreateInfo(renderPass=self.renderPass,pAttachments=[color[1],depth[1]],
            width=W,height=H,layers=1))
        self.sunArea=VkRect2D(offset=VkOffset2D(x=0,y=0),extent=VkExtent2D(width=W,height=H))
        self.sunBuffer=self.buffer(W*H*4,VK_BUFFER_USAGE_TRANSFER_DST_BIT)
        wrap=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_BORDER
        smp=self.create(vkCreateSampler,vkDestroySampler,VkSamplerCreateInfo(magFilter=VK_FILTER_LINEAR,minFilter=VK_FILTER_LINEAR,mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,
            addressModeU=wrap,addressModeV=wrap,addressModeW=wrap,minLod=0.,maxLod=0.,compareEnable=True,compareOp=VK_COMPARE_OP_GREATER_OR_EQUAL,
            borderColor=VK_BORDER_COLOR_FLOAT_OPAQUE_BLACK))
        self.comparison=VkDescriptorImageInfo(sampler=smp)
        self.solar=VkDescriptorImageInfo(imageView=depth[1],imageLayout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL)
    def setup_pipeline(self,compiled):
        self.combos=[]
        for i,(shaders,bindings) in enumerate(compiled):
            caster=i==0
            slots={k:VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE if k==26 else VK_DESCRIPTOR_TYPE_SAMPLER if k==27 else COMBINED if name in ['_Palette','_Reflections','_MainTex','_SunAtlas'] else UBO for k,name in bindings.items()}
            descriptors=[VkDescriptorSetLayoutBinding(binding=slot,descriptorType=kind,descriptorCount=1,
                stageFlags=VK_SHADER_STAGE_VERTEX_BIT if slot<16 else VK_SHADER_STAGE_FRAGMENT_BIT) for slot,kind in slots.items()]
            dsl=self.create(vkCreateDescriptorSetLayout,vkDestroyDescriptorSetLayout,VkDescriptorSetLayoutCreateInfo(pBindings=descriptors))
            layout=self.create(vkCreatePipelineLayout,vkDestroyPipelineLayout,VkPipelineLayoutCreateInfo(pSetLayouts=[dsl]))
            stages=[]
            for key,binary in shaders.items():
                mod=self.create(vkCreateShaderModule,vkDestroyShaderModule,VkShaderModuleCreateInfo(codeSize=len(binary),pCode=binary))
                stages.append(VkPipelineShaderStageCreateInfo(stage=VK_SHADER_STAGE_VERTEX_BIT if key=='vert' else VK_SHADER_STAGE_FRAGMENT_BIT,module=mod,pName=key))
            binding=VkVertexInputBindingDescription(binding=0,stride=40,inputRate=VK_VERTEX_INPUT_RATE_VERTEX)
            attrs=[VkVertexInputAttributeDescription(location=j,binding=0,format=VK_FORMAT_R8G8B8A8_UNORM if j==3 else VK_FORMAT_R32G32B32_SFLOAT,offset=off)
                for j,off in enumerate([0,12] if caster else [0,12,28,24])]
            vin=VkPipelineVertexInputStateCreateInfo(pVertexBindingDescriptions=[binding],pVertexAttributeDescriptions=attrs)
            ia=VkPipelineInputAssemblyStateCreateInfo(topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST)
            w,h=(W,H) if caster else (self.w,self.h)
            viewport=VkViewport(x=0.,y=0.,width=float(w),height=float(h),minDepth=0.,maxDepth=1.)
            vp=VkPipelineViewportStateCreateInfo(pViewports=[viewport],pScissors=[self.sunArea if caster else self.area])
            rast=VkPipelineRasterizationStateCreateInfo(polygonMode=VK_POLYGON_MODE_FILL,cullMode=VK_CULL_MODE_BACK_BIT,frontFace=VK_FRONT_FACE_CLOCKWISE,lineWidth=1.)
            msaa=VkPipelineMultisampleStateCreateInfo(rasterizationSamples=VK_SAMPLE_COUNT_1_BIT)
            pipes={}
            for glass in ([False] if caster else [False,True]):
                depth=VkPipelineDepthStencilStateCreateInfo(depthTestEnable=True,depthWriteEnable=not glass,
                    depthCompareOp=VK_COMPARE_OP_GREATER_OR_EQUAL if caster else VK_COMPARE_OP_LESS_OR_EQUAL)
                blend=VkPipelineColorBlendAttachmentState(blendEnable=glass,srcColorBlendFactor=VK_BLEND_FACTOR_SRC_ALPHA,dstColorBlendFactor=VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA,
                    colorBlendOp=VK_BLEND_OP_ADD,srcAlphaBlendFactor=VK_BLEND_FACTOR_ONE,dstAlphaBlendFactor=VK_BLEND_FACTOR_ZERO,alphaBlendOp=VK_BLEND_OP_ADD,colorWriteMask=15)
                color=VkPipelineColorBlendStateCreateInfo(pAttachments=[blend])
                info=VkGraphicsPipelineCreateInfo(pStages=stages,pVertexInputState=vin,pInputAssemblyState=ia,pViewportState=vp,
                    pRasterizationState=rast,pMultisampleState=msaa,pDepthStencilState=depth,pColorBlendState=color,
                    layout=layout,renderPass=self.renderPass,subpass=0,basePipelineIndex=-1)
                pipe=vkCreateGraphicsPipelines(self.dev,VK_NULL_HANDLE,1,[info],None)[0]
                self.finalizers.append((vkDestroyPipeline,pipe))
                pipes[glass]=pipe
            self.combos.append((dsl,layout,bindings,slots,pipes))
    def setup_draws(self):
        n=len(self.parts)
        def ub(data=None):return self.buffer(1280,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,data)
        self.view=ub();self.eye=ub();self.light=ub();self.solarMatrix=ub();self.shadow=ub()
        for part in self.parts:
            part['vb']=self.buffer(len(part['vertices']),VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,part['vertices'])[0]
            part['ib']=self.buffer(len(part['indices']),VK_BUFFER_USAGE_INDEX_BUFFER_BIT,part['indices'])[0]
            part['draw']=ub()
            part['surf']=ub(self.pack(part['material']['properties']))
            part['sets']=[]
        for i,(dsl,layout,bindings,slots,pipes) in enumerate(self.combos):
            sizes=[VkDescriptorPoolSize(type=k,descriptorCount=n*list(slots.values()).count(k)) for k in set(slots.values())]
            pool=self.create(vkCreateDescriptorPool,vkDestroyDescriptorPool,VkDescriptorPoolCreateInfo(maxSets=n,pPoolSizes=sizes))
            sets=vkAllocateDescriptorSets(self.dev,VkDescriptorSetAllocateInfo(descriptorPool=pool,pSetLayouts=[dsl]*n))
            for ds,part in zip(sets,self.parts):
                part['sets'].append(ds)
                buffers=dict(UnityLighting=self.light,UnityShadows=self.shadow,UnityPerDraw=part['draw'],
                    UnityPerFrame=self.solarMatrix if i==0 else self.view,UnityPerCamera=self.eye,_Global=part['surf'])
                writes=[]
                for slot,key in bindings.items():
                    kind=slots[slot]
                    if kind==UBO:
                        info=VkDescriptorBufferInfo(buffer=buffers[key][0],offset=0,range=1280)
                        params=dict(pBufferInfo=[info])
                    else:
                        info=self.solar if slot==26 else self.comparison if slot==27 else self.tex[part['material']['tex'][key]]
                        params=dict(pImageInfo=[info])
                    writes.append(VkWriteDescriptorSet(dstSet=ds,dstBinding=slot,descriptorType=kind,descriptorCount=1,**params))
                vkUpdateDescriptorSets(self.dev,len(writes),writes,0,None)
    def render(self,pose,matrix,time,light,enabled=True):
        pos,vp=camera(*pose[:3],self.w,self.h)
        self.write(self.view[1],self.pack({'unity_MatrixVP':vp}))
        self.write(self.eye[1],self.pack({'_WorldSpaceCameraPos':pos}))
        self.write(self.light[1],self.pack({'_WorldSpaceLightPos0':np.r_[-light[:,2],0.]}))
        origin=np.array([0.,1.,16.])-light[:,2]*RANGE*.5
        ortho=np.eye(4);ortho[:3,:3]=np.diag([2./SX,-2./SY,-1./RANGE])@light.T
        ortho[:3,3]=[0.,0.,1.]-ortho[:3,:3]@origin
        self.write(self.solarMatrix[1],self.pack({'unity_MatrixVP':ortho}))
        tex=ortho.copy();tex[:2]*=.5;tex[:2,3]+=.5;tex[2,3]+=.04/RANGE
        self.write(self.shadow[1],self.pack({'unity_WorldToShadow':tex,'unity_LightShadowBias':[0.,0.,0.,0.],'_LightShadowData':[0.,0.,0.,0.]}))
        for part in self.parts:
            model=matrix(part['transform'],time)
            part['model']=model
            self.write(part['draw'][1],self.pack({'unity_ObjectToWorld':model,'unity_WorldToObject':np.linalg.inv(model)}))
        self.begin()
        for i,(dsl,layout,bindings,slots,pipes) in enumerate(self.combos):
            caster=i==0
            clear=[VkClearValue(color=VkClearColorValue(float32=[0,0,0,1])),VkClearValue(depthStencil=VkClearDepthStencilValue(depth=0. if caster else 1.,stencil=0))]
            rp=VkRenderPassBeginInfo(renderPass=self.renderPass,framebuffer=self.sunFb if caster else self.fb,
                renderArea=self.sunArea if caster else self.area,pClearValues=clear)
            vkCmdBeginRenderPass(self.cmd,rp,VK_SUBPASS_CONTENTS_INLINE)
            state=None
            for part in self.parts:
                if caster and (not enabled or not part['cast']):continue
                glass=part['material']['glass']
                if glass!=state:
                    vkCmdBindPipeline(self.cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pipes[glass]);state=glass
                vkCmdBindDescriptorSets(self.cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,1,[part['sets'][i]],0,None)
                vkCmdBindVertexBuffers(self.cmd,0,1,[part['vb']],[0])
                vkCmdBindIndexBuffer(self.cmd,part['ib'],0,VK_INDEX_TYPE_UINT32 if part['i32'] else VK_INDEX_TYPE_UINT16)
                vkCmdDrawIndexed(self.cmd,part['count'],1,0,0,0)
            vkCmdEndRenderPass(self.cmd)
            if caster:
                self.barrier(self.sunDepth,VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,
                    VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL,
                    VK_PIPELINE_STAGE_LATE_FRAGMENT_TESTS_BIT|VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT)
        self.barrier(self.target,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
            VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT)
        self.barrier(self.sunDepth,VK_ACCESS_SHADER_READ_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
            VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT)
        vkCmdCopyImageToBuffer(self.cmd,self.target[0],VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,self.download[0],1,[self.region(self.w,self.h)])
        region=self.region(W,H)
        region.imageSubresource.aspectMask=VK_IMAGE_ASPECT_DEPTH_BIT
        vkCmdCopyImageToBuffer(self.cmd,self.sunDepth[0],VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,self.sunBuffer[0],1,[region])
        barrier=VkMemoryBarrier(srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,dstAccessMask=VK_ACCESS_HOST_READ_BIT)
        vkCmdPipelineBarrier(self.cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,[barrier],0,None,0,None)
        self.submit()
        def get(buf,w,h):
            raw=bytes(vkMapMemory(self.dev,buf[1],0,w*h*4,0))
            vkUnmapMemory(self.dev,buf[1]);return raw
        image=Image.frombytes('RGBA',(self.w,self.h),get(self.download,self.w,self.h)).convert('RGB')
        depth=np.frombuffer(get(self.sunBuffer,W,H),'<f4').reshape(H,W)
        assert np.isfinite(depth).all()
        return image,depth,origin

def compare_depth(parts,light,origin,depth):
    faces=[]
    for part in parts:
        if not part['cast']:continue
        model=part['model']
        points=np.frombuffer(part['vertices'],'<f4').reshape(-1,10)[:,:3]@model[:3,:3].T+model[:3,3]
        ids=np.frombuffer(part['indices'],'<u4' if part['i32'] else '<u2').reshape(-1,3)
        faces.append(points[ids])
    tri=np.concatenate(faces)
    facing=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])@light[:,2]
    front=tri[facing<0.]
    scene=rtcore_scene.EmbreeScene()
    mesh=mesh_construction.TriangleMesh(scene,np.ascontiguousarray(front,'f'))
    iy,ix=np.mgrid[1:H:8,1:W:8].reshape(2,-1)
    starts=origin+(light[:,0]*SX)*((ix[:,None]+.5)/W-.5)+(light[:,1]*SY)*(.5-(iy[:,None]+.5)/H)
    direction=np.broadcast_to(light[:,2],starts.shape).copy()
    rays=scene.run(np.ascontiguousarray(starts,'f'),np.ascontiguousarray(direction,'f'),query='DISTANCE')
    gpu=depth[iy,ix]
    hits=(gpu>0.)&(rays<RANGE)
    misses=(gpu==0.)&(rays>=RANGE)
    delta=np.abs((1.-gpu[hits])*RANGE-rays[hits])
    return dict(samples=int(len(rays)),front_triangles=len(front),faces_cast=len(tri),mutual_hits=int(hits.sum()),
        mutual_misses=int(misses.sum()),coverage_agreement=round(float(np.mean(hits|misses)),7),
        median_distance_error_mm=round(float(np.median(delta))*1000,6),
        within_1mm=round(float((delta<.001).mean()),7))
def run_sun(opt):
    opt.out.mkdir(exist_ok=True,parents=True)
    shader=opt.assets/'LunarSurface.shader'
    with tempfile.TemporaryDirectory(dir=opt.out) as work:
        pairs,offsets=programs(shader,opt.includes,opt.bin,Path(work))
    parts,textures,matrix=scene_data(opt.assets)
    sun=lighting(opt.assets,parts);pose=extract_views()[0]
    renderer=Sun(1280,720,pairs,offsets,parts,textures,False)
    first=None;results=[]
    try:
        for time in [0.,6.25,23.4,73.4]:
            full,depth,origin=renderer.render(pose,matrix,time,sun,True)
            record=compare_depth(parts,sun,origin,depth)
            print('Projection',time,record,file=sys.stderr,flush=True)
            base,raw,_=renderer.render(pose,matrix,time,sun,False)
            assert not raw.any()
            dark=np.asarray(base.convert('L'),dtype='f')-np.asarray(full.convert('L'),dtype='f')
            if first is None:first=depth
            outfile=opt.out/('direct_%04d.png'%round(time*100));full.save(outfile)
            row=dict(t=time,depth=record,darker_pixels_over_10=int((dark>10).sum()),brighter_pixels_over_10=int((dark< -10).sum()),
                changed_shadow_texels_vs_start_over_10mm=int((np.abs(depth-first)*RANGE>.01).sum()),
                image=outfile.name,sha256=sha(outfile))
            print(row,file=sys.stderr,flush=True);results.append(row)
    finally:renderer.close()
    return dict(device=renderer.name,scene=sha(opt.assets/'TerminatorCity.unity'),shader=sha(shader),script=sha(Path(__file__)),
         width=1280,height=720,depth_width=W,depth_height=H,casters=sum(p['cast'] for p in parts),observations=results,
         scope='Independent Vulkan CPU: first and second CGPROGRAMs, directional orthographic 84 x 42 m and 40 mm comparison bias, own projection. Not a Unity or VRChat runtime result.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('assets',type=Path);p.add_argument('--includes',type=Path,required=True);p.add_argument('--bin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    print(json.dumps(run_sun(p.parse_args()),indent=2))
