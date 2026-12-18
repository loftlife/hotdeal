{
const $=id=>document.getElementById(id);
const dlg=$('dlg');
const D=JSON.parse($('data').textContent||'[]');
const won=v=>Math.round(v).toLocaleString('ko-KR');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const md=s=>{const [,m,d]=s.split('-');return (+m)+'.'+(+d)};

function draw(svg,h,full){
  if(!svg||h.length<2)return;
  const w=svg.clientWidth||300,ht=svg.clientHeight||120,vs=h.map(x=>x[1]),lo=Math.min(...vs),hi=Math.max(...vs),avg=vs.reduce((a,b)=>a+b,0)/vs.length;
  const pl=4,pr=8,pt=20,pb=24;
  const X=i=>pl+i/(h.length-1)*(w-pl-pr),Y=v=>pt+(hi===lo?.5:(hi-v)/(hi-lo))*(ht-pt-pb);
  const d=h.map((x,i)=>(i?'L':'M')+X(i).toFixed(1)+' '+Y(x[1]).toFixed(1)).join('');
  let s='<line x1="'+pl+'" x2="'+(w-pr)+'" y1="'+Y(avg)+'" y2="'+Y(avg)+'" stroke="var(--sub)" stroke-dasharray="4 4"/>';
  s+='<line x1="'+pl+'" x2="'+(w-pr)+'" y1="'+Y(lo)+'" y2="'+Y(lo)+'" stroke="var(--main)" stroke-dasharray="2 3" opacity=".7"/>';
  s+='<path d="'+d+'" fill="none" stroke="var(--ink)" stroke-width="2" stroke-linejoin="round" opacity=".85"/>';
  s+='<circle cx="'+X(h.length-1)+'" cy="'+Y(h[h.length-1][1])+'" r="5" fill="var(--main)"/>';
  s+='<text x="'+(w-pr)+'" y="'+(Y(avg)+15)+'" font-size="12" fill="var(--sub)" text-anchor="end">평균 '+won(avg)+'원</text>';
  s+='<text x="'+pl+'" y="'+(Y(lo)-5)+'" font-size="12" fill="var(--main)" font-weight="700">최저 '+won(lo)+'원</text>';
  s+='<text x="'+pl+'" y="'+(ht-2)+'" font-size="12" fill="var(--sub)">'+md(h[0][0])+'</text>';
  s+='<text x="'+(w-pr)+'" y="'+(ht-2)+'" font-size="12" fill="var(--sub)" text-anchor="end">'+md(h[h.length-1][0])+'</text>';
  svg.setAttribute('viewBox','0 0 '+w+' '+ht);svg.innerHTML=s;
}
document.querySelectorAll('.fchart').forEach(fc=>{const fd=D[+fc.dataset.i];new ResizeObserver(()=>draw(fc,fd.h.slice(-90),true)).observe(fc)});

// 메인 롤링 (5개, 4초마다, 손으로 넘기기 가능)
const track=$('track');
if(track&&track.children.length>1){
  const dots=[...$('dots').children];let k=0,stop=false;
  const go=i=>{k=(i+track.children.length)%track.children.length;track.scrollTo({left:track.children[k].offsetLeft-track.children[0].offsetLeft,behavior:'smooth'})};
  track.addEventListener('scroll',()=>{const i=Math.round(track.scrollLeft/(track.children[0].offsetWidth+48));if(i!==k)k=i;dots.forEach((d,j)=>d.classList.toggle('on',j===k))},{passive:true});
  dots.forEach((d,j)=>d.onclick=()=>{stop=true;go(j)});
  ['pointerdown','touchstart','mouseenter'].forEach(ev=>track.addEventListener(ev,()=>stop=true,{passive:true}));
  track.addEventListener('mouseleave',()=>stop=false);
  setInterval(()=>{if(!stop&&!document.hidden&&!(dlg&&dlg.open))go(k+1)},4000);
}

// 필터·정렬 (추천 특가 페이지)
let cat='전체',sort='drop';
const grid=$('deals');
function apply(){
  if(!grid||!$('cats'))return;
  const cards=[...grid.querySelectorAll('.deal')];
  cards.sort((a,b)=>sort==='low'?a.dataset.total-b.dataset.total:b.dataset.drop-a.dataset.drop);
  let n=0;
  cards.forEach(c=>{const d=D[+c.dataset.i],ok=cat==='전체'||d.cat===cat;c.hidden=!ok;if(ok)n++;grid.appendChild(c)});
  $('cnt').textContent=n+'개 상품 · 배송비 포함가 기준';
}
if($('cats'))$('cats').onclick=e=>{const b=e.target.closest('button');if(!b)return;cat=b.dataset.c;document.querySelectorAll('#cats button').forEach(x=>x.classList.toggle('on',x===b));apply()};
if($('sort'))$('sort').onclick=e=>{const b=e.target.closest('button');if(!b)return;sort=b.dataset.s;document.querySelectorAll('#sort button').forEach(x=>x.classList.toggle('on',x===b));apply()};

// 상세 보기
let cur=null,per=90;
function dfill(){
  const it=D[cur],h=it.h.slice(-per),has=it.h.length>=7;
  $('dgraph').hidden=!has;$('dwait').hidden=has;$('dwait').textContent=it.chk?'직접 고른 특가예요. 가격은 '+(+it.chk.slice(5,7))+'월 '+(+it.chk.slice(8))+'일 확인 기준이라 지금은 달라졌을 수 있어요.':'가격 기록을 모으는 중이에요. 1주일쯤 지나면 그래프가 보여요.';
  if(!has)return;
  const vs=h.map(x=>x[1]),avg=vs.reduce((a,b)=>a+b,0)/vs.length;
  $('drange').textContent=per===180?'최근 6개월':per===90?'최근 3개월':'최근 1개월';
  $('dstats').innerHTML='<div>지금<b>'+won(it.total)+'원</b></div><div>평균<b>'+won(avg)+'원</b></div><div class="lo">최저<b>'+won(Math.min(...vs))+'원</b></div><div>최고<b>'+won(Math.max(...vs))+'원</b></div>';
  requestAnimationFrame(()=>draw($('dchart'),h,true));
}
function open(i){
  cur=i;const it=D[i];
  $('dmeta').textContent=it.cat+' · '+it.shop+(it.deliv?' · '+it.deliv:'');
  $('dname').textContent=it.name;
  $('dbadge').innerHTML=it.badge?'<span class="badge '+esc(it.badge[0])+'">'+esc(it.badge[1])+'</span>':'';
  $('dtotal').innerHTML=won(it.total)+'<small>원</small>';
  $('dsplit').innerHTML='<span>상품가 <b>'+won(it.price)+'원</b></span> <span>+ 배송비 <b>'+won(it.ship)+'원</b></span>';
  const sh=[{shop:it.shop,price:it.price,ship:it.ship,url:it.url},...(it.offers||[])].sort((a,b)=>(a.price+a.ship)-(b.price+b.ship));
  $('dshopsbox').hidden=sh.length<2;
  $('dshops').innerHTML=sh.map((x,k)=>'<li'+(k?'':' class="best"')+'><span><b>'+esc(x.shop)+'</b>'+(k?'':' <em>최저</em>')+'<small>상품가 '+won(x.price)+'원 + 배송비 '+won(x.ship)+'원</small></span><strong>'+won(x.price+x.ship)+'원</strong></li>').join('');
  $('dgo').href=it.url;$('dgo').textContent=it.shop+'에서 보기';
  dlg.showModal();dfill();
}
if(grid)grid.onclick=e=>{const b=e.target.closest('.deal');if(b)open(+b.dataset.i)};
document.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>open(+b.dataset.open));
$('dper').onclick=e=>{const b=e.target.closest('button');if(!b)return;per=+b.dataset.d;document.querySelectorAll('#dper button').forEach(x=>x.classList.toggle('on',x===b));dfill()};
$('dx').onclick=()=>dlg.close();
dlg.addEventListener('click',e=>{if(e.target===dlg)dlg.close()});
const rdo=new ResizeObserver(()=>{if(dlg.open)dfill()});rdo.observe($('dchart'));

