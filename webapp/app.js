import {$,html,esc,table,action,load,field,notice,n,stat,pct,plot,save} from './tools.js'
import {estimate} from './estimate.mjs'
const r=await load('report.json'),points=await load('points.json'),usd=v=>'$'+n(v,0)
html('#work',`<div class="between"><a href="./">Toshkent · tumanlar va interaktiv xarita ↗</a><a href="regional.html">Avvalgi hududiy model ↗</a></div>
<div class="split"><form class="panel stack" id="home"><h2>Kvartira</h2><div class="fields"><label>Shahar<select name="city">${Object.entries(r.sale.cities).map(([id,c])=>`<option value="${id}" ${id==='tashkent'?'selected':''}>${esc(c.name)}</option>`).join('')}</select></label>
<label>Bozor<select name="market"><option value="secondary">Ikkilamchi</option><option value="primary">Yangi uy</option><option value="rent">Oylik ijara</option></select></label>
${field('Maydon · m²','sqm',65,14,300,.1)}${field('Xonalar','rooms',2,1,9)}${field('Qavat','floor',4,1,45)}${field('Jami qavat','floors',9,1,45)}
</div><label>E’lon narxi · USD, ixtiyoriy<input type="number" min="0" max="99999999" step="any" name="asking" placeholder="Narxni solishtiring"></label><button>Baholash →</button></form>
<div class="stack"><section id="out" class="panel tint"></section><div class="panel" id="cities"></div></div></div>
<div class="split"><div class="panel stack"><h2>Xona holati · CLIP</h2><label>Rasm tanlang<input id="image" type="file" accept="image/jpeg,image/png,image/webp"></label><small>Model va hisob moduli taxminan 101 MB. Tajriba natijasi narxga qo‘shilmaydi.</small><div id="label"></div></div><div class="panel stack">
<h2>Toshkent · yaqin obyektlar</h2><div class="fields">${field('Kenglik','lat',41.31,41.13,41.46,.000001)}${field('Uzunlik','lon',69.28,69.05,69.49,.000001)}</div><div id="poi"></div><small>To‘g‘ri chiziq bo‘ylab masofa. © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> ishtirokchilari.</small></div></div>
<div class="panel stack"><h2>Shaharlarni solishtirish</h2><div id="overview"></div><button class="light" id="save">Hisobot · TXT ↓</button></div>
<div class="panel stack"><h2>O‘zbekiston bo‘yicha uy-joy narxlari indeksi</h2>${plot([['O‘tgan yilning shu choragi = 100',Object.values(r.trend.official),'#125c67']],Object.keys(r.trend.official))}<small>Statistika qo‘mitasi. Indeks shahar prognozidan alohida.</small></div>`)
const f=$('#home')

const compare=document.createElement('details')
compare.id='marketCompare'
compare.innerHTML='<summary>Boshqa shaharlarda qancha turadi?</summary><p>Bir xil parametrlar. Faqat yetarli e’lonli shaharlar. Qiymatlar USD da.</p><div id="marketRows"></div><button class="compact" type="button">Jadvalni saqlash</button>'
$('#out').after(compare)

