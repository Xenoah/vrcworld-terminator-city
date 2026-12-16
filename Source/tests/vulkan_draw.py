"""Standalone offscreen Vulkan check of the actual Unity assets.
No Unity executable is used. Draws the package's first CGPROGRAM with the
2022.3.22f1 built-in include set using glslang and the specified Vulkan ICD.
Linear color, D3D11 macros, mono/stereo ForwardBase, sun atlas, no realtime shadows,
uncompressed level-zero textures. Requires vulkan==1.3.275.1 and Python deps.
"""
import os,sys,math,hashlib,re,json,argparse,shutil,subprocess,tempfile,ast
from pathlib import Path
import numpy as np
from PIL import Image
import yaml
from scipy.spatial.transform import Rotation
from scipy.interpolate import CubicHermiteSpline
from check_unity import documents,array,loader
from vulkan import *
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def compile_shader(shader,headers,tools,work,stereo):
    source=work/'forward.hlsl'
    source.write_text('#include "HLSLSupport.cginc"\n#include "UnityShaderVariables.cginc"\n'+shader.read_text().split('CGPROGRAM')[1].split('ENDCG')[0])
    profile='vulkan1.2' if stereo else 'vulkan1.0'
    shaders={};bindings={};offsets={}
    for stage,macro,ubo,sam in [('vert','VERTEX',0,10),('frag','FRAGMENT',16,26)]:
        dest=work/(stage+'.spv')
        cmd=[tools/'glslangValidator','-D','-V','--target-env',profile,'--auto-map-bindings','--auto-map-locations','--hlsl-dx9-compatible',
             '--shift-UBO-binding',str(ubo),'--shift-texture-binding',str(sam),'--shift-sampler-binding',str(sam),'-S',stage,'-e',stage,
             '-I'+str(headers),'-DSHADER_TARGET=35','-DSHADER_API_D3D11','-DUNITY_PASS_FORWARDBASE','-DDIRECTIONAL','-DLIGHTPROBE_SH',
             '-DSHADER_STAGE_'+macro,'-o',dest,source]
        if stereo:cmd.insert(-3,'-DSTEREO_INSTANCING_ON')
        subprocess.run(cmd,check=True,stdout=sys.stderr)
        subprocess.run([tools/'spirv-val','--target-env',profile,dest],check=True)
        dis=subprocess.check_output([tools/'spirv-dis',dest],text=True)
        names={(s,n):name for s,n,name in re.findall(r'OpMemberName %(\S+) (\d+) "([^"]+)"',dis)}
        for s,n,i in re.findall(r'OpMemberDecorate %(\S+) (\d+) Offset (\d+)',dis):
            offsets[names[(s,n)]]=int(i)
        types=dict(re.findall(r'%(\S+) = OpVariable %_ptr_Uniform_(\S+) Uniform\b',dis))
        for var,binding in re.findall(r'OpDecorate %(\S+) Binding (\d+)',dis):
            key=types.get(var,var)
            if key=='UnityStereoGlobals':key='UnityPerFrame' if stage=='vert' else 'UnityPerCamera'
            bindings[key]=int(binding)
        shaders[stage]=dest.read_bytes()
    assert bindings==dict(UnityPerDraw=0,UnityPerFrame=1,_Palette=10,UnityPerCamera=16,_Global=17,_Reflections=26,_MainTex=27,_SunAtlas=28),bindings
    return shaders,offsets

