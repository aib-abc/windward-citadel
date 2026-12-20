/* Windward Citadel | aib-abc | MIT. Map coordinates below are east, north, elevation in metres. */
(() => {
'use strict';
const {sin,cos,atan2,hypot,PI,min,max,abs}=Math, clamp=(x,a,b)=>max(a,min(x,b));
const destinations=[
 ['红瓦长街','穿过旗帜与挑檐，抬头看北门上方的金轮。',[-.72,90.35,2.45],[1,202,24]],
 ['屋脊之上','越过钟楼，俯瞰街坊和城门。',[-39,36,24.5],[-4,158,35],1],
 ['麦香工坊','橱窗、秤砣与清早出炉的面包。',[9.32,114.05,1.68],[14,113,1.68]],
 ['泉水广场','沿双弧廊向北，可以步入教堂。',[59,48,2.5],[56,69,8]],
 ['星顶礼堂','中殿深处有烛光和一扇玫瑰窗。',[56,71.2,1.89],[56,85,5.55]],
 ['水磨石桥','听河水从粮仓的檐下流过。',[-3.1,-45.94,4.02],[4.3,-59,3.1],1],
 ['运河西埠','从码头望向对岸的候船廊。',[4.1,-168,2.59],[-7,-178.5,3.26],1],
 ['东岸船坞','木棚、船肋与晾晒的帆布。',[7.3,-176.49,5.43],[15.4,-186,2],1],
 ['风车麦田','城外小径穿过金色麦浪。',[-29,296.5,6.9],[-34,332,16.7]],
 ['北门回望','沿车辙回望高墙和远方的尖塔。',[-30,325,14.51],[-3,221,14],1],
 ['金轮观星台','在北墙看星环与山麓小镇。',[0,217,52.1],[116,705,185]],
 ['云顶石城','东边层叠的石阶上立着一座高城。',[215,0,52.1],[685,100,167]],
 ['辰星大殿','隔着南方的丘陵看大殿。',[0,-217,52.1],[-110,-702,160]],
 ['双层拱渠','沿西墙眺望跨越谷地的高架水道。',[-216,0,52.1],[-685,80,125]],
 ['云间全景','向南飞过风车和环城高墙。',[-112,449,123],[-8,236,55],1],
 ['东郊钟村','沿青田与白杨之间的驿道飞向石城。',[242,5,24],[340,18,16],1],
 ['南麓梯田','从村镇上空看南方教堂的穹顶。',[-24,-248,39],[-80,-366,41],1],
 ['西岭古道','从金色麦田望向拱渠与山城。',[-248,16,35],[-394,40,48],1]
];
const $=window.ui,canvas=document.querySelector('#view'),V=THREE.Vector3,C=THREE.Color;
let renderer,scene,sky,camera,hi=!matchMedia('(pointer:coarse)').matches;
let yaw=0,pitch=0,fly=false,spot=0,period=0,fov=54,t=0,sound=null;
let shadow,lightCam,lastBake=new V(1e5,0,0),elapsed=0;
const things=[],moving=[],boxes=[],materials=new Map();
const common={haze:{value:new C()},zenith:{value:new C()},sun:{value:new V()},
 light:{value:new C()},ambient:{value:new C()},skylight:{value:new C()},
 timeOfDay:{value:0},clock:{value:0},lightVP:{value:new THREE.Matrix4()},depthTex:{value:null},
 texel:{value:0},shadeOn:{value:0}};
const lighting=[
 [0xd6ebf6,0x236ebe,[-.58,.79,.36],0xffebcc,0x828eab,0xc3e2ff],
 [0xffb170,0x654873,[.65,.34,-.83],0xffae57,0x816e8b,0xf4ac85],
 [0x384c71,0x07112d,[-.25,.65,-.72],0x748ad5,0x404663,0x829ccb]
];
function setTime(i){
 period=i;const a=lighting[i];
 for(const [j,p] of ['haze','zenith','sun','light','ambient','skylight'].entries()){
  const v=common[p].value;
  if(j===2)v.fromArray(a[j]).normalize();else v.set(a[j]);
 }
 common.timeOfDay.value=i;lastBake.setScalar(1e5);
}
const head=`
 uniform vec3 haze,zenith,sun,light,ambient,skylight;
 uniform float clock,timeOfDay;
 float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
 float noise(vec2 p){vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
 return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
`;
function skyDome(){
 const mat=new THREE.ShaderMaterial({uniforms:common,side:THREE.BackSide,depthWrite:false,
 vertexShader:`varying vec3 ray; void main(){ ray=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_Position.z=gl_Position.w;}`,
 fragmentShader:head+`
 varying vec3 ray;
 float cloud(vec2 p){
   mat2 q=mat2(1.75,1.13,-1.13,1.75);
   return noise(p)*.50+noise(q*p)*.24+noise(q*q*p)*.136+noise(q*q*q*p)*.071+noise(q*q*q*q*p)*.038+noise(q*q*q*q*q*p)*.015;
 }
 void main(){
   vec3 d=normalize(ray);float y=max(0.,d.y),s=max(dot(d,sun),0.);
   vec3 c=mix(haze,zenith,pow(min(y*1.47,1.),.62));
   if(timeOfDay>1.5)c+=vec3(1.,.85,.73)*step(.998,hash(floor(d.xz/(.35+y)*270.)))*smoothstep(.08,.51,y);
   c+=light*(pow(s,9.)*.28+pow(s,350.)*.6+smoothstep(.99945,.99963,s)*2.2);
   vec2 p=d.xz/(y+.09)*1.8+vec2(clock*.004,1.79);
   float n=cloud(p);
   float clouds=smoothstep(.53,.575,n)*smoothstep(.013,.19,y);
   vec3 base=mix(ambient,skylight,.63);
   vec3 billow=mix(base,light*1.45,smoothstep(.52,.71,n+(cloud(p-.09*sun.xz)-n)*-2.));
   c=mix(c,billow,clouds*(timeOfDay>1.5?.19:.94));
   gl_FragColor=vec4(c,1.);
   #include <colorspace_fragment>
 }`});
 const dome=new THREE.Mesh(new THREE.SphereGeometry(3100,36,20),mat);dome.renderOrder=99;scene.add(dome);return dome;
}
function surface(k){
 if(materials.has(k))return materials.get(k);
 const mat=new THREE.ShaderMaterial({side:THREE.DoubleSide,vertexColors:true,
 uniforms:{...common,kind:{value:k}},
 vertexShader:`
 varying vec3 point,paint;
 void main(){
  vec4 p=vec4(position,1.);
  #ifdef USE_INSTANCING
    p=instanceMatrix*p;
  #endif
  vec4 w=modelMatrix*p;point=w.xyz;paint=color.rgb;
  gl_Position=projectionMatrix*viewMatrix*w;
 }`,
 fragmentShader:head+`
 varying vec3 point,paint;uniform float kind,shadeOn,texel;
 uniform mat4 lightVP; uniform sampler2D depthTex;
 float sampleZ(vec3 uv,vec2 off){return step(uv.z,texture2D(depthTex,uv.xy+off*texel).r);}
 float visibility(vec3 n){
  if(shadeOn<.5)return 1.;
  vec3 q=(lightVP*vec4(point+n*.055+sun*.035,1.)).xyz*.5+.5;
  float edge=max(abs(q.x-.5),abs(q.y-.5));
  if(edge>.495||q.z<0.||q.z>1.)return 1.;
  float f=sampleZ(q,vec2(0))*2.+sampleZ(q,vec2(-.88,-.23))+sampleZ(q,vec2(.88,.23))
   +sampleZ(q,vec2(.23,-.88))+sampleZ(q,vec2(-.23,.88));
  return mix(f/6.,1.,smoothstep(.444,.495,edge));
 }
 void main(){
  vec3 n=normalize(cross(dFdx(point),dFdy(point))),v=cameraPosition-point;
  float dist=length(v);v/=max(dist,.001);
  float day=timeOfDay,night=step(1.5,day);
  vec3 pigment=paint; float lit=max(0.,dot(n,sun));float cover=lit>.001?visibility(n):1.;
  float skyFactor=.69+.31*n.y;
  // Staggered flagstones, fired tile courses and hand-painted variation.
  float roof=step(3.8,point.y)*step(.25,n.y)*step(n.y,.96)*step(pigment.g*2.3,pigment.r);
  bool lane=n.y>.97 && point.y>-.07 && point.y<.08 && length(point.xz)<208.;
  if((lane||roof>.5)&&dist<105.){
   vec2 uv=lane ? point.xz*vec2(1.96,3.85) : vec2(dot(point.xz,normalize(n.zx*vec2(1.,-1.)))*3.84,point.y*4.48);
   uv.x+=mod(floor(uv.y),2.)*.5;
   float k=hash(floor(uv));
   vec2 gap=abs(fract(uv)-.5); float seam=smoothstep(.438,.498,max(gap.x,gap.y));
   float amount=1.-smoothstep(20.,lane?48.:88.,dist);
   pigment*=1.+amount*((k-.5)*.19-seam*.27+.054*noise(uv*3.));
  }
  vec3 fill=ambient*skyFactor+skylight*(.115+.085*n.y);
  vec3 direct=light*cover*lit*(1.06+.28*day);
  vec3 c=pigment*(fill+direct);
  if(kind==1.)c+=light*pow(max(0.,dot(normalize(v+sun),n)),34.)*.35*cover;
  if(kind==2.)c+=skylight*.12+vec3(1.,.46,.11)*(.01+.148*day*day)*(.4+.6*hash(floor(point.xz*.44)));
  if(kind==3.)c+=vec3(1.,.47,.092)*(.65+.35*day)*(.93+.07*sin(clock*7.+point.z));
  if(kind==4.){
    vec2 p=point.xz*vec2(2.,6.);
    float wav=noise(p+clock*.65)*.7+noise(p*1.7-clock*.7)*.3;
    c=mix(c,skylight,.16+pow(1.-abs(dot(v,n)),4.)*.47)+light*smoothstep(.66,.81,wav)*.47;
  }
  if(dist<68.){
    if(abs(point.x)<8.&&point.z< -36.&&point.y<7.){
      vec3 delta=vec3(abs(point.x)-5.6,point.y-2.2,mod(point.z+3.,10.)-5.);
      c+=pigment*vec3(1.,.46,.09)*.66*day*max(0.,1.-length(delta)/3.85);
    }
    float mill=length((point-vec3(12.,2.8,-113.4))*vec3(.8,1.,1.));
    float chapel=length((point-vec3(56.,4.,-78.))*vec3(1.,1.,.53));
    c+=pigment*vec3(1.,.65,.32)*(.79*max(0.,1.-mill*.146)+.63*max(0.,1.-chapel*.118));
  }
  float mist=1.-exp(-dist*(.00030+dist*.00000053));
  c=mix(c,haze,mist*.97);
  gl_FragColor=vec4(c,1.);
  #include <colorspace_fragment>
 }`});
 materials.set(k,mat);return mat;
}

// Dedicated reader for the two bundled, untextured and indexed glTF scenes.
function importModel(buf,distant){
 const dv=new DataView(buf),size=dv.getUint32(12,true),start=28+size;
 const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,20,size)));
 const accessor=i=>{
   const a=doc.accessors[i],b=doc.bufferViews[a.bufferView],k={VEC3:3,VEC4:4,SCALAR:1}[a.type];
   const T={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType];
   return new THREE.BufferAttribute(new T(buf,start+(b.byteOffset||0)+(a.byteOffset||0),a.count*k),k,!!a.normalized);
 };
 const groups=new Map(),curves=new Map();
 for(const a of doc.animations||[])for(const channel of a.channels){
  const node=doc.nodes[channel.target.node],k=channel.target.path;
  if(node.mesh===undefined)continue;
  const sampler=a.samplers[channel.sampler],time=accessor(sampler.input).array,values=accessor(sampler.output).array;
  const frames=k==='rotation'?new THREE.QuaternionKeyframeTrack('q',time,values):new THREE.VectorKeyframeTrack('v',time,values);
  if(!curves.has(node.name))curves.set(node.name,[]);
  curves.get(node.name).push([k,frames.createInterpolant()]);
 }
 for(const n of doc.nodes){
   if(n.mesh===undefined)continue;
   const matrix=n.matrix?new THREE.Matrix4().fromArray(n.matrix):new THREE.Matrix4().compose(
     new V(...n.translation||[0,0,0]),new THREE.Quaternion(...n.rotation||[0,0,0,1]),new V(...n.scale||[1,1,1]));
   const key=n.mesh;
   if(!groups.has(key))groups.set(key,[]);
   groups.get(key).push([matrix,n.name]);
 }
 for(const [key,nodes] of groups){
   const mesh=doc.meshes[key],bounds=new THREE.Box3();
   const parts=mesh.primitives.map(p=>{
    const g=new THREE.BufferGeometry();
    g.setAttribute('position',accessor(p.attributes.POSITION));g.setAttribute('color',accessor(p.attributes.COLOR_0));
    g.setIndex(accessor(p.indices));g.computeBoundingBox();g.computeBoundingSphere();bounds.union(g.boundingBox);
    return [g,surface(distant&&p.material===3?4:p.material)];
   });
   const batches=new Map();
   for(const [matrix,name] of nodes){
    const box=bounds.clone().applyMatrix4(matrix),p=box.getCenter(new V());
    if(/^(街屋|东街 \d|西街 \d)/.test(name)){
      const a=box.min,b=box.max;
      boxes.push([a.x+.63,b.x-.63,-b.z+.63,-a.z-.63]);
    }
    let range=0;
    if(/坡地林带|行道树/.test(name)) range=225;
    if(/野花|路旁山花|风中麦穗|草叶/.test(name))range=58;
    if(/金麦田/.test(name)) range=155;
    if(/麦坊|教堂 · |中殿|交叉穹顶/.test(name))range=60;
    if(/橡木桶|街角灯|果蔬摊|飞沫/.test(name))range=97;
    const sector=nodes.length<5||curves.has(name)?name:[Math.floor(p.x/53),Math.floor(p.z/53),range].join('/');
    if(!batches.has(sector))batches.set(sector,{items:[],range,extent:new THREE.Box3()});
    const group=batches.get(sector);group.items.push([matrix,name]);group.extent.union(box);
   }
   for(const {items,range,extent} of batches.values()){
    const group=new THREE.Group(),[matrix,name]=items[0];
    group.name=name;
    for(const [g,material] of parts){
     if(items.length===1)group.add(new THREE.Mesh(g,material));
     else{
       const inst=new THREE.InstancedMesh(g,material,items.length);
       items.forEach(([m],i)=>inst.setMatrixAt(i,m));inst.computeBoundingSphere();group.add(inst);
     }
    }
    if(items.length===1)matrix.decompose(group.position,group.quaternion,group.scale);
    const movingPart=items.length===1&&curves.has(name);
    if(movingPart)moving.push([group,curves.get(name)]);
    else{group.updateMatrix();group.matrixAutoUpdate=false;}
    scene.add(group);
    things.push({group,range,center:extent.getCenter(new V()),radius:extent.getSize(new V()).length()/2,distant});
   }
 }
}
function loadShadows(){
 if(shadow)shadow.dispose();
 const n=hi?3072:1536;
 shadow=new THREE.WebGLRenderTarget(n,n,{depthTexture:new THREE.DepthTexture(n,n,THREE.UnsignedIntType)});
 lightCam=new THREE.OrthographicCamera(-95,95,95,-95,2,680);
 common.texel.value=1/n;
 lastBake.setScalar(1e5);
}
const depth=new THREE.MeshDepthMaterial({side:THREE.DoubleSide});
function bake(){
 const p=camera.position;
 if(lastBake.distanceToSquared(p)<27**2)return;
 lastBake.copy(p);
 const span=clamp(82+p.y*.95,85,340),center=p.clone().addScaledVector(camera.getWorldDirection(new V()),span*.44);
 center.y=min(center.y,80);
 lightCam.position.copy(center).addScaledVector(common.sun.value,400);lightCam.lookAt(center);
 Object.assign(lightCam,{right:span,left:-span,top:span,bottom:-span,far:940});
 lightCam.updateProjectionMatrix();lightCam.updateMatrixWorld();
 common.lightVP.value.multiplyMatrices(lightCam.projectionMatrix,lightCam.matrixWorldInverse);
 sky.visible=false;
 scene.overrideMaterial=depth;renderer.setRenderTarget(shadow);renderer.render(scene,lightCam);
 renderer.setRenderTarget(null);scene.overrideMaterial=null;sky.visible=true;
 common.depthTex.value=shadow.depthTexture;common.shadeOn.value=1;
}
const smooth=u=>{u=clamp(u,0,1);return u*u*(3-2*u);};
function level(x,y){
 const r=hypot(x,y);
 if(r<211){
   if(x>50&&x<62&&y>69&&y<88)return .25;
   if(abs(x)<8&&[-163,-107,-43,12].some(c=>abs(y-c)<3.2))return clamp((8-abs(x))/3,0,1)*1.04;
   return .045;
 }
 if(r<223)return 50.36;
 if(y<185||abs(x)>260)return -.33-(r-228)*.01721;
 const a=smooth((r-222)/75),w=smooth(max(abs(x+38)-26,abs(y-333)-42)/35);
 const terrain=5.2+1.65*sin(x*.05+y*.024)+1.7*cos(y*.073)+2.6*sin((x+y)*.028)+.6*sin(y*.2+x*.083)
    +smooth((y-350)/96)*(13+6*sin(x*.052)+4*cos(x*.081+y*.041));
 return (1-w)*5.2+w*((1-a)*(-.035)+a*terrain);
}
function clear(x,y,h){
 const r=hypot(x,y);
 if(r>453||abs(level(x,y)+1.73-h)>1.25)return false;
 if(r<211&&r>207)return false;
 if(r>210&&r<223)return r>212&&r<221;
 if(r<211&&abs(x)<5.3&&y< -32&&![-163,-107,-43].some(c=>abs(y-c)<2.65))return false;
 if(x>7.9&&x<18&&abs(y-113.36)<5&&abs(y-113.36)>1&&(x<8.5||x>17.4||abs(y-113.36)>4.1))return false;
 return !boxes.some(([a,b,c,d])=>x>a&&x<b&&y>c&&y<d);
}
function go(i){
 const dest=destinations[i];if(!dest)return;
 const [,,[x,y,h],[u,v,z],flying]=dest;
 camera.position.set(x,h,-y);yaw=atan2(u-x,v-y);pitch=atan2(z-h,hypot(v-y,u-x));
 fly=!!flying;spot=i;fov=54;elapsed=1;
}
function toggle(){
 if(fly){
   const p=camera.position,h=level(p.x,-p.z)+1.73;
   if(!clear(p.x,-p.z,h))return $.toast('下方无法落脚，请飞到街面或城墙上方');
   p.y=h;
 }
 fly=!fly;elapsed=1;
}
// Each shot is four seconds long. Positions, aim points and vertical FOV
// interpolate separately so the camera can track a subject during a dolly.
const shots=[
 [0,[-102,444,131],[-128,410,124],[-29,210,60],[-16,182,64],57,54],
 [0,[-31,295,7.05],[-26,299,7.35],[-35,332,16],[-34,332,16],54,56],
 [0,[-.74,89,2.39],[.14,97,2.22],[.9,202,25],[.4,204,27],54,52],
 [0,[9.28,114.3,1.69],[9.62,113.4,1.75],[14,113.1,1.68],[14,112.57,1.55],53,50],
 [0,[-3.1,-45.94,4.02],[-2,-51,3.66],[4.3,-59,3.1],[4,-60,3],54,52],
 [0,[0,217,54],[26,230,78],[116,705,182],[116,705,201],55,54],
 [0,[214,10,54],[232,-18,91],[685,100,170],[685,100,165],56,54],
 [1,[-218,23,62],[-248,-22,80],[-685,80,127],[-685,80,133],54,55],
 [1,[14,-218,54],[-23,-238,69],[-110,-702,165],[-110,-702,163],56,54],
 [1,[-42,34,23],[-34,40,26],[-4,158,38],[1,158,39],55,54],
 [2,[56,71.2,1.89],[56,73.4,2.12],[56,85,5.55],[56,85,6.37],54,52],
 [2,[.02,105,2.03],[-.64,96,2.58],[.7,202,21],[1,202,26],53,55]
];
let tourStart=null,tourShot=-1;
function tour(enabled){
 if(!enabled){tourStart=null;return;}
 tourStart=performance.now();tourShot=-1;fly=true;
}
function aim(ms){
 const i=Math.floor(ms/4000);
 if(i>=shots.length){$.endTour();return;}
 const [day,a,b,c,d,f,g]=shots[i],u=ms/4000-i;
 const k=u*.65+.35*smooth(u),mix=(x,y)=>x+(y-x)*k;
 const x=mix(a[0],b[0]),y=mix(a[1],b[1]),z=mix(a[2],b[2]);
 const dx=mix(c[0],d[0])-x,dy=mix(c[1],d[1])-y,dz=mix(c[2],d[2])-z;
 camera.position.set(x,z,-y);fov=mix(f,g);
 yaw=atan2(dx,dy);pitch=atan2(dz,hypot(dx,dy));
 if(i!==tourShot){tourShot=i;setTime(day);elapsed=1;}
}
function step(dt){
 if(tourStart!==null)aim(performance.now()-tourStart);
 const input=$.frame(dt),p=camera.position;
 yaw+=input.yaw;pitch=clamp(pitch+input.pitch,-1.49,1.49);
 fov=clamp(fov+input.zoom,23,84);
 const near=fly&&p.y>90?1.45:fly&&p.y>18?.55:.106;
 if(camera.fov!==fov||camera.near!==near){camera.fov=fov;camera.near=near;camera.updateProjectionMatrix();}
 camera.rotation.set(pitch,-yaw,0,'YXZ');
 const speed=dt*(fly?input.fast?68:16:input.fast?8:3.85)/max(1,hypot(input.forward,input.right));
 const dx=speed*(sin(yaw)*input.forward+cos(yaw)*input.right);
 const dy=speed*(cos(yaw)*input.forward-sin(yaw)*input.right);
 if(fly){
  p.x=clamp(p.x+dx,-1190,1190);p.z=clamp(p.z-dy,-1190,1190);
  const dist=hypot(p.x,p.z);
  const base=dist<210?.48:dist>224&&dist<470?level(p.x,-p.z)+.7:dist<224?.48:9.;
  p.y=clamp(p.y+speed*input.up,base,640);
 }else if(dx||dy){
  if(clear(p.x+dx,-p.z,p.y))p.x+=dx;
  if(clear(p.x,-p.z+dy,p.y))p.z-=dy;
  p.y+=(level(p.x,-p.z)+1.73-p.y)*min(1,dt*11);
 }
 elapsed+=dt;
 if(elapsed>.1){
  elapsed=0;
  let best=Infinity;
  destinations.forEach((d,i)=>{const [x,y,h]=d[2],distance=hypot(x-p.x,y+p.z,h-p.y);if(distance<best){spot=i;best=distance;}});
  $.status({name:best>280?'远境山岭':destinations[spot][0],bearing:(yaw*180/PI%360+360)%360,flying:fly,time:period});
  for(const {group,center,range,radius} of things)group.visible=!range||center.distanceToSquared(p)<(range*(hi?1:.76)+radius)**2;
 }
 for(const [o,tracks] of moving){
  for(const [k,curve] of tracks){
   const target=k==='rotation'?o.quaternion:k==='scale'?o.scale:o.position;
   target.fromArray(curve.evaluate(t%48));
  }
 }
 sky.position.copy(p);common.clock.value=t;
 bake(); renderer.render(scene,camera);
}
function resize(){
 const limit=hi?2400000:1080000;
 renderer.setPixelRatio(min(devicePixelRatio,hi?1.65:1,Math.sqrt(limit/(innerWidth*innerHeight))));
 renderer.setSize(innerWidth,innerHeight,false);
 camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
}
function soundOn(on){
 if(!sound){
   sound=new Audio(window.bundled?'data:audio/mpeg;base64,'+window.bundled.bells:'assets/bells.mp3');
   sound.loop=true;sound.volume=.52;
 }
 if(on)sound.play().catch(()=>$.toast('点击页面后再试试声音'));else sound.pause();
}
function capture(){
 renderer.render(scene,camera);
 canvas.toBlob(b=>{if(!b)return;const url=URL.createObjectURL(b),a=document.createElement('a');
 a.href=url;a.download='麦风里-'+destinations[spot][0]+'.png';a.click();
 setTimeout(()=>URL.revokeObjectURL(url),8000);},'image/png');
}
window.world={tour,places:destinations.map(([name,desc])=>({name,desc})),go,fly:toggle,time:setTime,sound:soundOn,capture,
 quality:high=>{hi=high;resize();loadShadows();elapsed=1;}};