function render(){
 const p=Object.fromEntries(new FormData(f)),rent=p.market==='rent',d=rent?r.rent:r.sale,c=d.cities[p.city],a=+p.sqm
 const entries=Object.entries(d.cities).sort((a,b)=>b[1].median-a[1].median)
 const err=x=>x==null?'—':pct(x,2)
 html('#overview',`<p>${rent?'Oylik ijara':'Sotuv'} · ${n(d.n,0)} ta e’lon · model xatosi ${err(d.mdape)}, shahar medianasi bilan ${err(d.baseline)}. 35 ta e’lon chegarasi. Kamida 10 ta test misolida xato ko‘rsatiladi.</p>`+table(['Shahar','E’lonlar','Median USD/m²','Test','Median xato','Baho'],entries.map(([,v])=>[v.name,v.n,n(v.median),v.test,err(v.mdape),v.enabled?'Bor':'Namuna kam'])))
 const max=entries[0][1].median||1
 html('#cities',`<h2>Median narx · USD/m²</h2><svg viewBox="0 0 700 320" style="background:#f1f6f6;border-radius:12px" role="img" aria-label="Shahar markazlari">${entries.map(([k,v])=>{let x=40+(v.point[1]-59)*44,y=25+(43-v.point[0])*51;return `<g data-city="${k}" style="cursor:pointer"><title>${esc(v.name)} · ${n(v.median)}</title><circle cx="${x}" cy="${y}" r="${7+v.median/max*17}" fill="${k===p.city?'#c75a12':v.enabled?'#125c67':'#879599'}" opacity=".78" stroke="white"/>${['nukus','tashkent','samarkand','termez','buhara','fergana'].includes(k)?`<text x="${x}" y="${y-25}" font-size="16" text-anchor="middle">${esc(v.name)}</text>`:''}</g>`}).join('')}</svg><small>Nuqtani bosing. Doira kattaligi narxni, sariq rang tanlangan shaharni bildiradi. Markazlar © GeoNames.</small>`)
 document.querySelectorAll('[data-city]').forEach(g=>g.onclick=()=>{f.city.value=g.dataset.city;render()})
 compare.hidden=true
 if(!f.checkValidity()||+p.floor>+p.floors||!c?.enabled)return html('#out',c?.enabled?'Maydon va qavatlarni tekshiring.':'Ushbu bozor uchun e’lonlar yetarli emas.')
 if(+p.sqm/+p.rooms<6)return html('#out','Har bir xona uchun kamida 6 m² maydon kiriting.')
 const result=estimate(d,c,p)
 if(!result)return html('#out','Baho uchun ma’lumot yetarli emas.')
 const {price,reference,relative,error}=result
 const rows=entries.flatMap(([,city])=>{
  const item=estimate(d,city,p)
  if(!item)return []
  return [{city:city.name,price:Math.round(item.price),delta:Math.round(item.price)-Math.round(price),
   count:city.n,test:item.test,error:item.error==null?'—':pct(item.error,2)}]
 }).sort((a,b)=>a.price-b.price)
 compare.hidden=false
 const columns=['Shahar',rent?'Ijara / oy':'Sotuv',c.name+' bilan farq','E’lon','Test','Median xato']
 html('#marketRows',table(columns,rows.map(x=>[x.city,usd(x.price),x.delta>0?'+'+n(x.delta,0):n(x.delta,0),x.count,x.test,x.error])))
 compare.querySelector('button').onclick=()=>save('shaharlar.txt',d.snapshot+' · USD · '+p.sqm+' m² · '+p.rooms+' xona · '+p.floor+'/'+p.floors+' · '+p.market+'\n'+[columns,...rows.map(x=>Object.values(x))].map(r=>r.join('\t')).join('\n'))

 html('#out',`<small>${esc(c.name)} · ${rent?'oylik ijara':'sotuv'} · ${d.snapshot}</small><strong class="big stat">${usd(price)}</strong><p>${n(price/a)} USD/m² · ${c.n} ta e’lon · Testda ${c.test} ta misol</p>
 <p>${error==null?'Bu shaharda median xatoni ko‘rsatish uchun kamida 10 ta test misoli kerak.':'Shahar bo‘yicha tarixiy median xato '+err(error)+'.'}</p>
 <p>Shahar medianasi × maydon · <b>${usd(reference)}</b><br>Model bahosining farqi ${relative>0?'+':''}${pct(relative,1)}</p>
 <small>Bu solishtirishda faqat maydon va shahar hisobga olingan. Median xato bitta kvartira uchun kafolatlangan chegara bermaydi.</small>${+p.asking?`<b>E’lon bahodan ${pct(Math.abs(p.asking/price-1))} ${p.asking>price?'yuqori':'past'}</b>`:''}<br><small>Taxminiy e’lon narxi. Bitim narxi va kelajakdagi o‘sishni ko‘rsatmaydi.</small>`)
}
f.oninput=render;f.onsubmit=action(render)
function poi(){
 const [lat,lon]=['lat','lon'].map(k=>$('[name='+k+']'))
 if(!lat.checkValidity()||!lon.checkValidity())return html('#poi','Koordinatalarni tekshiring')
 let d={}
 for(const [key,a,b] of points)d[key]=Math.min(d[key]??Infinity,Math.hypot((lat.value-a)*111.2,(lon.value-b)*111.2*Math.cos(lat.value*Math.PI/180)))
 html('#poi',Object.entries(d).map(([k,v])=>`<div class="between">${({metro:'Metro',school:'Maktab',kindergarten:'Bog‘cha'})[k]||esc(k)}<b>${n(v)} km</b></div>`).join(''))
}
for(const k of ['lat','lon'])$('[name='+k+']').oninput=poi
$('#image').onchange=action(async e=>{
 const f=e.target.files[0];if(!f)return;html('#label','CLIP yuklanmoqda…')
 try{const v=await (await import('./vision.js')).classify(f);html('#label','Taxmin · '+esc(v[0].label)+'<small>O‘xshashlik '+n(v[0].score,3)+'</small>')}catch{html('#label','Rasmni tekshirib, internetga qayta ulaning.')}
})
$('#save').onclick=()=>save('narxlar.txt',$('#out').innerText+'\n'+$('#overview').innerText)
render();poi()
