// Canvas controls are scoped separately from the shared header and theme.
(() => {
'use strict';
const $ = id => document.getElementById(id);
const map = $('map'), world = $('world'), jump = $('jump');
const nodes = [...world.querySelectorAll('.node')];
const reader = $('reader'), box = $('lightbox');
const pages = reader.querySelector('.pages');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const narrow = matchMedia('(max-width: 760px)');
const portrait = matchMedia('(max-width: 760px) and (orientation: portrait)');
const camera = {x:0, y:0, scale:1};
let focus = 'all', pageKey, frame;
const pointers = new Map();
const pageLink=document.querySelector('.regular');
if(location.protocol==='file:' && pageLink.getAttribute('href')==='../') pageLink.href='../index.html';

nodes.forEach(n=>jump.add(new Option(n.dataset.name,n.dataset.key)));
const manual = new Option('Free pan','pan');
manual.disabled = true;
jump.add(manual);

// The thread connects the actual card edges, even after the web fonts settle.
function connect() {
  const curve = (a,b) => {
    const start = a.offsetLeft + a.offsetWidth/2;
    const end = b.offsetLeft + b.offsetWidth/2;
    const direction = Math.sign(end-start);
    const vertical = Math.abs(a.offsetTop-b.offsetTop)>300;
    const down = b.offsetTop>a.offsetTop;
    const x1 = vertical ? end : start + direction * (a.offsetWidth/2+5);
    const x2 = vertical ? end : end - direction * (b.offsetWidth/2+11);
    const y1 = a.offsetTop + (vertical ? (down?a.offsetHeight+6:-6) : a.offsetHeight*.5);
    const y2 = b.offsetTop + (vertical ? (down?-11:b.offsetHeight+11) : b.offsetHeight*.5);
    const mid = (x1+x2)/2;
    return 'M'+x1+' '+y1+' C'+mid+' '+y1+' '+mid+' '+y2+' '+x2+' '+y2;
  };
  $('paths').replaceChildren(...nodes.slice(1).map((node,i)=>{
    const path = document.createElementNS('http://www.w3.org/2000/svg','path');
    path.setAttribute('d',curve(nodes[i],node));
    path.setAttribute('marker-end','url(#arrow)');
    return path;
  }));
}
function draw() {
  const {x,y,scale}=camera;
  world.style.transform='translate('+x+'px,'+y+'px) scale('+scale+')';
  const grid=scale*32 * (scale < .48 ? 2 : scale > 1.2 ? .5 : 1);
  map.style.backgroundSize=grid+'px '+grid+'px';
  map.style.backgroundPosition=x+'px '+y+'px';
  $('percent').textContent=Math.round(scale*100)+'%';
  $('minus').disabled=scale<=minZoom();
  $('plus').disabled=scale>=3;
}
function move(target,animate=false) {
  cancelAnimationFrame(frame);
  if(!animate || reduced.matches) {
    Object.assign(camera,target);
    draw();
    return;
  }
  const initial={...camera}, time=performance.now();
  function tick(t) {
    const progress=Math.min(1,Math.max(0,(t-time)/340));
    for(const key of ['x','y','scale']) camera[key]=target[key]+(initial[key]-target[key])*(1-progress)**3;
    draw();
    if(progress<1)frame=requestAnimationFrame(tick);
  }
  frame=requestAnimationFrame(tick);
}
function fit(target) {
  const pad=target===world ? (narrow.matches?14:32) : 22;
  const scale=Math.min(target===world ? 1.25 : 1.8,
    (map.clientWidth-2*pad)/target.offsetWidth,(map.clientHeight-2*pad)/target.offsetHeight);
  const y=map.clientHeight/2-(target.offsetTop+target.offsetHeight/2)*scale;
  return {x:map.clientWidth/2-(target.offsetLeft+target.offsetWidth/2)*scale,
          y:portrait.matches && target===nodes[0]?Math.min(y,34):y,scale};
}
function minZoom(){return Math.min(.22,fit(world).scale)}
function mark(key) {
  focus=key;
  jump.value=key;
  if(key!=='pan')pageLink.hash=key==='all'?'':key;
  nodes.forEach(n=>n.classList.toggle('current',n.dataset.key===key));
}
function go(key,animate=true) {
  const target=key==='all'?world:$('node-'+key);
  mark(key);
  move(fit(target),animate);
}
function zoom(factor,x=map.clientWidth/2,y=map.clientHeight/2,dx=0,dy=0) {
  const scale=Math.max(minZoom(),Math.min(3,camera.scale*factor));
  const ratio=scale/camera.scale;
  mark('pan');
  move({x:x-(x-camera.x)*ratio+dx,y:y-(y-camera.y)*ratio+dy,scale});
}
function neighbor(index,step) {
  return nodes[(index+step+nodes.length)%nodes.length].dataset.key;
}
function stepBy(step) {
  let index=nodes.findIndex(n=>n.dataset.key===focus);
  if(focus==='pan'){
    const distances=nodes.map(n=>Math.hypot(
      (n.offsetLeft+n.offsetWidth/2)*camera.scale+camera.x-map.clientWidth/2,
      (n.offsetTop+n.offsetHeight/2)*camera.scale+camera.y-map.clientHeight/2));
    index=distances.indexOf(Math.min(...distances));
  }
  go(index<0 && step<0 ? nodes.at(-1).dataset.key : neighbor(index,step));
}
$('previous').onclick=()=>stepBy(-1);
$('next').onclick=()=>stepBy(1);
$('home').onclick=$('fit').onclick=e=>{e.preventDefault();go('all');};
$('plus').onclick=()=>zoom(1.25);
$('minus').onclick=()=>zoom(.8);
$('percent').onclick=()=>zoom(1/camera.scale);
jump.onchange=()=>{ go(jump.value); map.focus({preventScroll:true}); };
map.addEventListener('wheel',e=>{
  e.preventDefault();
  const unit=e.deltaMode===1?28:e.deltaMode===2?400:1;
  const dx=e.deltaX*unit, dy=e.deltaY*unit;
  if(e.ctrlKey || e.metaKey){
    const rect=map.getBoundingClientRect();
    zoom(Math.exp(-Math.max(-180,Math.min(180,dy))*.0045),e.clientX-rect.left,e.clientY-rect.top);
  }else if(e.shiftKey && dx===0)zoom(1,0,0,-dy,0);
  else zoom(1,0,0,-dx,-dy);
},{passive:false});

let dragged=false, origin;
function gesture(){
  const [a,b]=pointers.values();
  if(!b)return {...a,d:0};
  return {x:(a.x+b.x)/2,y:(a.y+b.y)/2,d:Math.hypot(a.x-b.x,a.y-b.y)};
}
function point(e){return {x:e.clientX, y:e.clientY-map.getBoundingClientRect().top}}
map.addEventListener('pointerdown',e=>{
  if(e.button!==0)return;
  if(!pointers.size)dragged=false;
  pointers.set(e.pointerId,point(e));
  origin=gesture();
  if(pointers.size>1)dragged=true;
  e.target.setPointerCapture(e.pointerId);
});
map.addEventListener('pointermove',e=>{
  if(!pointers.has(e.pointerId))return;
  pointers.set(e.pointerId,point(e));
  const now=gesture();
  const dx=now.x-origin.x,dy=now.y-origin.y;
  if(!dragged && Math.hypot(dx,dy)<5)return;
  dragged=true;
  map.classList.add('dragging');
  zoom(origin.d>0 ? now.d/origin.d : 1,origin.x,origin.y,dx,dy);
  origin=now;
});
function release(e) {
  if(!pointers.delete(e.pointerId))return;
  if(pointers.size)origin=gesture();
  else map.classList.remove('dragging');
}
for(const name of ['pointerup','pointercancel','lostpointercapture']) map.addEventListener(name,release);
map.addEventListener('dragstart',e=>e.preventDefault());
map.addEventListener('click',e=>{
  if(!dragged||!e.detail)return;
  e.preventDefault();e.stopPropagation();
},true);
map.addEventListener('focusin',e=>{
  const node=e.target.closest('.node');
  if(node && !reader.open && e.target.matches(':focus-visible') && !pointers.size){
    const rect=node.getBoundingClientRect(),bounds=map.getBoundingClientRect();
    if(rect.left<0||rect.right>bounds.right||rect.top<bounds.top||rect.bottom>bounds.bottom)go(node.dataset.key,false);
  }
});

// The reading pane leaves the pan and zoom untouched, including on mobile.
function read(key) {
  pageKey=key;
  pageLink.hash=key;
  const index=nodes.findIndex(n=>n.dataset.key===key);
  for(const s of pages.children) s.hidden=s.id!=='read-'+key;
  reader.querySelector('.reader-bar span').textContent=index<1?'APEIRIA':String(index).padStart(2,'0')+' / '+String(nodes.length-1).padStart(2,'0');
  reader.querySelector('footer').hidden=index<0;
  for(const [id,step] of [['prev-page',-1],['next-page',1]]){
    const dest=neighbor(index,step);
    const name=$('node-'+dest).dataset.name;
    $(id).textContent=step<0?'← '+name:name+' →';
    $(id).onclick=()=>read(dest);
  }
  if(!reader.open)reader.showModal();
  pages.scrollTop=0;
}
$('return').onclick=$('close').onclick=()=>reader.close();
pages.querySelectorAll('img').forEach(image=>{
  image.tabIndex=0;
  image.setAttribute('role','button');
  image.setAttribute('aria-label','Enlarge: '+image.alt);
  image.onkeydown=e=>{
    if(e.key==='Enter' || e.key===' '){e.preventDefault();image.click();}
  };
});
reader.onclick=e=>{
  if(e.target===reader)reader.close();
  if(e.target.tagName==='IMG'){
    box.querySelector('img').src=e.target.src;
    box.querySelector('img').alt=e.target.alt;
    box.showModal();
    box.scrollTo(0,0);
  }
};
box.onclick=()=>box.close();
function choose(group,index) {
  for(const b of document.querySelectorAll('[data-choice="'+group+'"]'))
    b.setAttribute('aria-pressed',String(b.dataset.index===index));
  for(const panel of document.querySelectorAll('[data-pane="'+group+'"]'))
    panel.hidden=panel.dataset.index!==index;
}
document.addEventListener('click',e=>{
  const choice=e.target.closest('[data-choice]');
  if(choice){
    choose(choice.dataset.choice,choice.dataset.index);
    const node=choice.closest('.node');
    if(node)pageLink.hash=node.dataset.key;
    return;
  }
  if(e.target.closest('a'))return;
  const card=e.target.closest('.node');
  const key=e.target.closest('[data-read]')?.dataset.read || card?.dataset.key;
  if(key)read(key);
});
document.addEventListener('keydown',e=>{
  if(box.open||e.altKey||e.metaKey||e.ctrlKey||e.target===jump||e.target.closest('[data-projects-menu]'))return;
  const step=e.key==='ArrowLeft'?-1:e.key==='ArrowRight'?1:0;
  if(reader.open){
    if(step && pageKey!=='bibtex'){
      e.preventDefault();
      $(step<0?'prev-page':'next-page').click();
    }
    return;
  }
  if(step)stepBy(step);
  else if(e.key==='0'||e.key==='Home')go('all');
  else if(e.key==='+'||e.key==='=')zoom(1.25);
  else if(e.key==='-')zoom(.8);
  else if(e.key==='Escape')go('all');
  else return;
  e.preventDefault();
});
function enter() {
  const entry=location.hash.slice(1);
  if(reader.open)reader.close();
  go(nodes.some(n=>n.dataset.key===entry)?entry:(narrow.matches?'abstract':'all'),false);
  if(entry==='bibtex')read('bibtex');
}
enter();
addEventListener('hashchange',enter);
const layout=new ResizeObserver(()=>{
  connect();
  if(focus!=='pan')move(fit(focus==='all'?world:$('node-'+focus)));
});
layout.observe(map);
nodes.forEach(n=>layout.observe(n));
})();