async function model(name,part,span){
 const packed=window.packed||window.bundled;
 let stream;
 if(window.bundled){
  const data=atob(window.bundled[name]),out=new Uint8Array(data.length);
  for(let i=0;i<out.length;i++)out[i]=data.charCodeAt(i);
  stream=new Blob([out]).stream();
 }else{
  const r=await fetch('assets/'+name+(packed?'.bin':'.glb'));
  if(!r.ok)throw new Error(name+' HTTP '+r.status);
  const n=Number(r.headers.get('content-length'));let read=0;
  stream=r.body.pipeThrough(new TransformStream({transform(b,c){read+=b.length;
    if(n)$.progress(part+span*min(1,read/n));c.enqueue(b);}}));
 }
 if(packed)stream=stream.pipeThrough(new DecompressionStream('gzip'));
 const buf=await new Response(stream).arrayBuffer();
 importModel(buf,name==='monuments');$.progress(part+span);
}
async function main(){
 $.progress(.025);
 renderer=new THREE.WebGLRenderer({canvas,antialias:hi,powerPreference:'high-performance'});
 scene=new THREE.Scene();sky=skyDome();camera=new THREE.PerspectiveCamera(54,1,.095,4100);
 resize();addEventListener('resize',resize);
 setTime(0);loadShadows();
 await model('city',.04,.71);await new Promise(r=>setTimeout(r,30));
 await model('monuments',.75,.19);
 go(0);
 let last=performance.now();
 function tick(now){
  const dt=clamp((now-last)/1000,0,.08);last=now;t+=dt;
  if(!document.hidden)step(dt);
  requestAnimationFrame(tick);
 }
 step(0);$.progress(1);$.ready();requestAnimationFrame(tick);
}
main().catch(e=>{console.error(e);$.error('无法载入城镇，请检查浏览器的 WebGL 支持和模型文件。'+e.message);});
})();
