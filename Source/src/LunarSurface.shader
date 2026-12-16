Shader "TerminatorCity/LunarSurface"
{
    Properties
    {
        [NoScaleOffset] _Reflections ("Local radiance", 2D) = "black" {}
        [NoScaleOffset] _Palette ("Finish palette", 2D) = "white" {}
        _Color ("Base tint", Color) = (1,1,1,1)
        _MainTex ("Surface", 2D) = "white" {}
        _SunAtlas ("Sun depth RG", 2D) = "white" {}
        _Metal ("Metal", Range(0,1)) = 0.4
        _Rough ("Roughness", Range(0.06,1)) = 0.48
        _Emission ("Emission", Float) = 0
        _Glyph ("Lettering", Float) = 0
        _Planet ("Orbital", Float) = 0
        _Bump ("Relief", Float) = 0
        _Opacity ("Opacity", Float) = 1
        [HideInInspector] _Cull ("Culling", Float) = 2
        [HideInInspector] _ZWrite ("Depth", Float) = 1
        [HideInInspector] _SrcBlend ("Source", Float) = 1
        [HideInInspector] _DstBlend ("Destination", Float) = 0
        [HideInInspector] _AxisU ("U", Vector) = (1,0,0,0)
        [HideInInspector] _AxisV ("V", Vector) = (0,1,0,0)
        [HideInInspector] _Sun ("Sun", Vector) = (-.77,.38,.52,0)
        [HideInInspector] _Centre ("Origin", Vector) = (0,0,-21,105)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "DisableBatching"="True" }
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            Cull [_Cull]
            ZWrite [_ZWrite]
            Blend [_SrcBlend] [_DstBlend]
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma multi_compile_fwdbase nolightmap nodirlightmap nodynlightmap novertexlight
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            #include "AutoLight.cginc"
            struct VIn
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float3 uv : TEXCOORD0;
                float4 illumination : COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct VOut
            {
                float4 pos : SV_POSITION;
                float3 world : TEXCOORD0;
                float3 normal : TEXCOORD1;
                float2 uv : TEXCOORD2;
                float4 illumination : TEXCOORD3;
                float3 tint : TEXCOORD5;
                float3 finish : TEXCOORD6;
                SHADOW_COORDS(4)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            sampler2D _Reflections, _MainTex, _SunAtlas, _Palette;
            float4 _Color, _Centre, _SunAtlas_TexelSize, _Sun, _AxisU, _AxisV;
            float _Metal, _Rough, _Emission, _Bump, _Opacity, _Planet, _Glyph;
            VOut vert (VIn v)
            {
                VOut o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(VOut,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos=UnityObjectToClipPos(v.vertex);
                o.world=mul(unity_ObjectToWorld,v.vertex).xyz;
                o.normal=UnityObjectToWorldNormal(v.normal);
                o.uv=v.uv.xy;
                float3 srgb=tex2Dlod(_Palette,float4(v.uv.z,.75,0,0)).rgb;
                o.tint=lerp(srgb/12.92,pow((srgb+.055)/1.055,2.4),step(.04045,srgb));
                o.finish=tex2Dlod(_Palette,float4(v.uv.z,.25,0,0)).rgb*float3(2.55,2.55,5.1);
                o.illumination=v.illumination;
                TRANSFER_SHADOW(o);
                return o;
            }
            float sampleDepth(float2 uv, float d)
            {
                float2 code=tex2Dlod(_SunAtlas,float4(uv,0,0)).rg;
                return step(d,dot(code,float2(65280.,255.))/65535.);
            }
            float sunlight(float3 P,float3 N,float edge)
            {
                float pixel=_SunAtlas_TexelSize.x;
                float3 v=P-_Centre.xyz+N*(pixel*_Centre.w*1.64+.003);
                float2 p=float2(dot(_AxisU.xyz,v),dot(_AxisV.xyz,v))/(2.*_Centre.w)+.5;
                if(any(p<.001)||any(p>.999)) return edge;
                float d=(185.-dot(_Sun.xyz,v)-.011)/370.;
                float2 ip=p/pixel-.5;
                float2 w=frac(ip),uv=(floor(ip)+.5)*pixel;
                float r0=lerp(sampleDepth(uv,d),sampleDepth(uv+float2(pixel,0),d),w.x);
                float r1=lerp(sampleDepth(uv+float2(0,pixel),d),sampleDepth(uv+pixel,d),w.x);
                return lerp(r0,r1,w.y);
            }
            float3 relief(float3 n,float3 p,float h)
            {
                float3 a=ddx(p),b=ddy(p);
                float3 s=cross(b,n),t=cross(n,a);
                float det=dot(a,s);
                float3 g=sign(det)*(ddx(h)*s+ddy(h)*t);
                return normalize(n-saturate(length(g)/max(abs(det),1.e-9)/.42)*.42*normalize(g+1.e-15));
            }
            float3 tone(float3 x)
            {
                x=max(0.,x);
                return saturate(x*(2.15*x+.088)/(x*(2.09*x+.58)+.22));
            }
            // Eight local captures, six prefiltered lobes. Each strip has two guard
            // pixels on all sides to make the equirectangular wrap continuous.
            float3 radianceAt(float2 tile, float2 uv, float level){
              float3 layoutUVW=float3(0.,0.,504.);
              if(level>=1.)layoutUVW=float3(0.,256.,248.);
              if(level>=2.)layoutUVW=float3(256.,256.,120.);
              if(level>=3.)layoutUVW=float3(384.,256.,56.);
              if(level>=4.)layoutUVW=float3(448.,256.,24.);
              if(level>=5.)layoutUVW=float3(480.,256.,12.);
              float2 pixel=tile+layoutUVW.xy+2.+uv*float2(layoutUVW.z,.5*layoutUVW.z);
              float3 x=tex2D(_Reflections,float2(pixel.x/2048.,1.-pixel.y/1024.)).rgb;
              return 4.*x*x;
            }
            float3 boxRay(float3 p,float3 r,float3 probe,float3 centre,float3 halfsize){
              float3 inside=clamp(p-centre,-halfsize+.035,halfsize-.035);
              float3 signR=step(float3(0.,0.,0.),r)*2.-1.;
              float3 hits=(halfsize-inside*signR)/max(float3(.0001,.0001,.0001),abs(r));
              return normalize(inside+(centre-probe)+r*min(min(hits.x,hits.y),hits.z));
            }
            float3 reflectedLight(float3 p,float3 r,float rough){
              float2 tile=float2(0.,0.);
              bool inner=p.y>-.1 && p.y<3.95;
              if(inner && abs(p.x)<18.2 && abs(p.z)<=5.1){
                tile=float2(512.,0.);
                r=boxRay(p,r,float3(0.,1.61,0.),float3(0.,1.88,0.),float3(18.,1.88,5.05));
              }else if(inner && abs(p.x)<6.2 && p.z>5.1 && p.z<27.1){
                if(p.z<11.24){
                  tile=float2(1024.,512.);
                  r=boxRay(p,r,float3(0.,1.58,7.5),float3(0.,1.63,8.),float3(2.03,1.63,3.2));
                }else if(p.z<21.6){
                  tile=float2(1024.,0.);
                  r=boxRay(p,r,float3(0.,1.58,16.4),float3(0.,1.78,16.4),float3(6.2,1.78,5.2));
                }else{
                  tile=float2(1536.,0.);
                  r=boxRay(p,r,float3(-.4,1.52,24.),float3(.72,1.63,24.),float3(3.2,1.63,2.9));
                }
              }else if(p.z>41.)tile=float2(512.,512.);
              else if(p.z>22.)tile=float2(1536.,512.);
              else if(p.x>29.)tile=float2(0.,512.);
              else if(abs(p.x)<28. && p.z< -5. && p.z> -33. && p.y<11.){
                r=boxRay(p,r,float3(0.,1.2,-13.),float3(0.,4.,-19.),float3(34.,6.6,14.));
              }
              float2 uv=float2(.5+atan2(r.z,r.x+1.e-6)*.159154943,.5-asin(clamp(r.y,-1.,1.))*.318309886);
              float level=clamp(7.14*rough-.53,0.,5.);
              float low=floor(level);
              return lerp(radianceAt(tile,uv,low),radianceAt(tile,uv,low+1.),level-low);
            }
            float4 frag (VOut i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float4 surface=tex2D(_MainTex,i.uv);
                if(_Glyph>.5)clip(surface.a-.45);
                float3 base=_Color.rgb*surface.rgb;
                #if defined(UNITY_COLORSPACE_GAMMA)
                    base=GammaToLinearSpace(base);
                #endif
                base*=i.tint;
                float metal=saturate(i.finish.x*_Metal);
                float rough=saturate(i.finish.y*_Rough);
                float emission=i.finish.z*_Emission;
                // The source data uses a right-handed frame, mirrored in Z for Unity.
                const float3 flip=float3(1,1,-1);
                float3 P=flip*i.world,N=normalize(flip*i.normal);
                float3 n=relief(N,P,surface.g*_Bump*.069);
                float3 v=normalize(flip*_WorldSpaceCameraPos.xyz-P),h=normalize(v+_Sun.xyz);
                float nl=max(0.,dot(n,_Sun.xyz)),nv=max(.001,dot(n,v));
                float nh=max(0.,dot(n,h)),hv=max(0.,dot(h,v));
                float3 f0=lerp(float3(.04,.04,.04),base,metal);
                float3 F=f0+(1.-f0)*pow(saturate(1.-hv),5.);
                float r=max(.085,rough),k=(r+1.)*(r+1.)*.125,rr=r*r*r*r;
                float den=nh*nh*(rr-1.)+1.;
                float D=rr/max(den*den,.000001);
                float G=1./(max(.001,nv*(1.-k)+k)*max(.001,nl*(1.-k)+k));
                float shade=min(sunlight(P,N,i.illumination.a),SHADOW_ATTENUATION(i));
                float3 direct=((1.-F)*base*(1.-metal)+D*G*.25*F)*nl*float3(2.09,2.,1.86)*shade;
                float3 local=i.illumination.rgb*i.illumination.rgb*2.;
                float3 R=reflect(-v,n);
                float3 radiance=reflectedLight(P,R,r);
                float3 fr=f0+(max(1.-r,f0)-f0)*pow(saturate(1.-nv),5.);
                float3 indirect=local*base*(1.-metal*.51)+fr*(radiance*(.96-.41*r)+.046*local);
                float3 c=tone(direct+indirect+base*emission);
                if(_Planet>.5)c=base;
                float opacity=_Opacity;
                if(_Opacity<1.){
                    c=tone(.53*radiance+float3(.041,.061,.082));
                    opacity+=.096*pow(saturate(1.-nv),4.);
                }
                #if defined(UNITY_COLORSPACE_GAMMA)
                    c=LinearToGammaSpace(c);
                #endif
                return float4(c,opacity);
            }
            ENDCG
        }
        Pass
        {
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On
            ZTest LEqual
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma multi_compile_shadowcaster
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            struct VOut
            {
                V2F_SHADOW_CASTER;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            VOut vert(appdata_base v)
            {
                VOut o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(VOut,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                TRANSFER_SHADOW_CASTER_NORMALOFFSET(o)
                return o;
            }
            float4 frag(VOut i): SV_Target
            {
                SHADOW_CASTER_FRAGMENT(i)
            }
            ENDCG
        }
    }
    Fallback Off
}