// 커뮤니티 핫딜
function ago(t){const m=Math.max(0,Math.round((Date.now()-new Date(t))/60000));return m<1?'방금':m<60?m+'분 전':m<1440?Math.floor(m/60)+'시간 전':Math.floor(m/1440)+'일 전'}
document.querySelectorAll('#hlist time').forEach(t=>t.textContent=ago(t.getAttribute('datetime')));
if($('hsrc')){
  let hf='전체',hq=new URLSearchParams(location.search).get('q')||'',hshow=30;
  $('hq').value=hq;
  const happly=()=>{let n=0;
    document.querySelectorAll('#hlist li[data-s]').forEach(x=>{const ok=(hf==='전체'||x.dataset.r===hf||x.dataset.s===hf)&&(!hq||x.textContent.includes(hq));if(ok)n++;x.hidden=!ok||n>hshow});
    $('hcnt').textContent=(hq?'"'+hq+'" 검색 결과 ':'')+n+'개 · 최근 3일';$('hmore').hidden=n<=hshow};
  $('hsrc').onclick=e=>{const b=e.target.closest('button');if(!b)return;hf=b.dataset.f;hshow=30;document.querySelectorAll('#hsrc button').forEach(x=>x.classList.toggle('on',x===b));happly()};
  $('hform').onsubmit=e=>{e.preventDefault();hq=$('hq').value.trim();hshow=30;history.replaceState(null,'',hq?'?q='+encodeURIComponent(hq):location.pathname);happly()};
  $('hmore').onclick=()=>{hshow+=30;happly()};
  happly();
}
}
