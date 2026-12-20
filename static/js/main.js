(()=>{const root=document.documentElement;const saved=localStorage.getItem('dore-theme');if(saved)root.dataset.theme=saved;document.querySelector('#theme')?.addEventListener('click',()=>{root.dataset.theme=root.dataset.theme==='dark'?'light':'dark';localStorage.setItem('dore-theme',root.dataset.theme)});const menu=document.querySelector('#menu'),nav=document.querySelector('#navigation');menu?.addEventListener('click',()=>{const open=nav.classList.toggle('open');menu.setAttribute('aria-expanded',String(open))});const y=document.querySelector('#year');if(y)y.textContent=new Date().getFullYear();if('IntersectionObserver'in window){const ob=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('visible');ob.unobserve(e.target)}}),{threshold:.1});document.querySelectorAll('.category-card,.service-card,.concept-card,.process-grid article').forEach(x=>{x.classList.add('reveal');ob.observe(x)})}
const search=document.querySelector('#catalog-search'),cat=document.querySelector('#category-filter'),style=document.querySelector('#style-filter'),cards=[...document.querySelectorAll('.concept-card')],count=document.querySelector('#result-count'),empty=document.querySelector('#empty-state');if(cat){const initial=new URLSearchParams(location.search).get('categoria');if(initial)cat.value=initial}function filter(){let n=0;cards.forEach(c=>{const ok=(!cat?.value||c.dataset.category===cat.value)&&(!style?.value||c.dataset.style===style.value)&&(!search?.value||c.dataset.search.includes(search.value.toLowerCase()));c.hidden=!ok;if(ok)n++});if(count)count.textContent=n+' conceptos';if(empty)empty.hidden=n>0}[search,cat,style].forEach(x=>x?.addEventListener('input',filter));filter();
const reducedMotion=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const conceptCards=[...document.querySelectorAll('.concept-card')];
conceptCards.forEach(card=>{
 card.addEventListener('pointerenter',()=>{conceptCards.forEach(other=>{other.classList.remove('is-focused','is-near');if(other!==card)other.classList.add('is-near')});card.classList.add('is-focused')});
 card.addEventListener('pointerleave',()=>{card.classList.remove('is-focused');conceptCards.forEach(other=>other.classList.remove('is-near'))});
 card.addEventListener('focusin',()=>card.classList.add('is-focused'));
 card.addEventListener('focusout',()=>card.classList.remove('is-focused'));
});
const wheel=document.querySelector('#wheel'),transition=document.querySelector('#wheel-transition');
if(wheel){
 let angle=0,drag=null,dragged=false,activePointer=null;
 function draw(){wheel.style.setProperty('--wheel-angle',angle+'deg')}
 document.querySelector('#wheel-next')?.addEventListener('click',()=>{angle-=36;draw()});
 document.querySelector('#wheel-prev')?.addEventListener('click',()=>{angle+=36;draw()});
 wheel.addEventListener('pointerdown',e=>{dragged=false;drag={x:e.clientX,a:angle};activePointer=e.pointerId;try{(e.target.closest('a')||wheel).setPointerCapture(e.pointerId)}catch(_){}});
 wheel.addEventListener('pointermove',e=>{if(drag&&e.pointerId===activePointer){const dx=e.clientX-drag.x;if(Math.abs(dx)>7)dragged=true;if(dragged){angle=drag.a+dx*.55;draw()}}});
 const endDrag=()=>{drag=null;activePointer=null};
 wheel.addEventListener('pointerup',endDrag);wheel.addEventListener('pointercancel',endDrag);
 wheel.querySelectorAll('.wheel-item').forEach(card=>card.addEventListener('click',e=>{
  if(dragged){e.preventDefault();dragged=false;return}
  if(!transition||reducedMotion)return;
  e.preventDefault();const image=card.querySelector('img'),rect=card.getBoundingClientRect();
  transition.classList.remove('leaving');
  transition.style.setProperty('--expand-origin',(rect.left+rect.width/2)+'px '+(rect.top+rect.height/2)+'px');
  transition.style.backgroundImage='url("'+(image?.currentSrc||image?.src||'')+'")';
  transition.classList.add('active');
  window.setTimeout(()=>transition.classList.add('leaving'),760);
  window.setTimeout(()=>{window.location.assign(card.href)},920);
 }));draw();
}

// Apertura desde la tarjeta del estilo: conserva la categoría al regresar.
const styleTransition=document.querySelector('#style-transition');
document.querySelectorAll('.category-style-card a[href^="/demo/"]').forEach(link=>{
 link.addEventListener('click',e=>{
  if(e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||!styleTransition||reducedMotion)return;
  e.preventDefault();
  const card=link.closest('.category-style-card');
  const visual=card?.querySelector('.category-style-visual')||link;
  const rect=visual.getBoundingClientRect();
  const image=visual.querySelector('img');
  styleTransition.classList.remove('leaving');
  styleTransition.style.setProperty('--style-origin',(rect.left+rect.width/2)+'px '+(rect.top+rect.height/2)+'px');
  styleTransition.style.backgroundImage='url("'+(image?.currentSrc||image?.src||'')+'")';
  styleTransition.classList.add('active');
  window.setTimeout(()=>styleTransition.classList.add('leaving'),680);
  window.setTimeout(()=>window.location.assign(link.href),850);
 });
});
const color=document.querySelector('#config-color'),brand=document.querySelector('#config-brand'),category=document.querySelector('#config-category'),s=document.querySelector('#config-style');function preview(){const b=document.querySelector('#mock-brand'),st=document.querySelector('#mock-style'),ca=document.querySelector('#mock-category'),box=document.querySelector('.config-preview');if(b)b.textContent=brand.value||'Tu marca';if(st)st.textContent='DORÉ / '+s.value.toUpperCase();if(ca)ca.textContent=category.options[category.selectedIndex].text;if(box)box.style.setProperty('--accent',color.value)}[color,brand,category,s].forEach(x=>x?.addEventListener('input',preview));preview();document.querySelector('#copy-config')?.addEventListener('click',async()=>{const selected=[...document.querySelector('#config-sections').selectedOptions].map(o=>o.value),txt='Mi concepto DORÉ\nMarca: '+(brand.value||'Sin definir')+'\nCategoría: '+category.options[category.selectedIndex].text+'\nEstilo: '+s.value+'\nColor: '+color.value+'\nSecciones: '+selected.join(', ');try{await navigator.clipboard.writeText(txt);document.querySelector('#config-feedback').textContent='¡Resumen copiado! Pegalo en tu conversación con DORÉ.'}catch(e){document.querySelector('#config-feedback').textContent=txt}});
document.querySelector('#quote-config')?.addEventListener('click',()=>{
 const params=new URLSearchParams();
 if(category?.value)params.set('categoria',category.value);
 if(s?.value)params.set('estilo',s.value);
 const brandName=brand?.value?.trim();
 const colorValue=color?.value;
 const selectedSections=[...(document.querySelector('#config-sections')?.selectedOptions||[])].map(o=>o.value);
 const brief=['Marca: '+(brandName||'A definir'),'Color principal: '+(colorValue||'A definir'),'Secciones: '+(selectedSections.join(', ')||'A definir')].join('\n');
 params.set('brief',brief);
 window.location.assign('/cotizador?'+params.toString());
});
})();