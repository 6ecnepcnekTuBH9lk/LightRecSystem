'use strict';
const $ = id => document.getElementById(id);
const esc = x => String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const fmt = (x,n=2) => x == null ? 'нет данных' : x.toFixed(n).replace('.',',');
const label = (type, i) => type + String(i+1).padStart(2,'0');
const methods = {user:'User-Based',item:'Item-Based',average:'Среднее товара',hybrid:'Гибридный'};
let tab='pick', data, u=0, request=0;

async function api(path, body) {
  const res = await fetch(path,body ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)} : {});
  const obj = await res.json();
  if (!res.ok) throw Error(obj.error);
  return obj;
}
function error(err){
  $('error').hidden=false;
  $('error').textContent=err.message;
}
async function refresh(){
  const id=++request;
  const params = new URLSearchParams({u});
  for (const key of ['mode','k','t','cat','budget','cut','min']){
    if (!$(key).reportValidity()) return;
    params.set(key,$(key).value);
  }
  try{
    const next=await api('/api?'+params);
    if(id!==request) return;
    data=next;
    $('error').hidden=true;
    $('u').replaceChildren(...data.names.map((name,i)=>new Option(name,i)));
    $('u').value=u;
    if($('cat').options.length===1){
      for(const c of new Set(data.products.map(p=>p[1]))) $('cat').add(new Option(c,c));
    }
    $('export').href='/export?'+params;
    render();
  }catch(e){error(e);}
}
function art(color,kind){
  const pants=kind==='pants', short=['polo','tee','stripe'].includes(kind);
  const bottom=kind==='coat'?154:139;
  const d=pants?'M51 16H109L119 148L85 151L80 67L75 151L41 148Z':
    `M63 23Q80 34 97 23L126 35${short?'L149 72L125 86L116 67':'L151 124L130 130L116 70'}L118 ${bottom}H42L44 70${short?'L35 86L11 72':'L30 130L9 124'}L34 35Z`;
  let decor=pants?'M51 26H109M80 26V55M50 45L66 27M94 27L110 45M43 140L74 143M86 143L117 140':
    `M44 ${bottom-7}H116M63 24Q80 55 97 24M34 36L44 70M126 36L116 70`;
  if(['shirt','jacket','cardigan','coat','polo'].includes(kind)){
    decor+=`M62 23L57 44L70 39L80 53L90 39L103 44L98 23M80 52V${kind==='polo'?72:bottom}`;
    if(kind!=='polo') decor+='M49 94L66 89M94 89L111 94M80 67h2M80 82h2M80 97h2M80 112h2';
  }
  if(kind==='hood') decor+='M60 23Q80 -6 100 23L80 44ZM71 39V72M89 39V72M55 118L62 94H98L105 118Z';
  if(kind==='stripe') for(let y=58;y<130;y+=13) decor+=`M45 ${y}H115`;
  if(kind==='knit') for(let x=53;x<113;x+=13) decor+=`M${x} 51q-5 7 0 13t0 13t0 13t0 13t0 13t0 13`;
  return `<svg viewBox="0 0 160 164" aria-hidden="true"><ellipse cx="80" cy="155" rx="49" ry="4" fill="#000" opacity=".045"/><path d="${d}" fill="${color}" stroke="#0002" stroke-width="1.5"/><path d="${decor}" fill="none" stroke="${kind==='stripe'?'#ddd':'#0004'}" stroke-width="2" stroke-linecap="round"/></svg>`;
}
function card(i,rec){
  const [name,cat,style,price,color,kind]=data.products[i], r=data.matrix[u][i];
  const footer=rec ? `<div class="pair line"><span class="score">${fmt(rec.score)} / 5</span><button class="link" data-detail="${i}">Расчёт</button></div>`:
    `<div class="stars">${[1,2,3,4,5].map(v=>`<button data-rate="${v}" data-i="${i}" class="${v===r?'chosen':''}" aria-label="${name}: ${v}">${v}</button>`).join('')}${r?`<button class="remove" data-rate="0" data-i="${i}" title="Снять оценку">×</button>`:''}</div>`;
  return `<article class="card"><div class="art" style="background:${color}21"><small>${label('P',i)}</small>${art(color, kind)}</div><div class="info"><div class="pair"><span class="muted">${style}</span><b>${price.toLocaleString('ru-RU')} ₽</b></div><h3>${name}</h3><span class="muted">${cat} - ${rec?methods[rec.source]:'средний балл: '+fmt(data.pop[i])}</span>${footer}</div></article>`;
}
function grid(headers,rows){
  return '<div class="scroll"><table><thead><tr>'+headers.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
}
function details(i){
  const r=data.results.find(x=>x.index===i);
  const people=r.people.map(([v,s,x])=>[esc(data.names[v]),fmt(s,4),x,fmt(data.avg[v],4),fmt(s*(x-data.avg[v]),4)]);
  const goods=r.goods.map(([j,s,x])=>[data.products[j][0],fmt(s,4),x,fmt(s*x,4)]);
  $('inside').innerHTML=`<h2>${data.products[i][0]} (${label('P',i)})</h2>
    <div class="summary"><div class="pair"><strong>${methods[r.source]}</strong><span class="score">${fmt(r.score,4)} / 5</span></div>
    <p>${r.source==='average'?'Средняя оценка товара по всем профилям.':'Средний балл пользователя: '+fmt(data.avg[u],4)}${r.source==='hybrid'?(r.user!=null && r.item!=null ? '. Учтены оба прогноза.' : '. Доступен один прогноз.'):''}</p></div>
    <h3>User-Based: ${fmt(r.user,4)}</h3>
    ${people.length?grid(['Профиль','Сходство','Балл','Среднее','Вклад'],people):'Подходящих соседей нет.'}
    <h3>Item-Based: ${fmt(r.item,4)}</h3>
    ${goods.length?grid(['Товар','Сходство','Балл','Вклад'],goods):'Нет подходящих оценённых товаров.'}
    <h3>Коэффициент уверенности</h3>
    <p>МД = ${fmt(r.md,4)} &nbsp; МНД = ${fmt(r.mnd,4)} &nbsp; <b>КУ = ${fmt(r.ku,4)}</b></p>
    <p class="small">КУ рассчитывается отдельно и не меняет место товара в подборке.</p>`;
  $('dialog').showModal();
}
function matrices(){
  const a=data.analysis, view=$('view').value;
  const panel=(title,desc,body)=>`<section class="panel"><h2>${title}</h2><p>${desc}</p>${body}</section>`;
  if(view==='groups'){
    return panel('Количество групп: '+a.groups.length,'В одну группу входят профили, связанные напрямую или через других пользователей. Профили без оценок в расчёт не входят.',
      a.groups.map((group,i)=>`<div class="row"><b>Группа ${i+1}</b><span>${group.map(v=>label('U',v)+' '+esc(data.names[v])).join(', ')}</span></div>`).join(''));
  }
  if(view==='sparse'){
    const ids=a.retained_items.map(i=>label('P',i)), names=a.retained_users.map(i=>label('U',i));
    return panel(`После отбора: ${names.length} × ${ids.length}`,`Показаны профили с оценками. Индексы в массивах начинаются с нуля. Проверка восстановления: ${a.checked?'пройдена':'ошибка'}.`,
      grid(['Профиль',...ids],a.filtered.map((r,v)=>[names[v],...r.map(x=>x||'-')])))+
      Object.entries(a.formats).map(([key,obj])=>panel(key,'',Object.entries(obj).map(([k,v])=>`<b>${k}</b><pre>${JSON.stringify(v).replaceAll('],[','],\n[').replaceAll(',',', ')}</pre>`).join(''))).join('');
  }
  const ratings=view==='ratings', mat=ratings?data.matrix:a[view];
  const products=view==='items'||view==='id', distance=view==='ud'||view==='id';
  const title=ratings?'Матрица предпочтений':$('view').selectedOptions[0].text;
  const rows=mat.map((row,i)=>[products?label('P',i):label('U',i)+' '+esc(data.names[i]),...row.map(x=>{
    if(!x && ratings) return '<span class="muted">-</span>';
    const value=ratings?x/5:x;
    return `<span style="display:block;border-radius:4px;background:rgba(61,155,108,${value*.32})">${ratings?x:fmt(x,2)}</span>`;
  })]);
  return panel(title,ratings?'В строках указаны профили, в столбцах товары. Прочерк означает, что оценки пока нет.':distance?'Вне диагонали расстояние равно 1 - сходство. На диагонали стоят нули.':'Косинусное сходство. Для пустого вектора принято значение 0.',
    grid([products?'Товар':'Профиль',...mat[0].map((_,j)=>label(products||ratings?'P':'U',j))],rows));
}
function render(){
  if(!data)return;
  const count=data.matrix[u].filter(Boolean).length;
  document.querySelectorAll('[data-tab]').forEach(b=>b.classList.toggle('on',b.dataset.tab===tab));
  $('controls').hidden=tab!=='pick';
  $('export').hidden=tab!=='pick';
  $('mathcontrols').hidden=tab!=='math';
  $('title').textContent={pick:'Подбор одежды',catalog:'Каталог',math:'Анализ матриц'}[tab];
  $('subtitle').textContent=tab==='math'?`Профилей: ${data.names.length}, товаров: ${data.products.length}, оценок: ${data.matrix.flat().filter(Boolean).length}`:
    `${data.names[u]}: оценено ${count} из ${data.products.length}. `+(tab==='pick'?'В подборке: '+data.results.length:'Поставьте оценку от 1 до 5. Нажмите ×, чтобы её убрать.');
  const out=$('content');
  if(tab==='math')out.innerHTML=matrices();
  else if(tab==='catalog')out.innerHTML='<div class="cards">'+data.products.map((_,i)=>card(i)).join('')+'</div>';
  else {
    const cold=count?'':'<div class="notice">Пока товары отсортированы по среднему баллу. Оцените несколько вещей в каталоге, чтобы получить личную подборку.</div>';
    out.innerHTML=cold+(data.results.length?'<div class="cards">'+data.results.map(r=>card(r.index,r)).join('')+'</div>':
      '<div class="panel empty"><h2>Нет подходящих товаров</h2><p>Сбросьте фильтры или проверьте оценки в каталоге.</p></div>');
  }
}
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{tab=b.dataset.tab;render();});
$('u').onchange=()=>{u=Number($('u').value);refresh();};
for(const key of ['k','t','cut','min','budget','mode','cat']) $(key).onchange=refresh;
$('view').onchange=render;
$('reset').onclick=()=>{
  for(const [k,v] of Object.entries({mode:'hybrid',k:3,t:0.4,cat:'',budget:''})) $(k).value=v;
  refresh();
};
$('content').onclick=async e=>{
  const {detail,i,rate}=e.target.dataset;
  if(detail!==undefined)details(Number(detail));
  if(rate!==undefined){
    try{await api('/rate',{u,i:Number(i),r:Number(rate)});await refresh();}
    catch(err){error(err);}
  }
};
$('close').onclick=()=>$('dialog').close();
$('plus').onclick=()=>{
  $('inside').innerHTML='<h2>Новый профиль</h2><form><input required maxlength="32" id="name" placeholder="Имя" aria-label="Имя"><button class="primary">Создать</button></form><p role="alert" id="msg"></p>';
  $('dialog').showModal();
  $('name').focus();
  $('inside').querySelector('form').onsubmit=async e=>{
    e.preventDefault();
    try{
      const obj=await api('/profile',{name:$('name').value});
      u=obj.u;tab='catalog';$('dialog').close();await refresh();
    }catch(err){$('msg').textContent=err.message;}
  };
};
refresh();