def scene_data(root):
    refs={};meta={}
    for f in root.rglob('*.meta'):
        item=yaml.load(f.read_text(),Loader=loader)
        refs[item['guid']]=f.with_suffix('')
        meta[item['guid']]=item
    docs=documents(root/'TerminatorCity.unity')
    def get(ref):return docs[ref['fileID']][1]
    def obj(t):return get(t['m_GameObject'])
    def tr(t):return get(obj(t)['m_Component'][0]['component'])
    def named(n):return [t for cls,t in docs.values() if cls==n]
    def ref(q):return refs[q['guid']]
    curves={}
    for animator in named('Animator'):
        controller=documents(ref(animator['m_Controller']))
        state=next(obj for cls,obj in controller.values() if cls=='AnimatorState')
        clip=documents(ref(state['m_Motion']))[7400000][1]
        duration=clip['m_AnimationClipSettings']['m_StopTime']
        for mode in ['m_EulerCurves','m_PositionCurves']:
            for track in clip[mode]:
                t=tr(animator)
                for part in track['path'].split('/'):
                    t,=[get(k) for k in t['m_Children'] if obj(get(k))['m_Name']==part]
                keys=track['curve']['m_Curve']
                v=CubicHermiteSpline([k['time'] for k in keys],[array(k['value']) for k in keys],[array(k['outSlope']) for k in keys])
                assert all((array(k['inSlope'])==array(k['outSlope'])).all() for k in keys)
                curves.setdefault(id(t),{})[mode]=(v,duration)
    assert len(curves)==23
    def matrix(t,time):
        p=array(t['m_LocalPosition'])
        r=Rotation.from_quat(array(t['m_LocalRotation'],'xyzw'))
        for key,(fn,period) in curves.get(id(t),{}).items():
            value=fn(time%period)
            if key=='m_EulerCurves':
                assert np.count_nonzero(np.abs(value)>1.e-6)<=1
                r=Rotation.from_rotvec(value,degrees=True)
            else:p=value
        m=np.eye(4);m[:3,:3]=r.as_matrix()@np.diag(array(t['m_LocalScale']));m[:3,3]=p
        if t['m_Father']['fileID']:m=matrix(get(t['m_Father']),time)@m
        return m
    mats={};textures={};parts=[]
    def texture(record):
        guid=record['m_Texture'].get('guid')
        if guid not in textures:
            if not guid:textures[guid]=(1,1,b'\xff'*4,False,True,False)
            else:
                settings=meta[guid]['TextureImporter']
                with Image.open(refs[guid]) as im:
                    pixels=np.asarray(im.convert('RGBA'))[::-1].copy()
                    tex=settings['textureSettings']
                    textures[guid]=(*im.size,pixels.tobytes(),bool(settings['mipmaps']['sRGBTexture']),bool(tex['wrapU']),bool(tex['filterMode']))
        return guid
    def material(source):
        if source in mats:return mats[source]
        raw=documents(source)[2100000][1]
        assert ref(raw['m_Shader'])==root/'LunarSurface.shader'
        saved=raw['m_SavedProperties']
        p={k:float(v) for item in saved['m_Floats'] for k,v in item.items()}
        p.update({k:array(v,'rgba') for item in saved['m_Colors'] for k,v in item.items()})
        assert (p['_Color']==1).all() and p['_Cull']==2
        tex={k:texture(t) for item in saved['m_TexEnvs'] for k,t in item.items()}
        w,h=textures[tex['_SunAtlas']][:2]
        p['_SunAtlas_TexelSize']=[1./w,1./h,w,h]
        transparent=p['_Opacity']<1
        assert (p['_ZWrite'],p['_SrcBlend'],p['_DstBlend'])==((0,5,10) if transparent else (1,1,0))
        data=dict(name=raw['m_Name'],tex=tex,properties=p,glass=transparent,queue=raw['m_CustomRenderQueue'])
        mats[source]=data
        return data
    for mf in named('MeshFilter'):
        mr,=[docs[c['component']['fileID']][1] for c in obj(mf)['m_Component'] if docs[c['component']['fileID']][0]=='MeshRenderer']
        assert mr['m_Enabled']
        m=material(ref(mr['m_Materials'][0]))
        mesh=ref(mf['m_Mesh']).read_text()
        v=bytes.fromhex(re.search('_typelessdata: ([0-9a-f]+)',mesh)[1])
        idx=bytes.fromhex(re.search('m_IndexBuffer: ([0-9a-f]+)',mesh)[1])
        i32='m_IndexFormat: 1' in mesh
        parts.append(dict(vertices=v,indices=idx,count=len(idx)//(4 if i32 else 2),i32=i32,material=m,transform=tr(mf)))
    parts.sort(key=lambda p:p['material']['queue'])
    assert len(parts)==137 and len(mats)==13 and sum(x['count'] for x in parts)==675596*3
    return parts,textures,matrix

def camera(position,target,fov,w,h,offset=0.):
    p=np.array(position)*[1,1,-1]
    look=np.array(target)*[1,1,-1]-p
    look/=np.linalg.norm(look)
    u=np.cross([0.,1.,0.],look);u/=np.linalg.norm(u)
    up=np.cross(look,u)
    p+=offset*u
    view=np.eye(4);view[:3,:3]=np.array([u,up,look]);view[:3,3]=-view[:3,:3]@p
    f=1/math.tan(math.radians(fov*.5))
    z0=.05;z1=2200.
    proj=np.array([[f*h/w,0,0,0],[0,-f,0,0],[0,0,z1/(z1-z0),-z0*z1/(z1-z0)],[0,0,1,0]])
    return p,proj@view
HOST=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT
COLOR=VK_FORMAT_R8G8B8A8_SRGB
DEPTH=VK_FORMAT_D32_SFLOAT
UBO=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER
COMBINED=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER
class Renderer:
    def __init__(self,w,h,shaders,offsets,parts,textures,stereo):
        self.layers=2 if stereo else 1
        self.w=w;self.h=h;self.offsets=offsets;self.parts=parts
        self.finalizers=[];self.buffers=[]
        app=VkApplicationInfo(pApplicationName='Terminator City',applicationVersion=1,apiVersion=VK_MAKE_VERSION(1,2 if stereo else 0,0))
        self.inst=vkCreateInstance(VkInstanceCreateInfo(pApplicationInfo=app),None)
        gpu=vkEnumeratePhysicalDevices(self.inst)[0]
        self.name=vkGetPhysicalDeviceProperties(gpu).deviceName
        self.mem=vkGetPhysicalDeviceMemoryProperties(gpu)
        ix=next(i for i,x in enumerate(vkGetPhysicalDeviceQueueFamilyProperties(gpu)) if x.queueFlags&VK_QUEUE_GRAPHICS_BIT)
        q=VkDeviceQueueCreateInfo(queueFamilyIndex=ix,queueCount=1,pQueuePriorities=[1.])
        extra={}
        if stereo:
            caps=VkPhysicalDeviceVulkan12Features()
            f=VkPhysicalDeviceFeatures2(pNext=caps)
            vkGetPhysicalDeviceFeatures2(gpu,f)
            assert caps.shaderOutputLayer and f.features.geometryShader, 'Vulkan 1.2 stereo requires shaderOutputLayer and geometryShader'
            extra=dict(pEnabledFeatures=VkPhysicalDeviceFeatures(geometryShader=True),pNext=VkPhysicalDeviceVulkan12Features(shaderOutputLayer=True))
        self.dev=vkCreateDevice(gpu,VkDeviceCreateInfo(pQueueCreateInfos=[q],**extra),None)
        self.queue=vkGetDeviceQueue(self.dev,ix,0)
        self.pool=self.create(vkCreateCommandPool,vkDestroyCommandPool,VkCommandPoolCreateInfo(queueFamilyIndex=ix,flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT))
        self.cmd=vkAllocateCommandBuffers(self.dev,VkCommandBufferAllocateInfo(commandPool=self.pool,level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,commandBufferCount=1))[0]
        self.ext=VkExtent2D(width=w,height=h)
        self.area=VkRect2D(offset=VkOffset2D(x=0,y=0),extent=self.ext)
        self.target=self.image(w,h,COLOR,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT,self.layers)
        self.depth=self.image(w,h,DEPTH,VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT,self.layers)
        self.download=self.buffer(w*h*4*self.layers,VK_BUFFER_USAGE_TRANSFER_DST_BIT)
        self.setup_pass()
        self.setup_pipeline(shaders)
        self.begin()
        self.tex={k:self.texture(*v) for k,v in textures.items()}
        self.submit()
        self.setup_draws()
    def create(self,func,destroy,info):
        x=func(self.dev,info,None)
        self.finalizers.append((destroy,x))
        return x
    def alloc(self,req,flags):
        i=next(i for i in range(self.mem.memoryTypeCount) if req.memoryTypeBits&(1<<i) and self.mem.memoryTypes[i].propertyFlags&flags==flags)
        m=vkAllocateMemory(self.dev,VkMemoryAllocateInfo(allocationSize=req.size,memoryTypeIndex=i),None)
        self.buffers.append(m)
        return m
    def buffer(self,size,usage,data=None):
        buf=self.create(vkCreateBuffer,vkDestroyBuffer,VkBufferCreateInfo(size=size,usage=usage,sharingMode=VK_SHARING_MODE_EXCLUSIVE))
        mem=self.alloc(vkGetBufferMemoryRequirements(self.dev,buf),HOST)
        vkBindBufferMemory(self.dev,buf,mem,0)
        if data is not None:self.write(mem,data)
        return buf,mem
    def write(self,mem,data):
        mapped=vkMapMemory(self.dev,mem,0,len(data),0)
        mapped[:]=data
        vkUnmapMemory(self.dev,mem)
    def image(self,w,h,fmt,usage,layers=1):
        img=self.create(vkCreateImage,vkDestroyImage,VkImageCreateInfo(imageType=VK_IMAGE_TYPE_2D,format=fmt,
            extent=VkExtent3D(width=w,height=h,depth=1),mipLevels=1,arrayLayers=layers,samples=VK_SAMPLE_COUNT_1_BIT,
            tiling=VK_IMAGE_TILING_OPTIMAL,usage=usage,sharingMode=VK_SHARING_MODE_EXCLUSIVE,initialLayout=VK_IMAGE_LAYOUT_UNDEFINED))
        m=self.alloc(vkGetImageMemoryRequirements(self.dev,img),VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT)
        vkBindImageMemory(self.dev,img,m,0)
        region=VkImageSubresourceRange(aspectMask=VK_IMAGE_ASPECT_DEPTH_BIT if fmt==DEPTH else VK_IMAGE_ASPECT_COLOR_BIT,
            baseMipLevel=0,levelCount=1,baseArrayLayer=0,layerCount=layers)
        view=self.create(vkCreateImageView,vkDestroyImageView,VkImageViewCreateInfo(image=img,viewType=VK_IMAGE_VIEW_TYPE_2D_ARRAY if layers>1 else VK_IMAGE_VIEW_TYPE_2D,format=fmt,subresourceRange=region))
        return img,view,region
    def begin(self):
        vkResetCommandBuffer(self.cmd,0)
        vkBeginCommandBuffer(self.cmd,VkCommandBufferBeginInfo(flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT))
    def submit(self):
        vkEndCommandBuffer(self.cmd)
        vkQueueSubmit(self.queue,1,[VkSubmitInfo(pCommandBuffers=[self.cmd])],VK_NULL_HANDLE)
        vkQueueWaitIdle(self.queue)
    @staticmethod
    def region(w,h,layers=1):
        return VkBufferImageCopy(imageSubresource=VkImageSubresourceLayers(aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,layerCount=layers),
            imageExtent=VkExtent3D(width=w,height=h,depth=1))
    def barrier(self,im,src,dst,old,new,before,after):
        barrier=VkImageMemoryBarrier(srcAccessMask=src,dstAccessMask=dst,oldLayout=old,newLayout=new,
            srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,image=im[0],subresourceRange=im[2])
        vkCmdPipelineBarrier(self.cmd,before,after,0,0,None,0,None,1,[barrier])
    def texture(self,w,h,data,srgb,clamp,linear):
        im=self.image(w,h,COLOR if srgb else VK_FORMAT_R8G8B8A8_UNORM,VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT)
        b,m=self.buffer(len(data),VK_BUFFER_USAGE_TRANSFER_SRC_BIT,data)
        self.barrier(im,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
            VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT)
        vkCmdCopyBufferToImage(self.cmd,b,im[0],VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,[self.region(w,h)])
        self.barrier(im,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,
            VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_VERTEX_SHADER_BIT|VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT)
        f=VK_FILTER_LINEAR if linear else VK_FILTER_NEAREST
        wrap=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE if clamp else VK_SAMPLER_ADDRESS_MODE_REPEAT
        smp=self.create(vkCreateSampler,vkDestroySampler,VkSamplerCreateInfo(magFilter=f,minFilter=f,mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,
            addressModeU=wrap,addressModeV=wrap,addressModeW=wrap,minLod=0.,maxLod=0.))
        return VkDescriptorImageInfo(sampler=smp,imageView=im[1],imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL)
    def setup_pass(self):
        def attachment(fmt,layout):
            return VkAttachmentDescription(format=fmt,samples=VK_SAMPLE_COUNT_1_BIT,loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,storeOp=VK_ATTACHMENT_STORE_OP_STORE,
                stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
                initialLayout=VK_IMAGE_LAYOUT_UNDEFINED,finalLayout=layout)
        attach=[attachment(COLOR,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL),attachment(DEPTH,VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL)]
        sub=VkSubpassDescription(pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,
            pColorAttachments=[VkAttachmentReference(attachment=0,layout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL)],
            pDepthStencilAttachment=VkAttachmentReference(attachment=1,layout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL))
        self.renderPass=self.create(vkCreateRenderPass,vkDestroyRenderPass,VkRenderPassCreateInfo(pAttachments=attach,pSubpasses=[sub]))
        self.fb=self.create(vkCreateFramebuffer,vkDestroyFramebuffer,VkFramebufferCreateInfo(renderPass=self.renderPass,pAttachments=[self.target[1],self.depth[1]],
            width=self.w,height=self.h,layers=self.layers))
    def setup_pipeline(self,shaders):
        self.slots={0:UBO,1:UBO,10:COMBINED,16:UBO,17:UBO,26:COMBINED,27:COMBINED,28:COMBINED}
        descriptors=[VkDescriptorSetLayoutBinding(binding=slot,descriptorType=kind,descriptorCount=1,
            stageFlags=VK_SHADER_STAGE_VERTEX_BIT if slot<16 else VK_SHADER_STAGE_FRAGMENT_BIT) for slot,kind in self.slots.items()]
        self.dsl=self.create(vkCreateDescriptorSetLayout,vkDestroyDescriptorSetLayout,VkDescriptorSetLayoutCreateInfo(pBindings=descriptors))
        self.layout=self.create(vkCreatePipelineLayout,vkDestroyPipelineLayout,VkPipelineLayoutCreateInfo(pSetLayouts=[self.dsl]))
        stages=[]
        for key,binary in shaders.items():
            mod=self.create(vkCreateShaderModule,vkDestroyShaderModule,VkShaderModuleCreateInfo(codeSize=len(binary),pCode=binary))
            stages.append(VkPipelineShaderStageCreateInfo(stage=VK_SHADER_STAGE_VERTEX_BIT if key=='vert' else VK_SHADER_STAGE_FRAGMENT_BIT,module=mod,pName=key))
        binding=VkVertexInputBindingDescription(binding=0,stride=40,inputRate=VK_VERTEX_INPUT_RATE_VERTEX)
        attrs=[VkVertexInputAttributeDescription(location=i,binding=0,format=VK_FORMAT_R8G8B8A8_UNORM if i==3 else VK_FORMAT_R32G32B32_SFLOAT,offset=off)
               for i,off in enumerate([0,12,28,24])]
        vin=VkPipelineVertexInputStateCreateInfo(pVertexBindingDescriptions=[binding],pVertexAttributeDescriptions=attrs)
        ia=VkPipelineInputAssemblyStateCreateInfo(topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST)
        viewport=VkViewport(x=0.,y=0.,width=float(self.w),height=float(self.h),minDepth=0.,maxDepth=1.)
        vp=VkPipelineViewportStateCreateInfo(pViewports=[viewport],pScissors=[self.area])
        rast=VkPipelineRasterizationStateCreateInfo(polygonMode=VK_POLYGON_MODE_FILL,cullMode=VK_CULL_MODE_BACK_BIT,frontFace=VK_FRONT_FACE_CLOCKWISE,lineWidth=1.)
        msaa=VkPipelineMultisampleStateCreateInfo(rasterizationSamples=VK_SAMPLE_COUNT_1_BIT)
        self.pipelines={}
        for glass in (False,True):
            depth=VkPipelineDepthStencilStateCreateInfo(depthTestEnable=True,depthWriteEnable=not glass,depthCompareOp=VK_COMPARE_OP_LESS_OR_EQUAL)
            blend=VkPipelineColorBlendAttachmentState(blendEnable=glass,srcColorBlendFactor=VK_BLEND_FACTOR_SRC_ALPHA,dstColorBlendFactor=VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA,
                colorBlendOp=VK_BLEND_OP_ADD,srcAlphaBlendFactor=VK_BLEND_FACTOR_ONE,dstAlphaBlendFactor=VK_BLEND_FACTOR_ZERO,alphaBlendOp=VK_BLEND_OP_ADD,colorWriteMask=15)
            color=VkPipelineColorBlendStateCreateInfo(pAttachments=[blend])
            info=VkGraphicsPipelineCreateInfo(pStages=stages,pVertexInputState=vin,pInputAssemblyState=ia,pViewportState=vp,
                pRasterizationState=rast,pMultisampleState=msaa,pDepthStencilState=depth,pColorBlendState=color,
                layout=self.layout,renderPass=self.renderPass,subpass=0,basePipelineIndex=-1)
            pipe=vkCreateGraphicsPipelines(self.dev,VK_NULL_HANDLE,1,[info],None)[0]
            self.finalizers.append((vkDestroyPipeline,pipe))
            self.pipelines[glass]=pipe
    def pack(self,props):
        block=bytearray(1280)
        for name,v in props.items():
            if name not in self.offsets:continue
            start=self.offsets[name]
            a=np.asarray(v,dtype='<f4')
            raw=(a if name=='unity_StereoWorldSpaceCameraPos' else a.swapaxes(-1,-2) if a.ndim>=2 else a).tobytes()
            block[start:start+len(raw)]=raw
        return bytes(block)
    def setup_draws(self):
        n=len(self.parts)
        sizes=[VkDescriptorPoolSize(type=k,descriptorCount=n*4) for k in [COMBINED,UBO]]
        pool=self.create(vkCreateDescriptorPool,vkDestroyDescriptorPool,VkDescriptorPoolCreateInfo(maxSets=n,pPoolSizes=sizes))
        sets=vkAllocateDescriptorSets(self.dev,VkDescriptorSetAllocateInfo(descriptorPool=pool,pSetLayouts=[self.dsl]*n))
        self.view=self.buffer(1280,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT)
        self.eye=self.buffer(1280,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT)
        for ds,part in zip(sets,self.parts):
            mat=part['material'];tex=mat['tex']
            part['ds']=ds
            part['vb']=self.buffer(len(part['vertices']),VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,part['vertices'])[0]
            part['ib']=self.buffer(len(part['indices']),VK_BUFFER_USAGE_INDEX_BUFFER_BIT,part['indices'])[0]
            part['draw']=self.buffer(1280,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT)
            surf=self.buffer(1280,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,self.pack(mat['properties']))
            writes=[]
            for slot,uniform in [(0,part['draw']),(1,self.view),(16,self.eye),(17,surf)]:
                info=VkDescriptorBufferInfo(buffer=uniform[0],offset=0,range=1280)
                writes.append(VkWriteDescriptorSet(dstSet=ds,dstBinding=slot,descriptorType=UBO,descriptorCount=1,pBufferInfo=[info]))
            for slot,key in [(10,'_Palette'),(26,'_Reflections'),(27,'_MainTex'),(28,'_SunAtlas')]:
                writes.append(VkWriteDescriptorSet(dstSet=ds,dstBinding=slot,descriptorType=COMBINED,descriptorCount=1,pImageInfo=[self.tex[tex[key]]]))
            vkUpdateDescriptorSets(self.dev,len(writes),writes,0,None)
    def frame(self,camera_data,matrix,time,offset=0.,ipd=.064):
        if self.layers==1:
            pos,vp=camera(*camera_data[:3],self.w,self.h,offset)
            self.write(self.view[1],self.pack({'unity_MatrixVP':vp}))
            self.write(self.eye[1],self.pack({'_WorldSpaceCameraPos':pos}))
        else:
            pos,vp=zip(*(camera(*camera_data[:3],self.w,self.h,d) for d in [-ipd*.5,ipd*.5]))
            values=self.pack({'unity_StereoMatrixVP':vp,'unity_StereoWorldSpaceCameraPos':np.c_[pos,np.ones(2)]})
            self.write(self.view[1],values)
            self.write(self.eye[1],values)
        self.begin()
        clear=[VkClearValue(color=VkClearColorValue(float32=[0,0,0,1])),VkClearValue(depthStencil=VkClearDepthStencilValue(depth=1.,stencil=0))]
        rp=VkRenderPassBeginInfo(renderPass=self.renderPass,framebuffer=self.fb,renderArea=self.area,pClearValues=clear)
        vkCmdBeginRenderPass(self.cmd,rp,VK_SUBPASS_CONTENTS_INLINE)
        state=None
        for part in self.parts:
            model=matrix(part['transform'],time)
            self.write(part['draw'][1],self.pack({'unity_ObjectToWorld':model,'unity_WorldToObject':np.linalg.inv(model)}))
            glass=part['material']['glass']
            if glass!=state:
                vkCmdBindPipeline(self.cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,self.pipelines[glass])
                state=glass
            vkCmdBindDescriptorSets(self.cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,self.layout,0,1,[part['ds']],0,None)
            vkCmdBindVertexBuffers(self.cmd,0,1,[part['vb']],[0])
            vkCmdBindIndexBuffer(self.cmd,part['ib'],0,VK_INDEX_TYPE_UINT32 if part['i32'] else VK_INDEX_TYPE_UINT16)
            vkCmdDrawIndexed(self.cmd,part['count'],self.layers,0,0,0)
        vkCmdEndRenderPass(self.cmd)
        self.barrier(self.target,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
            VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT)
        vkCmdCopyImageToBuffer(self.cmd,self.target[0],VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,self.download[0],1,[self.region(self.w,self.h,self.layers)])
        barrier=VkMemoryBarrier(srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,dstAccessMask=VK_ACCESS_HOST_READ_BIT)
        vkCmdPipelineBarrier(self.cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,[barrier],0,None,0,None)
        self.submit()
        raw=vkMapMemory(self.dev,self.download[1],0,self.w*self.h*4*self.layers,0)
        data=bytes(raw)
        vkUnmapMemory(self.dev,self.download[1])
        size=self.w*self.h*4
        return [Image.frombytes('RGBA',(self.w,self.h),data[i*size:(i+1)*size]).convert('RGB') for i in range(self.layers)]
    def close(self):
        vkDeviceWaitIdle(self.dev)
        for fn,handle in reversed(self.finalizers):fn(self.dev,handle,None)
        for m in self.buffers:vkFreeMemory(self.dev,m,None)
        vkDestroyDevice(self.dev,None)
        vkDestroyInstance(self.inst,None)

def extract_views():
    js=Path(__file__).resolve().parents[1]/'src'/'view.js'
    s=js.read_text().split('const views=')[1].split(';')[0]
    return ast.literal_eval(s)
def rgbdiff(a,b):
    x=np.asarray(a,dtype='f');y=np.asarray(b,dtype='f')
    assert x.shape==y.shape
    return float(np.abs(x-y).mean())
def stats(a,b):
    x=np.asarray(a.convert('L'),dtype='f');y=np.asarray(b.convert('L'),dtype='f')
    assert x.shape==y.shape and min(x.std(),y.std())>10
    return dict(luma_mae=round(float(np.abs(x-y).mean()),5),luma_correlation=round(float(np.corrcoef(x.flat,y.flat)[0,1]),6))
def run(opt):
    opt.out.mkdir(exist_ok=True,parents=True)
    shader=opt.assets/'LunarSurface.shader'
    with tempfile.TemporaryDirectory(dir=opt.out) as work:
        mono=compile_shader(shader,opt.includes,opt.bin,Path(work),False)
        stereo=compile_shader(shader,opt.includes,opt.bin,Path(work),True)
    parts,textures,matrix=scene_data(opt.assets)
    views=extract_views()
    assert len(views)==13
    stored=[];centers=[];eyes=[];motion=[]
    def save(im,key):
        dest=opt.out/(key+'.png')
        im.save(dest)
        stored.append(dict(name=dest.name,sha256=sha(dest),width=im.width,height=im.height))
    source=opt.assets.resolve().parents[1]
    renderer=Renderer(1600,900,*mono,parts,textures,False);device=renderer.name
    try:
        for i,pose in enumerate(views):
            im,=renderer.frame(pose,matrix,0.)
            web=source/'Views'/f'shot{i}.png'
            result=stats(im,Image.open(web))
            print('mono',i+1,result,file=sys.stderr,flush=True)
            assert result['luma_correlation']>.90
            centers.append(dict(view=i+1,t=0.,reference_sha256=sha(web),**result))
            if i in (0,8):save(im,'mono_%02d'%(i+1))
    finally:renderer.close()
    trials=[(i,0.) for i in range(13)]+[(0,6.25),(0,23.4),(2,28.8),(5,9.75),(8,11.3),(8,29.4)]
    refs={}
    renderer=Renderer(1024,576,*mono,parts,textures,False)
    assert device==renderer.name
    try:
        for i,t in trials:
            poses=[]
            for d in [-.032,.032]:
                im,=renderer.frame(views[i],matrix,t,offset=d)
                poses.append(im)
            refs[i,t]=poses
            print('pair',i+1,t,file=sys.stderr,flush=True)
    finally:renderer.close()
    renderer=Renderer(1024,576,*stereo,parts,textures,True)
    assert device==renderer.name
    try:
        for i,t in trials:
            a,b=renderer.frame(views[i],matrix,t)
            refL,refR=refs[i,t]
            errors=[rgbdiff(a,refL),rgbdiff(b,refR)]
            swapped=[rgbdiff(a,refR),rgbdiff(b,refL)]
            print('stereo',i+1,t,'same',errors,'swapped',swapped,file=sys.stderr,flush=True)
            assert max(errors)<.25 and min(swapped)>1.
            record=dict(view=i+1,t=t,rgb_mae_vs_mono=np.round(errors,6).tolist(),rgb_mae_vs_opposite=np.round(swapped,6).tolist())
            if t==0. and i in (4,7,12):
                record['webgl']=[]
                for eye,frame in zip(['L','R'],[a,b]):
                    web=source/'Checks/Stereo'/('eye%02d_%s.png'%(i+1,eye))
                    result=stats(frame,Image.open(web))
                    assert result['luma_correlation']>.90
                    record['webgl'].append(dict(eye=eye,reference_sha256=sha(web),**result))
                    save(frame,'instanced_%02d_%s'%(i+1,eye))
            if t!=0.:
                diff=np.abs(np.asarray(a,dtype='f')-np.asarray(refs[i,0.][0],dtype='f'))
                changed=int(np.sum(diff.max(axis=-1)>10.))
                assert changed>=20,(i,t,changed)
                motion.append(dict(view=i+1,t=t,changed_pixels_left_vs_t0_over_10_levels=changed))
                if (i,t) in [(0,6.25),(8,11.3)]:save(a,'motion_%02d_L'%(i+1))
            eyes.append(record)
    finally:renderer.close()
    counts=dict(center_views=len(centers),independent_eye_draws=2*len(trials),instanced_draws=len(trials),
        eye_layers=2*len(trials),motion_comparisons=len(motion),draws_per_pass=len(parts),triangles_per_eye=sum(p['count'] for p in parts)//3)
    return dict(device=device,scene=sha(opt.assets/'TerminatorCity.unity'),shader=sha(shader),script=sha(Path(__file__)),counts=counts,
        glslang=subprocess.check_output([opt.bin/'glslangValidator','--version'],text=True).splitlines()[0],
        center_size=[1600,900],eye_size=[1024,576],ipd_m=.064,stereo_instance_count=2,
        channels='Luma via Pillow L, absolute differences 0 to 255. RGB MAE all pixels and channels.',
        scope='Vulkan offscreen. Unmodified first CGPROGRAM, D3D11 defines, glslang SPIR-V, linear ForwardBase, no realtime shadows, MSAA, texture compression or mipmaps. Not a Unity or VRChat capture.',
        centers=centers,stereo=eyes,motion=motion,stored=stored)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('assets',type=Path);p.add_argument('--includes',type=Path,required=True);p.add_argument('--bin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    print(json.dumps(run(p.parse_args()),indent=2))
