(function(){
  // mobile nav
  var t=document.querySelector('.nav-toggle'),n=document.getElementById('site-nav');
  if(t&&n)t.addEventListener('click',function(){var o=n.classList.toggle('open');t.setAttribute('aria-expanded',o)});
  // lazy-start looping videos (converted GIFs)
  var vids=[].slice.call(document.querySelectorAll('video.lazyvid'));
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){es.forEach(function(e){
      var v=e.target;
      if(e.isIntersecting){ if(!v.src){v.src=v.dataset.src;} var p=v.play(); if(p&&p.catch)p.catch(function(){}); }
      else if(v.src){ v.pause(); }
    })},{rootMargin:'300px 0px'});
    vids.forEach(function(v){io.observe(v)});
  } else vids.forEach(function(v){v.src=v.dataset.src;v.autoplay=true});
  // lightbox
  var box,media,cap,count,items=[],idx=0,lastFocus;
  function build(){
    box=document.createElement('div');box.className='lightbox';box.setAttribute('role','dialog');box.setAttribute('aria-modal','true');box.setAttribute('aria-label','Image viewer');
    box.innerHTML='<button class="lb-close" aria-label="Close">&times;</button><button class="lb-prev" aria-label="Previous">&#8249;</button><div class="lb-media"></div><button class="lb-next" aria-label="Next">&#8250;</button><div class="lb-cap" aria-live="polite"></div><div class="lb-count"></div>';
    document.body.appendChild(box);media=box.querySelector('.lb-media');count=box.querySelector('.lb-count');cap=box.querySelector('.lb-cap');
    box.querySelector('.lb-close').onclick=close;box.querySelector('.lb-prev').onclick=function(){go(-1)};box.querySelector('.lb-next').onclick=function(){go(1)};
    box.addEventListener('click',function(e){if(e.target===box||e.target===media)close()});
    var sx=null;box.addEventListener('touchstart',function(e){sx=e.touches[0].clientX},{passive:true});
    box.addEventListener('touchend',function(e){if(sx===null)return;var d=e.changedTouches[0].clientX-sx;if(Math.abs(d)>50)go(d<0?1:-1);sx=null});
  }
  function show(){
    var a=items[idx],el;
    if(a.dataset.kind==='video'){el=document.createElement('video');el.src=a.href;el.autoplay=true;el.loop=true;el.muted=true;el.playsInline=true;el.controls=false}
    else{el=document.createElement('img');el.src=a.href;el.alt=a.dataset.alt||''}
    media.innerHTML='';media.appendChild(el);
    count.textContent=(idx+1)+' / '+items.length;
    var ti=a.dataset.title||'',no=a.dataset.note||'';cap.innerHTML='';
    if(ti){var t1=document.createElement('div');t1.className='lb-title';t1.textContent=ti;cap.appendChild(t1)}
    if(no){var t2=document.createElement('div');t2.className='lb-note';t2.textContent=no;cap.appendChild(t2)}
    box.classList.toggle('has-cap',!!(ti||no));
    box.querySelector('.lb-prev').style.display=box.querySelector('.lb-next').style.display=items.length>1?'':'none';
    // preload neighbour
    var nx=items[(idx+1)%items.length];if(nx&&nx.dataset.kind!=='video'){new Image().src=nx.href}
  }
  function go(d){idx=(idx+d+items.length)%items.length;show()}
  function open(list,i){if(!box)build();items=list;idx=i;lastFocus=document.activeElement;show();box.classList.add('open');document.body.classList.add('lb-open');box.querySelector('.lb-close').focus()}
  function close(){box.classList.remove('open');document.body.classList.remove('lb-open');media.innerHTML='';if(lastFocus)lastFocus.focus()}
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('a.lb');if(!a||e.metaKey||e.ctrlKey||e.shiftKey)return;
    e.preventDefault();var g=a.closest('[data-gallery]');var list=[].slice.call(g.querySelectorAll('a.lb'));if(a.hasAttribute('data-i'))list.sort(function(x,y){return x.getAttribute('data-i')-y.getAttribute('data-i')});open(list,list.indexOf(a));
  });
  document.addEventListener('keydown',function(e){
    if(!box||!box.classList.contains('open'))return;
    if(e.key==='Escape')close();else if(e.key==='ArrowRight')go(1);else if(e.key==='ArrowLeft')go(-1);
  });
})();
