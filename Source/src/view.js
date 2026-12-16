import film from './traverse.json';
import * as T from '../working/node_modules/three/build/three.module.js';
const $=s=>document.querySelector(s), hud=$('#hud'),toast=$('#status'), stage=$('#stage');
const bytes=s=>Uint8Array.from(atob(s),q=>q.charCodeAt(0));
const unpack=async s=>(await new Response(new Blob([bytes(s)]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
let world,cam,scene,renderer,canvas,solid=[],floors=[],moving=[],tex={},mats={},drawn=false,castMap,sunCam,depthPass,sunVP;
let clock=0,paused=false,last=0,run=true,yaw=0,pitch=0,foot=new T.Vector3(0,0,1),keys={},drag=null;
const views=[
  [[0,1.62,-2.69],[0,1.62,-30],58,'01  /  OBSERVATORY'],
  [[-.92,1.62,-3.82],[-7,1.06,-29],58,'02  /  TRANSIT LINE'],
  [[10.8,1.62,-3.77],[13,2.6,-25],53,'03  /  DISH ARRAY'],
  [[0,1.62,.61],[0,1.42,11],63,'04  /  TRANSIT'],
  [[0,1.62,17.42],[-4,1.26,15.6],62,'05  /  HAB 03'],
  [[0,1.62,14.6],[4,1.35,16.45],63,'06  /  NURSERY'],
  [[-1.3,1.62,32],[1.41,1.74,56],58,'07  /  EVA DECK'],
  [[0,1.62,9.75],[.41,1.48,3],68,'08  /  PRESSURE TUBE'],
  [[-.34,1.62,24],[3.5,1.65,24],65,'09  /  SAMPLE LOCK'],
  [[34.4,1.62,-22],[2.21,3.24,-27],59,'10  /  EAST VISTA'],
  [[-17.5,1.62,32],[-17.5,-1.34,48],67,'11  /  DESCENT'],
  [[-1.12,-.98,53.17],[-.9,-1.89,69.7],56,'12  /  CRATER 07'],
  [[34.44,1.62,32.1],[67,3.54,62],34,'13  /  IBIS 12']
];
function pose(i){
  const [p,t,fov,title]=views[i];
  foot.fromArray(p);foot.y=p[1]-1.62;
  let dir=new T.Vector3().fromArray(t).sub(new T.Vector3().fromArray(p)).normalize();
  yaw=Math.atan2(-dir.x,-dir.z);pitch=Math.asin(dir.y);cam.fov=fov;cam.updateProjectionMatrix();
  toast.textContent=title;show();
}
function setView(p,t,fov){
  views.push([p,t,fov,'Survey']);pose(views.length-1);views.pop();
  foot.y=p[1]-1.62;
}
function resize(){renderer.setSize(innerWidth,innerHeight);cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix()}
function clearHUD(){hud.classList.add('hidden')}
let timer;function show(){hud.classList.remove('hidden');clearTimeout(timer);timer=setTimeout(clearHUD,4500)}
function surface(m){
 if(mats[m.id])return mats[m.id];
 const uniform=v=>({value:v});
 const material=new T.ShaderMaterial({
  uniforms:{reflections:uniform(tex.reflections),palette:uniform(tex.palette),albedo:uniform(new T.Color(m.color)),plate:uniform(tex[m.tex||'alloy']),sunMap:uniform(tex.light),mobileDepth:uniform(castMap.depthTexture),sunVP:uniform(sunVP),
  metal:uniform(m.metal),rough:uniform(m.rough),emission:uniform(m.emission),alpha:uniform(m.opacity),
  hasPlate:uniform(m.tex?1:0),chars:uniform(m.tex==='glyph'?1:0),planet:uniform(m.id==='earth'?1:0),
  bump:uniform(({weave:.032,calf:.043,fines:.118,grating:.245,gold:.16,deck:.08,alloy:.025,wood:.08})[m.tex]||0),
  pixel:uniform(1/world.shadow),extent:uniform(world.extent),axisU:uniform(new T.Vector3(...world.axisU)),axisV:uniform(new T.Vector3(...world.axisV)),
  sun:uniform(new T.Vector3(...world.sun)),origin:uniform(new T.Vector3(...world.origin))},
  side:T.FrontSide,transparent:m.opacity<1,depthWrite:m.opacity===1,
  vertexShader:`
  uniform sampler2D palette;
  attribute float finishIndex;
  attribute vec4 illumination;
  varying vec3 P,N; varying vec2 cv; varying vec4 lit; varying vec3 tint,finish;
  void main(){
   vec4 p=modelMatrix*vec4(position,1.);
   vec3 srgb=texture2D(palette,vec2(finishIndex,.75)).rgb;
   tint=mix(srgb/12.92,pow((srgb+.055)/1.055,vec3(2.4)),step(vec3(.04045),srgb));
   finish=texture2D(palette,vec2(finishIndex,.25)).rgb*vec3(2.55,2.55,5.1);
   P=p.xyz;N=mat3(modelMatrix)*normal;cv=uv;lit=illumination;
   gl_Position=projectionMatrix*viewMatrix*p;
  }`,
  fragmentShader:`
  varying vec3 P,N; varying vec2 cv; varying vec4 lit; varying vec3 tint,finish;
  uniform sampler2D reflections,plate,sunMap,mobileDepth; uniform mat4 sunVP;
  uniform vec3 albedo,sun,origin,axisU,axisV;
  uniform float alpha,hasPlate,chars,planet,pixel,extent,bump;
  float atten(vec2 uv,float d){
    vec2 enc=texture2D(sunMap,uv).rg;
    return step(d,dot(enc,vec2(65280.,255.))/65535.);
  }
  float dynamicShadow(vec3 p,vec3 n){
    vec3 q=(sunVP*vec4(p+n*.038,1.)).xyz*.5+.5;
    if(any(lessThan(q,vec3(.002)))||any(greaterThan(q,vec3(.998))))return 1.;
    vec2 m=vec2(2048.,1024.),shift=q.xy*m-.5,uv=(floor(shift)+.5)/m,w=fract(shift);
    float d=q.z-.00008;
    float a=step(d,texture2D(mobileDepth,uv).r);
    float b=step(d,texture2D(mobileDepth,uv+vec2(1./2048.,0.)).r);
    float c=step(d,texture2D(mobileDepth,uv+vec2(0.,1./1024.)).r);
    float e=step(d,texture2D(mobileDepth,uv+1./m).r);
    return mix(mix(a,b,w.x),mix(c,e,w.x),w.y);
  }
  float shadow(vec3 pos,vec3 n) {
    vec3 v=pos-origin+n*(pixel*extent*1.64+.003);
    vec2 coord=vec2(dot(axisU,v),dot(axisV,v))/(2.*extent)+.5;
    if(any(lessThan(coord,vec2(.001)))||any(greaterThan(coord,vec2(.999))))return lit.a;
    float d=(185.-dot(sun,v)-.011)/370.;
    vec2 pix=coord/pixel-.5;
    vec2 w=fract(pix),uv=(floor(pix)+.5)*pixel;
    return mix(mix(atten(uv,d),atten(uv+vec2(pixel,0.),d),w.x),
               mix(atten(uv+vec2(0.,pixel),d),atten(uv+vec2(pixel,pixel),d),w.x),w.y);
  }
  vec3 perturb(vec3 n,float h){
    vec3 a=dFdx(P),b=dFdy(P);
    vec3 s=cross(b,n),t=cross(n,a);
    float det=dot(a,s);vec3 g=sign(det)*(dFdx(h)*s+dFdy(h)*t);
    return normalize(max(abs(det),1.e-9)*n-clamp(length(g)/max(abs(det),1.e-9),0.,.42)*normalize(g+vec3(1.e-15))*abs(det));
  }
  // Eight local captures, six prefiltered lobes. Each strip has two guard
  // pixels on all sides to make the equirectangular wrap continuous.
  vec3 radianceAt(vec2 tile, vec2 uv, float level){
    vec3 layoutUVW=vec3(0.,0.,504.);
    if(level>=1.)layoutUVW=vec3(0.,256.,248.);
    if(level>=2.)layoutUVW=vec3(256.,256.,120.);
    if(level>=3.)layoutUVW=vec3(384.,256.,56.);
    if(level>=4.)layoutUVW=vec3(448.,256.,24.);
    if(level>=5.)layoutUVW=vec3(480.,256.,12.);
    vec2 pixel=tile+layoutUVW.xy+2.+uv*vec2(layoutUVW.z,.5*layoutUVW.z);
    vec3 x=texture2D(reflections,vec2(pixel.x/2048.,1.-pixel.y/1024.)).rgb;
    return 4.*x*x;
  }
  vec3 boxRay(vec3 p,vec3 r,vec3 probe,vec3 centre,vec3 halfsize){
    vec3 inside=clamp(p-centre,-halfsize+.035,halfsize-.035);
    vec3 signR=step(vec3(0.,0.,0.),r)*2.-1.;
    vec3 hits=(halfsize-inside*signR)/max(vec3(.0001,.0001,.0001),abs(r));
    return normalize(inside+(centre-probe)+r*min(min(hits.x,hits.y),hits.z));
  }
  vec3 reflectedLight(vec3 p,vec3 r,float rough){
    vec2 tile=vec2(0.,0.);
    bool inner=p.y>-.1 && p.y<3.95;
    if(inner && abs(p.x)<18.2 && abs(p.z)<=5.1){
      tile=vec2(512.,0.);
      r=boxRay(p,r,vec3(0.,1.61,0.),vec3(0.,1.88,0.),vec3(18.,1.88,5.05));
    }else if(inner && abs(p.x)<6.2 && p.z>5.1 && p.z<27.1){
      if(p.z<11.24){
        tile=vec2(1024.,512.);
        r=boxRay(p,r,vec3(0.,1.58,7.5),vec3(0.,1.63,8.),vec3(2.03,1.63,3.2));
      }else if(p.z<21.6){
        tile=vec2(1024.,0.);
        r=boxRay(p,r,vec3(0.,1.58,16.4),vec3(0.,1.78,16.4),vec3(6.2,1.78,5.2));
      }else{
        tile=vec2(1536.,0.);
        r=boxRay(p,r,vec3(-.4,1.52,24.),vec3(.72,1.63,24.),vec3(3.2,1.63,2.9));
      }
    }else if(p.z>41.)tile=vec2(512.,512.);
    else if(p.z>22.)tile=vec2(1536.,512.);
    else if(p.x>29.)tile=vec2(0.,512.);
    else if(abs(p.x)<28. && p.z< -5. && p.z> -33. && p.y<11.){
      r=boxRay(p,r,vec3(0.,1.2,-13.),vec3(0.,4.,-19.),vec3(34.,6.6,14.));
    }
    vec2 uv=vec2(.5+atan(r.z,r.x+1.e-6)*.159154943,.5-asin(clamp(r.y,-1.,1.))*.318309886);
    float level=clamp(7.14*rough-.53,0.,5.);
    float low=floor(level);
    return mix(radianceAt(tile,uv,low),radianceAt(tile,uv,low+1.),level-low);
  }
  vec3 display(vec3 x){
    x=max(vec3(0.),x);
    return clamp((x*(2.15*x+.088))/(x*(2.09*x+.58)+.22),0.,1.);
  }
  void main(){
    vec4 map=texture2D(plate,cv);
    if(chars>.5 && map.a<.45)discard;
    float metal=finish.x,rough=finish.y,emission=finish.z;
    vec3 base=albedo*tint*mix(vec3(1.),map.rgb,hasPlate);
    vec3 n=normalize(N)*(gl_FrontFacing?1.:-1.);
    vec3 normal=perturb(n,map.g*bump*.069);
    vec3 v=normalize(cameraPosition-P),h=normalize(v+sun);
    float nl=max(0.,dot(normal,sun)),nv=max(.001,dot(normal,v));
    float nh=max(0.,dot(normal,h)),hv=max(0.,dot(h,v));
    vec3 f0=mix(vec3(.04),base,metal);
    vec3 fres=f0+(1.-f0)*pow(1.-hv,5.);
    float r=max(.085,rough),k=(r+1.)*(r+1.)*.125,rr=r*r*r*r;
    float den=nh*nh*(rr-1.)+1.;
    float dist=rr/max(den*den,.000001);
    float g=1./(max(.001,nv*(1.-k)+k)*max(.001,nl*(1.-k)+k));
    vec3 direct=((1.-fres)*base*(1.-metal)+dist*g*.25*fres)*nl*vec3(2.09,2.,1.86)*min(shadow(P,n),dynamicShadow(P,n));
    vec3 local=lit.rgb*lit.rgb*2.;
    vec3 reflected=reflect(-v,normal);
    vec3 radiance=reflectedLight(P,reflected,r);
    vec3 fr=f0+(max(vec3(1.-r),f0)-f0)*pow(clamp(1.-nv,0.,1.),5.);
    vec3 indirect=local*base*(1.-metal*.51)+fr*(radiance*(.96-.41*r)+.046*local);
    vec3 colour=display(direct+indirect+base*emission);
    if(planet>.5)colour=base;
    float opacity=alpha;
    if(alpha<1.){
      colour=display(.53*radiance+vec3(.041,.061,.082));
      opacity+=.096*pow(clamp(1.-nv,0.,1.),4.);
    }
    gl_FragColor=vec4(colour,opacity);
    #include <colorspace_fragment>
  }`});
 mats[m.id]=material;return material;
}
function node(record,buf,parent){
 const obj=new T.Group();parent.add(obj);obj.name=record.name;
 obj.position.fromArray(record.p);obj.quaternion.fromArray(record.q);
 if(record.anim)moving.push([obj,record]);
 for(const s of record.solids){
    const q=new T.Quaternion(...s.q),n=new T.Vector3(0,1,0).applyQuaternion(q);
    const b={center:new T.Vector3(...s.p),half:new T.Vector3(...s.size).multiplyScalar(.5),inv:q.invert(),normal:n,name:s.name};
    (/floor|Habitat deck/i.test(s.name)?floors:solid).push(b);
 }
 for(const b of record.mesh){
  let ofs=b.offset;const read=(type,n)=>{let size=n*type.BYTES_PER_ELEMENT;let out=new type(buf.slice(ofs,ofs+size)); ofs+=size;return out};
  const mesh=new T.BufferGeometry(),v=b.vc;
  mesh.setAttribute('position',new T.BufferAttribute(read(Float32Array,3*v),3));
  mesh.setAttribute('normal',new T.BufferAttribute(read(Int8Array,3*v),3,true));
  mesh.setAttribute('illumination',new T.BufferAttribute(read(Uint8Array,4*v),4,true));
  mesh.setAttribute('uv',new T.BufferAttribute(Float32Array.from(read(Int32Array,2*v),x=>x/8192),2));
  mesh.setAttribute('finishIndex',new T.BufferAttribute(Float32Array.from(read(Uint8Array,v),x=>(x+.5)/world.palette_width),1));
  mesh.setIndex(new T.BufferAttribute(read(Uint32Array,b.tc*3),1));mesh.computeBoundingSphere();
  const part=new T.Mesh(mesh,surface(b.mat));obj.add(part);if(record.anim && b.mat.tex!=='glyph')part.layers.enable(1);
 }
 for(const g of record.kids)node(g,buf,obj)
}
function interp(a,t){
 const k=a.keys;t=t%k.at(-1)[0];let i=0;
 while(i<k.length-2 && t>k[i+1][0])i++;
 let [ta,x]=k[i],[tb,y]=k[i+1],dt=tb-ta,f=(t-ta)/dt;
 if(a.mode==='linear')return x+(y-x)*f;
 const m=a.mode==='ease'?[0,0]:[a.mode[i],a.mode[i+1]];
 return x+(y-x)*f*f*(3-2*f)+dt*f*(1-f)*((1-f)*m[0]-f*m[1]);
}
const scratch=new T.Vector3(),turn=new T.Quaternion(),axes={x:new T.Vector3(1,0,0),y:new T.Vector3(0,1,0),z:new T.Vector3(0,0,1)};
function motion(t){
 for(const [g,b] of moving){
   const a=b.anim,val=interp(a,t),axis=a.axis.at(-1);
   if(a.axis.length===1)g.position[axis]=b.p['xyz'.indexOf(axis)]+val;
   else g.quaternion.fromArray(b.q).multiply(turn.setFromAxisAngle(axes[axis],val*Math.PI/180));
 }
}
function grade(x,z){
 let high=-Infinity;
 for(const s of floors){
  const c=s.center,n=s.normal,h=s.half;
  const y=c.y+(h.y-(x-c.x)*n.x-(z-c.z)*n.z)/n.y;
  scratch.set(x,y,z).sub(c).applyQuaternion(s.inv);
  if(Math.abs(scratch.x)<=h.x+.002 && Math.abs(scratch.z)<=h.z+.002)high=Math.max(high,y);
 }
 return high;
}
function legal(x,z){
 const level=grade(x,z);
 if(!isFinite(level))return false;
 for(const s of solid){
   scratch.set(x,level,z).sub(s.center).applyQuaternion(s.inv);
   let h=s.half,dx=Math.max(0,Math.abs(scratch.x)-h.x),dz=Math.max(0,Math.abs(scratch.z)-h.z),y=scratch.y;
   if(y-h.y>=-.035 || -y-h.y>=1.85)continue;
   if(dx*dx+dz*dz<.29*.29)return false;
 }
 return true;
}
const walking={side:0,forward:0,id:null};
function centreStick(){
 walking.id=null;walking.side=walking.forward=0;
 $('#stick span').style.transform='none'
}
function walkStick(e){
 if(e.pointerId!==walking.id)return;
 const rect=$('#stick').getBoundingClientRect(),x=e.clientX-rect.x-rect.width*.5,z=e.clientY-rect.y-rect.height*.5;
 const d=Math.max(32,Math.hypot(x,z));
 walking.side=x/d;walking.forward=-z/d;
 $('#stick span').style.transform='translate('+(32*x/d)+'px,'+(32*z/d)+'px)'
}
function move(dt){
 const forward=walking.forward+(keys.KeyW||keys.ArrowUp?1:0)-(keys.KeyS||keys.ArrowDown?1:0);
 const side=walking.side+(keys.KeyD?1:0)-(keys.KeyA?1:0);
 yaw+=dt*1.28*((keys.ArrowLeft?1:0)-(keys.ArrowRight?1:0));
 const d=dt*(keys.ShiftLeft?3.6:1.7)/Math.max(1,Math.hypot(forward,side));
 let x=foot.x+d*(side*Math.cos(yaw)-forward*Math.sin(yaw)),z=foot.z-d*(forward*Math.cos(yaw)+side*Math.sin(yaw));
 if(!d||!forward&&!side)return;
 if(legal(x,foot.z)&&Math.abs(grade(x,foot.z)-foot.y)<.16)foot.x=x;
 if(legal(foot.x,z)&&Math.abs(grade(foot.x,z)-foot.y)<.16)foot.z=z;
 foot.y=grade(foot.x,foot.z);
}
const endTime=film.at(-1)[0];
let tour=null,tourShot=-1;
function plan(t){
 t=T.MathUtils.clamp(t,0,endTime);
 let i=0;while(i<film.length-2&&film[i+1][0]<=t)i++;
 let [a,label,p0,u0,f0,p1,u1,f1]=film[i];
 let v=(t-a)/(film[i+1][0]-a),w=i===1?v:v*.61+.39*v*v*(3-2*v);
 const mix=(x,y)=>x+w*(y-x),interpolate=(x,y)=>x.map((r,j)=>mix(r,y[j]));
 return {i,label,p:interpolate(p0,p1),u:interpolate(u0,u1),fov:mix(f0,f1)};
}
function take(t,manual=false){
 const shot=plan(t);clock=t;
 foot.fromArray(shot.p);foot.y-=1.62;
 const d=new T.Vector3().fromArray(shot.u).sub(new T.Vector3().fromArray(shot.p)).normalize();
 yaw=Math.atan2(-d.x,-d.z);pitch=Math.asin(d.y);
 cam.fov=shot.fov;cam.updateProjectionMatrix();
 if(!manual&&shot.i!==tourShot){
   tourShot=shot.i;
   toast.textContent=shot.label;
   show()
 }
}
function leaveTour(){
 if(!tour)return;
 foot.copy(tour.foot);clock=tour.clock;paused=tour.paused;yaw=tour.yaw;pitch=tour.pitch;
 cam.fov=tour.fov;cam.updateProjectionMatrix();tour=null;tourShot=-1;
 $('#tour').textContent='▶';$('#tour').setAttribute('aria-pressed','false');
 document.body.classList.remove('touring');toast.textContent='WALK';show()
}
function toggleTour(){
 if(tour){leaveTour();return}
 keys={};drag=null;
 centreStick();tour={foot:foot.clone(),clock,paused,yaw,pitch,fov:cam.fov};
 $('#tour').textContent='■';$('#tour').setAttribute('aria-pressed','true');
 document.body.classList.add('touring');paused=false;take(0)
}
function render(){
 motion(clock);cam.position.copy(foot);cam.position.y+=1.62;cam.rotation.set(pitch,yaw,0,'YXZ');
 scene.overrideMaterial=depthPass;renderer.setRenderTarget(castMap);renderer.render(scene,sunCam);
 renderer.setRenderTarget(null);scene.overrideMaterial=null;renderer.render(scene,cam);drawn=true;
}
function tick(ms){
 if(!run)return;
 const dt=last?(ms-last)/1000:0;last=ms;
 if(!paused)clock+=dt;
 if(tour){
    if(clock>=endTime)leaveTour();else take(clock)
 }else move(Math.min(.065,dt));
 render();requestAnimationFrame(tick);
}
function bind(){
 addEventListener('resize',resize);
 addEventListener('keydown',e=>{
  keys[e.code]=true;
  if(e.repeat)return;
  if(e.code==='KeyT')toggleTour();
  if(tour&&(['Escape','KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.code)||/^[0-9]$/.test(e.key)))leaveTour();
  if(e.code==='Space'){e.preventDefault();paused=!paused;toast.textContent=paused?'HOLD':'LIVE';show()}
  if('1234567890'.includes(e.key)&&e.key.length===1){spot=e.key==='0'?9:+e.key-1;pose(spot)}
  if(e.code==='BracketLeft')$('#prev').click();
  if(e.code==='BracketRight')$('#next').click();
  if(e.code==='KeyH')show()
 });
 addEventListener('keyup',e=>delete keys[e.code]);
 addEventListener('blur',()=>{keys={};drag=null;centreStick()});
 const stick=$('#stick');
 stick.addEventListener('pointerdown',e=>{e.preventDefault();walking.id=e.pointerId;stick.setPointerCapture(e.pointerId);walkStick(e);clearHUD()});
 stick.addEventListener('pointermove',walkStick);
 for(const evt of ['pointerup','pointercancel','lostpointercapture'])stick.addEventListener(evt,e=>{if(e.pointerId===walking.id)centreStick()});
 canvas.addEventListener('pointerdown',e=>{leaveTour();canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY]});
 canvas.addEventListener('pointermove',e=>{if(!drag)return;
   yaw-=(e.clientX-drag[0])*.0033;pitch=T.MathUtils.clamp(pitch-(e.clientY-drag[1])*.0033,-1.54,1.54);
   drag=[e.clientX,e.clientY];clearHUD()});
 canvas.addEventListener('pointerup',()=>drag=null);
 canvas.addEventListener('pointercancel',()=>drag=null);
 $('#tour').onclick=toggleTour;
 $('#prev').onclick=()=>{leaveTour();spot=(spot+views.length-1)%views.length;pose(spot)};
 $('#next').onclick=()=>{leaveTour();spot=(spot+1)%views.length;pose(spot)};
 $('#help').onclick=()=>show();
 let spot=0;
}
async function start(){
 renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance',preserveDrawingBuffer:true});
 renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,1.5));canvas=renderer.domElement;stage.appendChild(canvas);
 world=window.INPUT.meta;
 scene=new T.Scene();cam=new T.PerspectiveCamera(56,1,.05,2200);resize();
 sunCam=new T.OrthographicCamera(-34,34,17,-17,.1,132);sunCam.layers.set(1);
 const aim=new T.Vector3(0,1,-16);sunCam.position.copy(aim).addScaledVector(new T.Vector3(...world.sun),66);
 sunCam.lookAt(aim);sunCam.updateMatrixWorld(true);
 sunVP=new T.Matrix4().multiplyMatrices(sunCam.projectionMatrix,sunCam.matrixWorldInverse);
 castMap=new T.WebGLRenderTarget(2048,1024,{depthBuffer:true,depthTexture:new T.DepthTexture(2048,1024,T.UnsignedIntType)});
 depthPass=new T.MeshDepthMaterial();depthPass.colorWrite=false;
 const loader=new T.TextureLoader();
 await Promise.all(Object.entries(window.INPUT.textures).map(async ([k,v])=>{
  const t=await loader.loadAsync('data:image/png;base64,'+v);
  if(k==='light'||k==='palette'){t.minFilter=t.magFilter=T.NearestFilter;t.generateMipmaps=false;}
  else if(k==='reflections'){t.minFilter=t.magFilter=T.LinearFilter;t.generateMipmaps=false;}
  else {t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy())}
  tex[k]=t
 }));
 const buf=await unpack(window.INPUT.data);window.INPUT=null;
 for(const b of world.nodes)node(b,buf,scene);
 pose(0);bind();render();$('#loader').remove();
 window.tc={film,plan,endTime,get touring(){return !!tour},filmFrame(t){run=false;take(t,true);clearHUD();render();return renderer.info.render},scene,legal,grade,views,foot,solid,moving,renderer,step(dt){move(dt);return foot.toArray()},get time(){return clock},get position(){return cam.position.toArray()},restart(){if(!run){last=0;run=true;requestAnimationFrame(tick)}},frame(t,i,p,tgt,fov=58){run=false;clock=t;if(i!==null)pose(i);if(p)setView(p,tgt,fov);clearHUD();render();return renderer.info.render}};
 if(!location.hash.includes('test'))requestAnimationFrame(tick)
}
start().catch(e=>{$('#loader').textContent='WebGL 2 が必要です  /  '+e.message;console.error(e)})
