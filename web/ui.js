(() => {
'use strict';
const $=id=>document.getElementById(id), all=q=>[...document.querySelectorAll(q)];
const view=$('view'), hud=$('hud'), loader=$('loading'), help=$('help'), places=$('places');
const icons={
 mute:'M3 9h4l5-4v14l-5-4H3z M16 9l6 6m0-6-6 6',
 sound:'M3 9h4l5-4v14l-5-4H3z M15 8q4 4 0 8m3-11q7 7 0 14',
 camera:'M2 8q0-1 2-1h3l2-3h6l2 3h3q2 0 2 2v9q0 2-2 2H4q-2 0-2-2z M16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M19 10h.1',
 help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 4 2.83q-1 .45-1 2.2M12 17v.14',
 expand:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
 shrink:'M3 9h6V3m6 0v6h6m0 6h-6v6m-6 0v-6H3',
 hide:'M3 3l18 18M10 6.2C15 5 19 8 22 12q-1 2-3 3.5M6 7.3Q3 10 2 12q6 9 15 5.4M9 9a4 4 0 0 0 5.5 5.5',
 sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0 M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4M17.6 17.6 19 19M5 19l1.4-1.4M17.6 6.4 19 5',
 sunset:'M2 17h20M6 20h12M7 15a5 5 0 0 1 10 0M12 4v3M3 8l2 2m16-2-2 2M2 14h2m16 0h2',
 moon:'M11 3a9 9 0 1 0 10 11A8 8 0 0 1 11 3ZM17 4v4m-2-2h4m1.5 3v1',
 home:'M3 11l9-8 9 8m-16-1v10h5v-6h4v6h5V10',
 map:'M2 6l7-3 6 3 7-3v15l-7 3-6-3-7 3zM9 3v15M15 6v15',
 chevron:'M5 15l7-7 7 7',
 wing:'M2 17Q5 8 10 7L22 3q-1 6-8 8l4 .2q-1 4-8 4l3 1q-2 4-7 3M3 21l9-10',
 step:'M8 6l4-4 4 4M6 8l-4 4 4 4m2 2 4 4 4-4m2-10 4 4-4 4',
 look:'M1.5 12Q12-2 22.5 12Q12 26 1.5 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 close:'M5 5l14 14M19 5 5 19',
 rise:'M6 12l6-6 6 6M6 19l6-6 6 6',
 sink:'M6 5l6 6 6-6M6 12l6 6 6-6',
 arrow:'M4 12h16m-6-6 6 6-6 6'
};
const graphic=key=>'<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[key]+'"/></svg>';
all('[data-icon]').forEach(el=>el.innerHTML=graphic(el.dataset.icon));
let live=false, hidden=false, playing=false, flying=false, here='', day=0, notice, hintTimer, hi=!matchMedia('(pointer:coarse)').matches;
const keys=new Set(), fingers=new Map(), held=new Map();
const move={x:0,y:0}, gaze={x:0,y:0};
let yaw=0,pitch=0,zoom=0,wasDrag=false,tap=null;
const clamp=(x,l=-1,h=1)=>Math.max(l,Math.min(h,x));
const busy=()=>help.open||places.open;
const buttons=all('[data-time]'), quality=all('[data-quality]');
const unhint=()=>$('hints').classList.add('fade');
function toast(text){
 clearTimeout(notice);$('toast').textContent=String(text);$('toast').classList.add('on');
 notice=setTimeout(()=>$('toast').classList.remove('on'),2100);
}
function clearInput(){
 keys.clear();held.clear();fingers.clear();tap=null;
 yaw=pitch=zoom=move.x=move.y=gaze.x=gaze.y=0;
 for(const el of [$('pad'),$('look')])el.firstElementChild.style.transform='';
 view.classList.remove('grabbing');
}
let touring=false;
function endTour(){
 if(!touring)return;
 touring=false;window.world.tour(false);visible(true);
}
function tour(){
 if(touring){endTour();return}
 if(places.open)places.close();
 touring=true;visible(false);window.world.tour(true);
}
$('tour').onclick=tour;
function visible(set){
 clearInput();hidden=!set;hud.hidden=!set;unhint();view.focus({preventScroll:true});
 if(hidden){$('toast').classList.remove('on');view.style.cursor='none'}
 else view.style.cursor='';
}
function markMode(on){
 flying=!!on;
 $('fly').setAttribute('aria-pressed',String(flying));$('mode').textContent=flying?'落地':'飞行';
 $('lift').hidden=!flying;
}
function markTime(n){
 day=n;buttons.forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.time===day)));
}
function markQuality(value){
 hi=value;quality.forEach(b=>b.setAttribute('aria-pressed',String(!!(+b.dataset.quality)===hi)));
}
function markSpot(){
 for(const el of $('spots').children){
  const active=el.dataset.name===here;
  el.classList.toggle('active',active);el.setAttribute('aria-current',String(active));
 }
}
const ticks=[];
for(let i=0;i<36;i++){
 const t=document.createElement('span');
 if(i%9===0){t.textContent='NESW'[i/9];t.className='major'+(i===0?' north':'')}
 ticks.push(t);$('ticks').appendChild(t);
}
let lastBearing=NaN;
function status({name,bearing,flying:on,time}){
 if(typeof name==='string'&&here!==name){here=name;$('location').textContent=name;markSpot()}
 if(on!==undefined&&flying!==!!on)markMode(on);
 if(time!==undefined&&day!==time)markTime(time);
 if(!Number.isFinite(bearing)||bearing===lastBearing)return;
 lastBearing=bearing;
 for(let j=0;j<36;j++){
  const d=((j*10-bearing+540)%360)-180, el=ticks[j];
  if(Math.abs(d)>65){if(!el.hidden)el.hidden=true;continue}
  if(el.hidden)el.hidden=false;el.style.transform='translateX('+(d*2.55).toFixed(2)+'px)';
 }
}
function choose(i){
 if(!live)return;
 if(places.open)places.close();clearInput();unhint();
 window.world.go(i);view.focus({preventScroll:true});
}
function makeList(){
 $('spots').replaceChildren();
 window.world.places.forEach((p,i)=>{
  const b=document.createElement('button');
  b.innerHTML='<span class="num"></span><span><strong></strong><small></small></span>'+graphic('arrow');
  b.querySelector('.num').textContent=String(i+1).padStart(2,'0');
  b.dataset.name=b.querySelector('strong').textContent=p.name;
  b.querySelector('small').textContent=p.desc||'';
  b.onclick=()=>choose(i);$('spots').appendChild(b);
 });
 markSpot();
}
function panel(el){
 if(el.open){el.close();return}
 clearInput();unhint();el.showModal();el.scrollTop=0;
}
for(const d of [places,help]){
 d.querySelector('[data-dismiss]').onclick=()=>d.close();
 d.onclose=()=>{clearInput();view.focus({preventScroll:true})};
 d.addEventListener('click',e=>{
  const r=d.getBoundingClientRect();
  if(e.target===d&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))d.close();
 });
}
function setTime(n){window.world.time(n);markTime(n)}
function toggleSound(){
 playing=!playing;
 $('sound').setAttribute('aria-pressed',String(playing));
 $('sound').innerHTML=graphic(playing?'sound':'mute');
 window.world.sound(playing);
 if(hidden)toast(playing?'环境声已开启':'已静音');
}
function flight(){clearInput();unhint();window.world.fly()}
$('guide').onclick=()=>panel(help);$('travel').onclick=()=>panel(places);
$('hide').onclick=()=>visible(false);$('sound').onclick=toggleSound;
$('capture').onclick=()=>window.world.capture();
$('home').onclick=()=>choose(0);$('fly').onclick=flight;
$('full').hidden=!document.documentElement.requestFullscreen||document.fullscreenEnabled===false;
$('full').onclick=async()=>{
 try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}
 catch(e){toast('浏览器暂不支持全屏')}
};
document.addEventListener('fullscreenchange',()=>{
 const on=!!document.fullscreenElement;
 $('full').innerHTML=graphic(on?'shrink':'expand');
 $('full').title=on?'退出全屏':'全屏';$('full').setAttribute('aria-label',$('full').title);
});
buttons.forEach(b=>b.onclick=()=>setTime(+b.dataset.time));
quality.forEach(b=>b.onclick=()=>{
 const value=!!(+b.dataset.quality);
 if(hi!==value){window.world.quality(value);markQuality(value)}
});
markQuality(hi);
const actions={
 KeyT:tour,KeyG:()=>panel(places),KeyH:()=>visible(hidden),KeyR:()=>choose(0),KeyM:toggleSound,KeyF:flight,
 Slash:()=>panel(help),Digit1:()=>setTime(0),Digit2:()=>setTime(1),Digit3:()=>setTime(2)
};
const arrows=new Set('KeyW KeyS KeyA KeyD ArrowUp ArrowDown ArrowLeft ArrowRight ShiftLeft ShiftRight KeyI KeyK KeyJ KeyL KeyQ KeyE Space'.split(' '));
window.addEventListener('keydown',e=>{
 if(!live||e.ctrlKey||e.altKey||e.metaKey)return;
 const k=e.code;
 if(busy()){
  if((places.open&&k==='KeyG')||(help.open&&k==='Slash')){
   e.preventDefault();if(!e.repeat)(places.open?places:help).close()
  }
  return;
 }
 if(touring&&k!=='KeyM'){
  endTour();
  if(['KeyT','Escape','KeyH'].includes(k)){e.preventDefault();return}
 }
 if(k==='Escape'&&hidden){visible(true);return}
 if(actions[k]){e.preventDefault();if(!e.repeat)actions[k]();return}
 if(!arrows.has(k))return;
 if(k==='Space'&&e.target.tagName==='BUTTON'&&e.target.matches(':focus-visible')&&!flying)return;
 e.preventDefault();unhint();keys.add(k);
});
window.addEventListener('keyup',e=>keys.delete(e.code));
window.addEventListener('blur',clearInput);
document.addEventListener('visibilitychange',clearInput);
view.addEventListener('contextmenu',e=>e.preventDefault());
view.addEventListener('wheel',e=>{
 if(!live||busy())return;
 e.preventDefault();unhint();zoom+=clamp(e.deltaY*(e.deltaMode?1.2:.034),-10,10);
},{passive:false});
function span(){
 const [a,b]=fingers.values();
 return a&&b?Math.max(1,Math.hypot(a.x-b.x,a.y-b.y)):0;
}
view.addEventListener('pointerdown',e=>{
 if(!live||busy()||fingers.size>=2)return;
 if(touring){endTour();return}
 e.preventDefault();view.focus({preventScroll:true});unhint();view.setPointerCapture(e.pointerId);
 view.classList.add('grabbing');
 tap=fingers.size?null:{x:e.clientX,y:e.clientY,at:performance.now()};
 if(!fingers.size)wasDrag=false;
 fingers.set(e.pointerId,{x:e.clientX,y:e.clientY});
});
view.addEventListener('pointermove',e=>{
 const old=fingers.get(e.pointerId);if(!old)return;
 const x=e.clientX,y=e.clientY,dx=x-old.x,dy=y-old.y;
 const before=span();old.x=x;old.y=y;
 if(before){zoom+=clamp(Math.log(before/span())*37,-15,15);wasDrag=true;return}
 if(tap&&Math.hypot(x-tap.x,y-tap.y)>5)wasDrag=true;
 const rate=e.pointerType==='mouse'?.0039:2.5/Math.max(290,Math.min(innerWidth,innerHeight));
 yaw+=dx*rate;pitch-=dy*rate;
});
function stopDrag(e){
 if(!fingers.delete(e.pointerId))return;
 if(!fingers.size){
  view.classList.remove('grabbing');
  if(hidden&&!wasDrag&&tap&&e.type==='pointerup'&&performance.now()-tap.at<500)visible(true);
  tap=null;
 }
}
for(const type of ['pointerup','lostpointercapture','pointercancel'])view.addEventListener(type,stopDrag);
function stick(el,vec){
 function change(e){
  const r=el.getBoundingClientRect(),x=e.clientX-r.left-r.width/2,y=e.clientY-r.top-r.height/2;
  const radius=r.width*.305,scale=Math.max(radius,Math.hypot(x,y));
  vec.x=x/scale;vec.y=-y/scale;
  el.firstElementChild.style.transform='translate('+(radius*vec.x)+'px,'+(-radius*vec.y)+'px)';
 }
 el.onpointerdown=e=>{
  if(held.has(el))return;
  e.preventDefault();unhint();held.set(el,e.pointerId);el.setPointerCapture(e.pointerId);change(e);
 };
 el.onpointermove=e=>{if(held.get(el)===e.pointerId)change(e)};
 el.onpointercancel=el.onpointerup=el.onlostpointercapture=e=>{
  if(held.get(el)!==e.pointerId)return;
  held.delete(el);el.firstElementChild.style.transform='';vec.x=vec.y=0;
 };
}
stick($('pad'),move);stick($('look'),gaze);
for(const el of [$('rise'),$('sink')]){
 el.onpointerdown=e=>{e.preventDefault();el.setPointerCapture(e.pointerId);held.set(el,e.pointerId)};
 el.onpointercancel=el.onpointerup=el.onlostpointercapture=e=>{if(held.get(el)===e.pointerId)held.delete(el)};
}
const pressed=(a,b)=>Number(keys.has(a)||keys.has(b));
function frame(dt=0){
 const result={
  forward:clamp(pressed('KeyW','ArrowUp')-pressed('KeyS','ArrowDown')+move.y),
  right:clamp(pressed('KeyD','ArrowRight')-pressed('KeyA','ArrowLeft')+move.x),
  up:clamp(pressed('KeyE','Space')-pressed('KeyQ')+Number(held.has($('rise')))-Number(held.has($('sink')))),
  fast:!!pressed('ShiftLeft','ShiftRight')||Math.hypot(move.x,move.y)>.965,
  yaw:yaw+dt*(pressed('KeyL')-pressed('KeyJ')+gaze.x)*1.67,
  pitch:pitch+dt*(pressed('KeyI')-pressed('KeyK')+gaze.y)*1.31,
  zoom
 };
 yaw=pitch=zoom=0;
 return result;
}
function progress(value){
 if(!Number.isFinite(value))return;
 const n=clamp(value,0,1);
 $('bar').style.transform='scaleX('+n+')';$('percent').textContent=Math.round(n*100)+'%';
 $('loading-text').textContent=n<.7?'正在铺开城与麦田':n<.96?'正在绘制远山':'即将抵达';
}
function ready(){
 makeList();live=true;progress(1);hud.hidden=false;loader.classList.add('done');
 setTimeout(()=>{if(live)loader.hidden=true},460);
 clearTimeout(hintTimer);hintTimer=setTimeout(unhint,6800);
}
function error(msg){
 live=false;clearInput();hud.hidden=true;loader.hidden=false;loader.classList.remove('done');
 $('meter').hidden=true;$('percent').hidden=true;
 $('loading-text').textContent=String(msg||'无法加载场景，请检查浏览器的 WebGL 支持。');
 $('retry').hidden=false;
}
$('retry').onclick=()=>location.reload();
view.addEventListener('webglcontextlost',()=>error('图形设备暂时不可用，请重新加载。'));
window.ui={endTour,frame,progress,ready,error,status,toast};
})();
