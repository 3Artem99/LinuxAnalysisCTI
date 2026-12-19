// Считаем решения заново, до обращения к review. Интервалы замкнуты.
const Research = (() => {
  const rules = {either:'ИЛИ', ioc:'IP', burst:'Частота', both:'И'};
  const base = {rule:'either', k:5, w:300, fp:1, fn:10, omit:[]};
  const ids = Array.from({length:10}, (_,i) => 'I' + String(i+1).padStart(2,'0'));
  const int = (v,min,max) => Number.isInteger(v) && v >= min && v <= max;
  const valid = c => c && Object.keys(rules).includes(c.rule) && int(c.k,1,8) && int(c.w,1,600)
    && int(c.fp,0,100) && int(c.fn,0,100) && Array.isArray(c.omit)
    && c.omit.length === new Set(c.omit).size && c.omit.every(x => ids.includes(x));
  function prepare(items) {
    return items.map(e=>({...e, times:e.lines.filter(([,line])=>line.includes(' Failed password '))
      .map(([,line])=>Date.parse(line.slice(0,20))/1000)}));
  }
  function peak(times, w) {
    let count=0, left=0;
    for (let i=0; i<times.length; i++) {
      while (times[i]-times[left]>w) left++;
      count=Math.max(count,i-left+1);
    }
    return count;
  }
  function evaluate(items,c) {
    const rows = items.map(e=>{
      const n=peak(e.times,c.w), ip=!!e.key && !c.omit.includes(e.key), burst=n>=c.k;
      const alert={ioc:ip,burst,either:ip||burst,both:ip&&burst}[c.rule];
      return {...e,n,ip,burst,alert};
    });
    const m={TP:0,FP:0,FN:0,TN:0};
    for (const row of rows) {
      row.verdict=row.alert ? (row.review?'TP':'FP') : (row.review?'FN':'TN');
      m[row.verdict]++;
    }
    const {TP,FP,FN}=m;
    const div=(n,d)=>d?n/d:null;
    return {...m,rows,alerts:TP+FP,precision:div(TP,TP+FP),recall:div(TP,TP+FN),
      f1:div(2*TP,2*TP+FP+FN),cost:c.fp*FP+c.fn*FN};
  }
  function addresses(text) {
    const set=new Set();
    let invalid=0, duplicates=0;
    for(const line of text.split(/\r?\n/)) {
      const ip=line.split('#',1)[0].trim();
      if(!ip) continue;
      const parts=ip.split('.');
      if(parts.length!==4 || !parts.every(v=>/^(0|[1-9]\d{0,2})$/.test(v) && Number(v)<=255)) invalid++;
      else if(set.has(ip)) duplicates++;
      else set.add(ip);
    }
    if(!set.size) throw Error('Нет подходящих IPv4. Проверьте формат обоих файлов.');
    return {set,invalid,duplicates};
  }
  function overlap(a,b) {
    const A=addresses(a), B=addresses(b);
    const groups=[[...A.set].filter(ip=>!B.set.has(ip)),[...A.set].filter(ip=>B.set.has(ip)),
                  [...B.set].filter(ip=>!A.set.has(ip))];
    return {groups,stats:{counts:groups.map(g=>g.length),errors:[A.invalid,B.invalid],
      duplicates:[A.duplicates,B.duplicates]}};
  }
  return {rules,base,ids,int,valid,prepare,peak,evaluate,overlap};
})();

function mountResearch(root) {
  const {rules,base,ids,int,valid,prepare,peak,evaluate,overlap}=Research;
  const section=root.querySelector('#r7');
  const $=id=>section.querySelector('#r7-'+id);
  const all=s=>[...section.querySelectorAll(s)];
  const train=prepare(researchData.train), transfer=prepare(researchData.transfer);
  const standard=evaluate(train,base);
  const eq=(x,y)=>x.rule===y.rule && x.w===y.w && x.k===y.k && x.fp===y.fp && x.fn===y.fn && [...x.omit].sort().join() === [...y.omit].sort().join();
  const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
  const pct=v=>v==null?'—':(100*v).toFixed(1).replace('.',',')+' %';
  const table=(head,body,cls='')=>'<div class="table7"><table class="'+cls+'"><thead><tr>'+head.map(v=>'<th scope="col">'+v+'</th>').join('')+
    '</tr></thead><tbody>'+body.map(row=>'<tr>'+row.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
  const fields=['Автор и название','Ссылка и версия','Тип и формат','Откуда берутся сведения','Способ получения и доступ','Период обновления и охват','Когда получен файл (UTC)','Пригодность для SSH и ограничения'];
  const planKeys=['question','factor','fixed','prediction'];
  const key='linuxanalysiscti.research.notebook.v1';
  const fresh=()=>({version:1,notes:{},plans:[],locked:false,runs:[],nextRun:1,config:base,transfer:null,limit:15,source:null});
  const configText=c=>rules[c.rule]+' · '+c.k+' за '+c.w+' с · '+(c.omit.length?'без '+c.omit.join(', '):'все IP')+' · FP × '+c.fp+', FN × '+c.fn;
  const cmd=(c,t=false)=>'python3 -m tools.analysis.practicum --rule '+c.rule+' --window '+c.w+' --threshold '+c.k+
    c.omit.map(v=>' --omit '+v).join('')+' --fp '+c.fp+' --fn '+c.fn+(t?' --transfer':'');
  $('passports').innerHTML=['A','B'].map(s=>'<div><h3>Источник '+s+'</h3>'+fields.map((f,i)=>'<label>'+f+'<input data-note="'+s+i+'"></label>').join('')+'</div>').join('');
  const notes=all('[data-note]');
  const names=notes.map(i=>i.dataset.note);
  const stamp=()=>new Date().toISOString();
  let db=fresh(), selected='FN', groups=null;
  function verify(x) {
    const short=v=>typeof v==='string' && v.length<=5000;
    const plan=p=>p && planKeys.every(k=>short(p[k]) && p[k].trim()) && short(p.time);
    const okSource=s=>s && ['Учебные строки','Архив FireHOL','Свои файлы'].includes(s.name)
      && ['counts','errors','duplicates'].every(k=>Array.isArray(s[k]) && s[k].length===(k==='counts'?3:2) && s[k].every(v=>int(v,0,4000000)))
      && s.counts[0]+s.counts[1]>0 && s.counts[2]+s.counts[1]>0;
    if(x?.version!==1 || !valid(x.config) || !int(x.limit,0,24) || typeof x.locked!=='boolean'
      || !x.notes || typeof x.notes!=='object' || Array.isArray(x.notes)
      || !Object.entries(x.notes).every(([k,v])=>names.includes(k) && short(v))
      || !Array.isArray(x.plans) || !x.plans.every(plan)
      || (x.locked && (!x.plans.length || !planKeys.every(k=>x.plans.at(-1)[k]===x.notes[k])))
      || !Array.isArray(x.runs) || !x.runs.every(r=>valid(r?.c)&&short(r.memo)&&short(r.time)&&int(r.plan,1,x.plans.length))
      || !(x.transfer===null || (valid(x.transfer?.c) && !x.transfer.c.omit.length && short(x.transfer.forecast)
        && short(x.transfer.time) && int(x.transfer.plan,1,x.plans.length)))
      || !(x.source===null || okSource(x.source))) throw Error('Файл не соответствует блокноту 07★. Текущие записи сохранены.');
    // В ранних блокнотах номер совпадал с позицией в истории.
    if(x.nextRun===undefined && x.runs.every(r=>r.number===undefined)){
      x.runs.forEach((r,i)=>r.number=i+1);
      x.nextRun=x.runs.length+1;
    }
    if(!int(x.nextRun,1,Number.MAX_SAFE_INTEGER) || !x.runs.every((r,i)=>
      int(r.number,1,x.nextRun-1) && (!i||r.number>x.runs[i-1].number) &&
      (r.edited===undefined||short(r.edited))))
      throw Error('Проверьте номера опытов в JSON. Текущие записи сохранены.');
    return x;
  }
  function save() {
    try {localStorage.setItem(key,JSON.stringify(db));$('persist').textContent='Блокнот сохранён в браузере';}
    catch {$('persist').textContent='Скачайте JSON до выхода. Хранение недоступно.';}
  }
  try {
    const raw=localStorage.getItem(key);
    if(raw) db=verify(JSON.parse(raw));
  } catch {$('restore').textContent='Не удалось прочитать сохранение. Восстановите копию JSON.';}
  $('import').onclick=()=>$('json').click();
  $('json').onchange=async e=>{
    const f=e.target.files[0];e.target.value='';
    if(!f)return;
    try {
      if(f.size>4000000) throw Error('Файл слишком большой.');
      const incoming=verify(JSON.parse(await f.text()));
      if((db.runs.length||db.plans.length||Object.entries(db.notes).some(([k,v])=>k!=='factor' && v)) &&
        !confirm('Заменить текущий блокнот содержимым файла? Перед заменой можно скачать копию.'))return;
      db=incoming;groups=null;selected='FN';restore();save();
      $('restore').textContent='Записи восстановлены. Опытов — '+db.runs.length+'.';
    } catch(err){$('restore').textContent='Не удалось загрузить. '+err.message;}
  };
  notes.forEach(el=>{
    el.maxLength=5000;
    el.oninput=()=>{db.notes[el.dataset.note]=el.value;save();checklist();};
  });
  const quizzes=[
    'Какое число в журнале означало бы «хорошо»? Две системы могут дать по 15 тревог и пропустить разное число важных входов. Попробуйте выбрать утверждение с измеримым результатом.',
    'Даже если один дополнительный список поможет найти спорный вход, откуда мы узнаем про все остальные списки? Поищите вопрос, на который хватит наших 24 эпизодов.',
    'Верно. Дважды разберём те же 24 эпизода и посчитаем важные случаи без тревоги. Если при пороге четыре их станет меньше, данные поддержат гипотезу. Само число звонков этого не покажет.'
  ];
  all('[data-choice]').forEach(b=>b.onclick=()=>{
    all('[data-choice]').forEach(a=>a.setAttribute('aria-pressed',String(a===b)));
    $('quiz').querySelector('output').textContent=quizzes[b.dataset.choice];
  });
  const example=train.find(e=>e.id==='E15');
  const lines=row=>row.lines.map(([n,s])=>n+'  '+s).join('\n');
  $('raw').textContent=lines(example);
  $('peak-check').onclick=()=>{
    const n=$('peak').valueAsNumber;
    $('peak-answer').textContent=!int(n,0,6)?'Введите целое число от 0 до 6.':
      n===peak(example.times,300)?'Верно. Окно до 09:54:00 включает строки 58–61. До 09:55:01 помещаются строки 59–62. Получается по четыре отказа.':
      n===6?'Прочитайте первое слово после sshd[3063]. Строка 63 сообщает, что пароль приняли. Считайте только отказы.':
      n===5?'Это число всех отказов. Вычтите пять минут из 09:55:01. Попадает ли в этот интервал строка 58?':
      'Поставьте правую границу на строку 61. Сколько отказов вы увидите за последние пять минут, включая саму строку 61?';
  };
  function renderPlan() {
    const p=db.plans.at(-1);
    for(const el of notes.filter(n=>planKeys.includes(n.dataset.note))) {
      el.readOnly=db.locked;
      el.disabled=el.tagName==='SELECT' && db.locked;
    }
    $('plan-state').textContent=db.locked?'Запись №'+db.plans.length+' · '+p.time.slice(0,16).replace('T',' ')+' UTC':'Новая запись';
    $('lock').textContent=db.locked?'Начать новый прогноз':'Зафиксировать гипотезу';
    $('history').hidden=!db.plans.length;
    $('history').querySelector('div').innerHTML=db.plans.map((p,i)=>'<p><b>№'+(i+1)+'</b> '+planKeys.map(k=>esc(p[k])).join(' · ')+'</p>').join('');
  }
  $('lock').onclick=()=>{
    if(db.locked)db.locked=false;
    else {
      const p=Object.fromEntries(planKeys.map(k=>[k,db.notes[k]||'']));
      if(!planKeys.every(k=>p[k].trim())){$('plan-state').textContent='Запишите вопрос, постоянные условия и прогноз.';return;}
      db.plans.push({...p,time:stamp()}); db.locked=true;
    }
    renderPlan();showTransfer();save();checklist();
  };
  function sourceView(){
    const s=db.source;if(!s)return;
    const [a,common,b]=s.counts, total=a+common+b;
    const labels=['Только A','Общие','Только B'];
    $('set-title').textContent=s.name+' · '+total+' в объединении';
    const snap=researchData.archive;
    const origin=s.name==='Архив FireHOL'?'<p class="muted">18.12.2026 · A — blocklist.de, '+snap.sources[0].source_utc.slice(11,19)+' UTC · B — BruteForceBlocker, '+snap.sources[1].source_utc.slice(11,19)+' UTC. Ревизия '+snap.revision.slice(0,8)+'.</p>':'';
    $('sample').setAttribute('aria-pressed',String(s.name==='Учебные строки'));
    $('snapshot').setAttribute('aria-pressed',String(s.name==='Архив FireHOL'));
    $('set-view').innerHTML=origin+table(['Источник','Уникальных','Повторов','Ошибок'],
      [['A',a+common,s.duplicates[0],s.errors[0]],['B',b+common,s.duplicates[1],s.errors[1]]])+
      '<div class="segments">'+s.counts.map((n,i)=>'<button data-portion="'+i+'" aria-label="'+labels[i]+' · '+n+'" style="width:'+100*n/total+'%" '+(n?'':'disabled')+'></button>').join('')+'</div>'+
      '<div class="actions">'+s.counts.map((n,i)=>'<button data-region="'+i+'">'+labels[i]+' · '+n+'</button>').join('')+
      '</div><p>Жаккар = '+common+' / '+total+' ≈ '+(100*common/total).toFixed(2).replace('.',',')+' %</p>';
    $('members').textContent='';
    if(!groups)$('members').textContent='Здесь сохранены только количества. Для просмотра отдельных адресов выберите учебный пример или загрузите файлы.';
    all('[data-portion]').forEach(b=>b.onclick=()=>all('[data-region]')[+b.dataset.portion].click());
    all('[data-region]').forEach(b=>b.onclick=()=>{
      const i=+b.dataset.region;
      if(!groups){$('members').textContent=labels[i]+' — '+s.counts[i]+'. Для просмотра строк нужны файлы.';return;}
      $('members').innerHTML='<pre>'+esc(groups[i].slice(0,100).join('\n')||'Пустая группа')+'</pre>'+
        (groups[i].length>100?'Показаны первые 100 адресов.':'');
    });
  }
  function source(name,result) {
    db.source={name,...result.stats};groups=result.groups;
    $('load-note').textContent='';sourceView();save();checklist();
  }
  const sample=()=>overlap('192.0.2.10\n 192.0.2.20 \n192.0.2.20\n192.0.2.999','192.0.2.20\n192.0.2.30');
  $('sample').onclick=()=>source('Учебные строки',sample());
  $('snapshot').onclick=()=>{
    const s=researchData.archive;
    source('Архив FireHOL',{groups:null,stats:{counts:[s.only_a,s.shared,s.only_b],
      errors:s.sources.map(t=>t.invalid),duplicates:s.sources.map(t=>t.duplicates)}});
  };
  $('read').onclick=async()=>{
    try {
      const files=[$('file-a'),$('file-b')].map(e=>e.files[0]);
      if(!files.every(f=>f && f.size<=2000000))throw Error('Выберите два файла до 2 МБ каждый.');
      const [a,b]=await Promise.all(files.map(f=>f.text()));
      source('Свои файлы',overlap(a,b));
      $('load-note').textContent='Данные рассчитаны в браузере. Запишите версии в паспортах.';
    }catch(err){$('load-note').textContent=err.message+' Предыдущее сравнение сохранено.';}
  };

  const statsHead=['Вариант','Тревоги','TP','FP','FN','TN','Точность','Полнота','F1'];
  const stats=(name,m)=>[name,m.alerts,m.TP,m.FP,m.FN,m.TN,pct(m.precision),pct(m.recall),pct(m.f1)];
  const outcome={TP:'Нужная проверка',FP:'Лишняя проверка',FN:'Пропуск',TN:'Штатный эпизод'};
  const evidence=r=>'<h3>'+r.id+' · '+esc(r.account)+' · '+outcome[r.verdict]+'</h3>'+
    '<pre class="evidence">'+esc(lines(r))+'</pre><p>Пик отказов — '+r.n+'. '+
    (r.key?(r.ip?'Совпадение с адресом ':'Исключён индикатор ')+r.key+'. ':'Совпадения с IP нет. ')+
    'Порог '+(r.burst?'достигнут':'не достигнут')+'. '+(r.alert?'Правило выдало тревогу.':'Правило оставило эпизод без тревоги.')+'</p>'+
    '<p><b>Основание разметки · review='+r.review+'</b><br>'+esc(r.basis)+'</p>';
  function matrix(target,m,type,focus) {
    const cell=k=>'<button data-outcome="'+k+'" class="'+(k[0]==='F'?'error':'')+'" aria-pressed="'+(k===type)+'">'+k+' · '+m[k]+'</button>';
    const rows=m.rows.filter(e=>e.verdict===type);
    const chosen=rows.find(e=>e.id===focus)||rows[0];
    target.innerHTML=table(['Решение','Нужна проверка','Штатно'],[['Тревога',cell('TP'),cell('FP')],['Без тревоги',cell('FN'),cell('TN')]],'matrix')+
      '<div class="actions">'+rows.map(r=>'<button data-event="'+r.id+'" aria-pressed="'+(r===chosen)+'">'+r.id+'</button>').join('')+'</div>'+
      (chosen?evidence(chosen):'<p>Случаев с исходом '+type+' нет. Выберите другую ячейку.</p>');
    for (const btn of target.querySelectorAll('button'))btn.onclick=()=>{
      const next=btn.dataset.outcome||type;
      if(target===$('breakdown'))selected=next;
      matrix(target,m,next,btn.dataset.event);
      target.querySelector(btn.dataset.event?'[data-event="'+btn.dataset.event+'"]':'[data-outcome="'+next+'"]').focus({preventScroll:true});
    };
  }
  const metricsView=m=>'<div class="metrics">'+[['Тревоги',m.alerts],['Точность',pct(m.precision)],['Полнота',pct(m.recall)],['F1',pct(m.f1)]].map(
    ([l,v])=>'<div>'+l+'<strong>'+v+'</strong></div>').join('')+'</div>';
  $('list').innerHTML=ids.map(id=>{
    const episodes=train.filter(e=>e.key===id).map(e=>e.id).join(', ');
    return '<label><input type="checkbox" value="'+id+'" data-ip="'+id+'"> '+id+' · '+(episodes||'нет эпизодов')+'</label>';
  }).join('');
  function settings(){
    for(const k of ['rule','k','w','fp','fn'])$(k).value=db.config[k];
    all('[data-ip]').forEach(box=>box.checked=!db.config.omit.includes(box.dataset.ip));
    $('limit').value=db.limit;
  }
  function apply(c) {db.config=c;settings();render();save();}
  function readConfig(prefix=''){
    const c={rule:$(prefix+'rule').value,omit:[...$(prefix+'list').querySelectorAll('input')].filter(b=>!b.checked).map(b=>b.value)};
    for(const k of ['k','w','fp','fn'])c[k]=$(prefix+k).valueAsNumber;
    return c;
  }
  function read(){
    const c=readConfig();
    if(!valid(c)) {
      $('status').textContent='Нужно целое число. Порог 1–8, окно 1–600 с, цена 0–100. Ниже последний допустимый расчёт.';
      $('keep').disabled=$('freeze').disabled=true;
      return;
    }
    db.config=c;render();save();
  }
  ['rule','k','w','fp','fn'].forEach(k=>$(k).oninput=read);
  all('[data-ip]').forEach(b=>b.onchange=read);
  $('reset').onclick=()=>apply(base);
  const changed=(a,b)=>a.rows.filter((r,i)=>r.alert!==b.rows[i].alert).map(r=>r.id);
  const editor=$('editor'), editForm=$('edit-form');
  // Одинаковые пределы и подписи полей. Черновик правки не участвует в обычном расчёте.
  const controls=$('rule').closest('.settings7').cloneNode(true);
  controls.querySelectorAll('[id]').forEach(el=>{
    el.id=el.id.replace('r7-','r7-edit-');
    if(el.type==='number')el.required=true;
  });
  $('edit-settings').append(controls);
  $('edit-list').innerHTML=$('list').innerHTML;
  $('edit-list').querySelectorAll('input').forEach(box=>box.removeAttribute('data-ip'));
  function previewEdit(){
    const c=readConfig('edit-');
    $('edit-label').textContent='Состав списка IP · '+(ids.length-c.omit.length)+' из '+ids.length;
    $('edit-save').disabled=!valid(c);
    if(!valid(c)){
      $('edit-preview').textContent='Введите целые числа. Порог 1–8, окно 1–600 с, цена 0–100.';
      return;
    }
    const m=evaluate(train,c);
    $('edit-preview').textContent='Тревоги — '+m.alerts+'. TP / FP / FN / TN — '+[m.TP,m.FP,m.FN,m.TN].join(' / ')+'. Потери — '+m.cost+'.';
  }
  function openEditor(r){
    editForm.dataset.number=r.number;
    $('edit-title').textContent='Изменить опыт №'+r.number+' · прогноз №'+r.plan;
    for(const k of ['rule','k','w','fp','fn'])$('edit-'+k).value=r.c[k];
    $('edit-list').querySelectorAll('input').forEach(box=>box.checked=!r.c.omit.includes(box.value));
    $('edit-list').closest('details').open=!!r.c.omit.length;
    $('edit-memo').value=r.memo;
    previewEdit();
    editor.showModal();
  }
  editForm.oninput=previewEdit;
  $('edit-cancel').onclick=()=>editor.close();
  editForm.onsubmit=e=>{
    e.preventDefault();
    const r=db.runs.find(run=>run.number===Number(editForm.dataset.number));
    const c=readConfig('edit-');
    if(!r || !valid(c))return;
    r.c=c;r.memo=$('edit-memo').value;r.edited=stamp();
    editor.close();
    updateHistory('Изменён опыт №'+r.number+'.');
    $('runs').querySelector('[data-edit-run="'+r.number+'"]').focus({preventScroll:true});
  };
  function updateHistory(message){
    $('kept').textContent=message;
    $('freeze-note').textContent='';
    history();showTransfer();save();checklist();
  }
  function history() {
    $('runs').innerHTML=!db.runs.length?'':table(['Опыт · прогноз','Настройки','TP / FP / FN / TN','Заметка','Действия'],db.runs.map((r,i)=>{
      const m=evaluate(train,r.c);
      return [r.number+' · №'+r.plan,configText(r.c),[m.TP,m.FP,m.FN,m.TN].join(' / '),esc(r.memo),
        '<button data-replay="'+i+'">Вернуть №'+r.number+'</button>'+
        '<button data-edit-run="'+r.number+'" aria-label="Изменить опыт №'+r.number+'">Изменить</button>'+
        '<button data-delete-run="'+r.number+'" aria-label="Удалить опыт №'+r.number+'">Удалить</button>'];
    }));
    all('[data-replay]').forEach(b=>b.onclick=()=>{apply(db.runs[b.dataset.replay].c);$('bench').scrollIntoView();});
    all('[data-edit-run]').forEach((b,i)=>b.onclick=()=>openEditor(db.runs[i]));
    all('[data-delete-run]').forEach((b,i)=>b.onclick=()=>{
      const r=db.runs[i];
      if(!confirm('Удалить опыт №'+r.number+' вместе с заметкой?\n'+configText(r.c)+'\nОтменить удаление нельзя. Выбор для SSH16 сохранится.'))return;
      db.runs.splice(i,1);
      updateHistory('Удалён опыт №'+r.number+'. Осталось опытов — '+db.runs.length+'.');
    });
  }
  $('keep').onclick=()=>{
    if(!db.locked){$('kept').innerHTML='Сначала <a href="'+esc(jump(2))+'">зафиксируйте прогноз на шаге 2</a>.';return;}
    const number=db.nextRun++;
    db.runs.push({number,plan:db.plans.length,c:db.config,memo:db.notes.memo||'',time:stamp()});
    db.notes.memo='';section.querySelector('[data-note="memo"]').value='';
    updateHistory('Записан опыт №'+number+'.');
  };
  const jump=n=>root===document?'#step'+n:'#lab07/step'+n;
  // Переход к упражнению в длинном шаге. В адресной строке оставляем номер шага.
  section.addEventListener('click',e=>{
    const button=e.target.closest('button[data-go]');
    if(!button)return;
    const target=$(button.dataset.go);
    const step=target.closest('section').id.slice(4);
    if(location.hash!==jump(step))window.history.replaceState(null,'',jump(step));
    target.tabIndex=-1;
    target.focus({preventScroll:true});
    target.scrollIntoView({block:'start'});
  });
  function queueChange(m) {
    const added=[],removed=[];
    m.rows.forEach((r,i)=>{
      if(r.alert!==standard.rows[i].alert)(r.alert?added:removed).push(r.id);
    });
    const diff=[];
    if(added.length)diff.push('Добавились '+added.join(', ')+'.');
    if(removed.length)diff.push('Выбыли '+removed.join(', ')+'.');
    return diff.join(' ')||'Состав очереди совпадает с базовым.';
  }
  function ratios(m) {
    const ratio=(n,d,v)=>d?n+' / '+d+' ≈ '+pct(v):'Знаменатель равен нулю. Доля не определена.';
    return table(['Что считаем','Числитель и знаменатель','Для текущих настроек'],[
      ['Точность','Нужные тревоги / все тревоги', ratio(m.TP,m.alerts,m.precision)],
      ['Полнота','Найденные / все требующие проверки', ratio(m.TP,m.TP+m.FN,m.recall)],
      ['F1','2 × TP / (2 × TP + FP + FN)',ratio(2*m.TP,2*m.TP+m.FP+m.FN,m.f1)]
    ]);
  }
  const isRatio=k=>['precision','recall','f1'].includes(k);
  function heat() {
    const c=db.config, metric=$('measure').value;
    const values=Array.from({length:8},(_,i)=>researchData.widths.map(w=>evaluate(train,{...c,k:i+1,w})[metric]));
    const max=isRatio(metric)?1:Math.max(1,...values.flat());
    const show=n=>n===null?'—':isRatio(metric)?(100*n).toFixed(1).replace('.',',')+'%':n;
    $('grid').innerHTML=table(['Порог',...researchData.widths],values.map((row,i)=>[i+1,...row.map((v,j)=>{
      const shade=v/max;
      const color=shade>.65?'white':'#102d42';
      const light=shade>.65?36-17*shade:98-47*shade;
      const w=researchData.widths[j];
      return '<button data-k="'+(i+1)+'" data-w="'+w+'" aria-label="Порог '+(i+1)+', '+w+' с, '+show(v)+'" aria-pressed="'+(c.k===i+1 && c.w===w)+
        '" style="background:hsl(171 51% '+light+'%);color:'+color+'">'+show(v)+'</button>';
    })]),'heat');
    const m=evaluate(train,c);
    $('cell').textContent=configText(c)+' · '+$('measure').selectedOptions[0].text+' — '+show(m[metric]);
    $('delta').innerHTML=table(['На SSH32','Тревоги','Ложные (FP)','Пропуски (FN)'],
      [['База',standard.alerts,standard.FP,standard.FN],['Выбрано',m.alerts,m.FP,m.FN]])+
      '<p>'+queueChange(m)+'</p>';
    $('curve').innerHTML=values[c.k-1].map((v,j)=>'<div class="bars"><span>'+researchData.widths[j]+' с</span><i><b style="width:'+100*v/max+'%"></b></i><strong>'+show(v)+'</strong></div>').join('');
    for (const b of $('grid').querySelectorAll('button'))b.onclick=()=>{
      const scroll=$('grid').firstChild.scrollLeft;
      apply({...c,k:+b.dataset.k,w:+b.dataset.w});
      $('grid').firstChild.scrollLeft=scroll;
      $('grid').querySelector('[aria-pressed=true]').focus({preventScroll:true});
    };
  }
  $('measure').onchange=heat;
  all('[data-drop]').forEach(b=>b.onclick=()=>{
    const id=b.dataset.drop, c={...base,omit:[id]}, m=evaluate(train,c);
    apply(c);
    const cases=m.rows.filter(r=>r.key===id);
    $('drop').innerHTML=table(statsHead,[stats('База',standard),stats('Без '+id,m)])+
      '<p>Исчезли совпадения у '+cases.map(r=>r.id).join(', ')+'. Из очереди выбыли '+(changed(standard,m).join(', ')||'0 эпизодов')+'.</p>'+
      cases.map(evidence).join('')+'<button type="button" class="go7" data-go="bench">Открыть опыт в матрице для сохранения</button>';
  });
  const lossRows=()=>Object.keys(rules).map(rule=>{
    const c={...db.config,rule}, m=evaluate(train,c);
    return [rules[rule],m.alerts,m.FP,m.FN,m.cost,m.alerts<=db.limit?'Да':'Нет'];
  });
  function costs() {
    const c=db.config, m=evaluate(train,c);
    all('[data-cost]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.cost===c.fp+','+c.fn)));
    $('costs').innerHTML='<p>Настройки шага 5 · '+configText(c)+'</p>'+
      table(['Правило','Тревоги','FP','FN','Потери','В лимите'],lossRows())+
      '<p class="idea7">Для правила «'+rules[c.rule]+'» потери составят '+m.FP+' × '+c.fp+' + '+m.FN+' × '+c.fn+' = <strong>'+m.cost+
      '</strong>. '+(m.alerts<=db.limit?'В смене хватит времени на все тревоги.':'Сверх лимита останется '+(m.alerts-db.limit)+'.')+'</p>';
  }
  all('[data-cost]').forEach(b=>b.onclick=()=>{
    const [fp,fn]=b.dataset.cost.split(',').map(Number);
    apply({...db.config,fp,fn});
  });
  $('limit').oninput=()=>{
    const n=$('limit').valueAsNumber;
    if(int(n,0,24)){db.limit=n;costs();save();}
    else $('costs').textContent='Нужен целый лимит от 0 до 24.';
  };
  const picked=()=>db.transfer?.c||db.config;
  function compareRows() {
    const m=evaluate(train,picked());
    return ['alerts','TP','FP','FN','TN','precision','recall','f1'].map((k,i)=>{
      const v=m[k], b=standard[k], d=v==null?null:v-b;
      return [statsHead[i+1],isRatio(k)?pct(b):b,isRatio(k)?pct(v):v,
        d==null?'—':(d>0?'+':'')+(isRatio(k)?(100*d).toFixed(1).replace('.',',')+' п. п.':d)];
    });
  }
  function comparison(){
    $('compare').innerHTML='<p>'+(db.transfer?'Первый выбор':'Рабочий вариант')+' · '+configText(picked())+'</p>'+
      table(['Показатель','Автор','Вы','Разность'],compareRows())+'<p class="muted">Разность долей дана в процентных пунктах до округления.</p>';
  }
  function planRuns(plan=db.plans.length) {
    const runs=db.runs.filter(r=>r.plan===plan);
    return {
      current:runs.some(r=>eq(r.c,db.config)),
      another:runs.some(r=>!eq(r.c,db.config)),
      pair:runs.some(r=>!eq(r.c,runs[0].c))
    };
  }
  function showTransfer() {
    const t=db.transfer;
    $('answer-transfer').hidden=!t;
    all('[data-after-transfer]').forEach(part=>part.hidden=!t);
    $('answer-wait').hidden=!!t;
    $('proposal').textContent=(t?'Сохранено '+t.time+' · прогноз №'+t.plan:'Текущий вариант')+' · '+configText(picked());
    $('freeze').hidden=!!t;
    const field=section.querySelector('[data-note="forecast"]');
    field.readOnly=!!t;
    $('ready').hidden=!!t;
    if(!t){
      const runs=planRuns();
      $('transfer-result').innerHTML='';
      const checks=[
        ['Прогноз зафиксирован'+(db.locked?' · №'+db.plans.length:''),db.locked],
        ['Все десять IP доступны',!db.config.omit.length],
        ['Текущий вариант сохранён под этим номером',db.locked&&runs.current],
        ['Другой вариант сохранён под тем же номером',db.locked&&runs.another]
      ];
      $('ready').innerHTML='<ul class="prep7">'+checks.map(([s,done])=>'<li class="'+(done?'met':'pending')+'">'+
        '<b>'+(done?'Готово':'Проверьте')+'</b> '+s+'</li>').join('')+'</ul>'+
        '<button type="button" class="go7" data-go="'+(db.locked?'bench':'plan')+'">'+
        (db.locked?'К опытам шага 5':'К прогнозу шага 2')+'</button>';
      return;
    }
    if($('transfer-result').childElementCount)return;
    const m=evaluate(transfer,t.c);
    $('transfer-result').innerHTML=table(statsHead,[stats('SSH32',evaluate(train,t.c)),stats('SSH16',m)])+
      '<p>Сравните со своим прогнозом. Внизу показаны ошибки на новом наборе. Нажмите на ячейку, затем на номер T…</p>'+
      '<details><summary>Числители и знаменатели для SSH16</summary>'+ratios(m)+'</details><div class="transfer-matrix"></div>'+
      '<p>После фиксации можно повторить проверку в терминале.</p><pre class="evidence">'+cmd(t.c,true)+'</pre>';
    matrix($('transfer-result').querySelector('.transfer-matrix'),m,m.FN?'FN':'FP');
  }
  $('freeze').onclick=()=>{
    if(db.transfer)return;
    const runs=planRuns();
    let warning='';
    if(!db.locked)warning='Зафиксируйте прогноз на шаге 2.';
    else if(db.config.omit.length)warning='Восстановите все индикаторы в шаге 5. Выбранные исключения относятся только к SSH32.';
    else if(!runs.current || !runs.another)warning='В шаге 5 сохраните текущий и хотя бы один другой вариант по последнему прогнозу.';
    else if(!db.notes.forecast?.trim())warning='Опишите ожидания до первого открытия.';
    $('freeze-note').textContent=warning;
    if(warning)return;
    db.transfer={c:db.config,plan:db.plans.length,forecast:db.notes.forecast,time:stamp()};
    render();save();
  };
  function render(){
    const m=evaluate(train,db.config);
    $('drop').textContent='';
    $('freeze-note').textContent='';
    $('kept').textContent='';
    $('keep').disabled=$('freeze').disabled=false;
    $('status').textContent=queueChange(m)+' Цена ошибок — '+m.cost+'.';
    $('list-label').textContent='Состав списка IP · '+(10-db.config.omit.length)+' из 10';
    $('command').textContent=cmd(db.config);
    $('summary').innerHTML=metricsView(m);
    $('formulas').innerHTML=ratios(m);
    matrix($('breakdown'),m,selected);
    heat();costs();showTransfer();comparison();checklist();
  }

  function checklist(){
    const checks=[
      ['2. Прогноз',db.plans.length],
      ['4. Два паспорта', ['A','B'].every(s=>fields.every((_,i)=>db.notes[s+i]?.trim()))],
      ['4. Вывод по источникам',db.notes.sources?.trim()],
      ['5. Два разных варианта одного прогноза',db.transfer ? planRuns(db.transfer.plan).pair : (db.locked&&planRuns().pair)],
      ['6. Разбор изменений',db.notes.sensitivity?.trim()],['7. Потеря IP',db.notes.lost?.trim()],
      ['8. Проверка переноса',db.transfer],['8. Объяснение результата',db.notes.reflection?.trim()],
      ['9. Вывод',db.notes.conclusion?.trim()],['9. Рекомендации',db.notes.recommendations?.trim()],
      ['10. Сравнение с автором',db.notes.compare?.trim()]
    ];
    const missing=checks.filter(([,ok])=>!ok).map(([label])=>label);
    $('checklist').textContent=missing.length?'Осталось проверить по шагам\n'+missing.join('\n')+'\nЧерновик можно скачать в любое время.':
      'Поля заполнены. Проверьте рассуждения, ссылки на строки и ограничения самостоятельно.';
  }
  function restore(){
    if(db.transfer)db.notes.forecast=db.transfer.forecast;
    notes.forEach(n=>{const name=n.dataset.note;n.value=db.notes[name]??(name==='factor'?'Порог отказов':'');db.notes[name]=n.value;});
    if(!db.source)db.source={name:'Учебные строки',...sample().stats};
    if(db.source.name==='Учебные строки')groups=sample().groups;
    for(const id of ['kept','freeze-note','drop','transfer-result','export-note','load-note'])$(id).textContent='';
    for(const id of ['file-a','file-b'])$(id).value='';
    sourceView();renderPlan();settings();history();render();
    $('persist').textContent=db.runs.length?'В блокноте опытов — '+db.runs.length:'Сохраняйте копию после занятия';
  }
  const csv=rows=>'\uFEFF'+rows.map(row=>row.map(v=>{
    let s=String(v??'');
    if(typeof v==='string' && /^[\s\u0000-\u001f]*[=+@-]/.test(s))s="'"+s;
    return '"'+s.replaceAll('"','""')+'"';
  }).join(',')).join('\r\n')+'\r\n';
  function sourcesRows() {
    const {name,counts:[a,ab,b],duplicates,errors}=db.source;
    return [['Поле','A','B'],...fields.map((f,i)=>[f,db.notes['A'+i],db.notes['B'+i]]),
      ['Расчёт',name,name],['Уникальных',a+ab,b+ab],['Ошибки',...errors],['Повторы',...duplicates],
      ['Только в источнике',a,b],['Общие',ab,ab],['Объединение',a+ab+b,a+ab+b]];
  }
  function experimentRows() {
    const rows=[['набор','гипотеза','UTC','правило','окно','порог','исключены','цена_FP','цена_FN','тревоги','TP','FP','FN','TN','precision','recall','F1','потери','комментарий','опыт','изменён_UTC']];
    function append(r,dataset){
      const c=r.c,m=evaluate(dataset===train?train:transfer,c);
      rows.push([dataset===train?'SSH32':'SSH16',r.plan,r.time,c.rule,c.w,c.k,c.omit.join(' '),c.fp,c.fn,m.alerts,m.TP,m.FP,m.FN,m.TN,
        m.precision??'NA',m.recall??'NA',m.f1??'NA',m.cost,r.memo||r.forecast||'',dataset===train?r.number:'',dataset===train?r.edited||'':'']);
    }
    db.runs.forEach(r=>append(r,train));
    if(db.transfer)append(db.transfer,transfer);
    return rows;
  }
  function report(){
    const c=picked(), m=evaluate(train,c), n=db.notes;
    const para=v=>'<p>'+esc(v||'Пока не заполнено')+'</p>';
    const sources=sourcesRows().map(r=>r.map(esc));
    const graph=researchData.widths.map(w=>{
      const a=evaluate(train,{...c,w});
      return '<div>'+w+' с <meter min="0" max="24" value="'+a.alerts+'"></meter> '+a.alerts+' тревог</div>';
    }).join('');
    const findings=(m,dataset)=>'<h3>'+dataset+' · ошибки и строки журнала</h3>'+
      (m.rows.filter(r=>r.verdict[0]==='F').map(evidence).join('')||'<p>Ошибок нет.</p>');
    return '<!doctype html><html lang="ru"><meta charset="utf-8"><title>07★ · Протокол исследования</title>'+
      '<style>body{max-width:980px;margin:5% auto;padding:0 20px;font:16px/1.6 sans-serif;color:#142f45}h2{border-top:1px solid #aac;padding-top:20px;color:#076959}pre,p,td{white-space:pre-wrap;overflow-wrap:anywhere}pre{padding:10px;background:#edf3f7}table{width:100%;border-collapse:collapse;font-size:13px}th,td{border:1px solid #ccc;padding:6px;text-align:left}th{background:#eef4f7}meter{width:60%}tr,pre{break-inside:avoid}h2,h3{break-after:avoid}.table7{overflow:auto}@media print{body{margin:0;padding:0;font-size:11pt}table{font-size:9pt}.table7{overflow:visible}}</style>'+
      '<h1>07★ · Исследование правил SSH</h1>'+para(stamp()+' · '+$('checklist').textContent)+
      '<h2>Постановка и прогнозы</h2>'+db.plans.map((p,i)=>'<h3>№'+(i+1)+' · '+esc(p.time)+'</h3>'+table(['Поле','Запись'],planKeys.map((k,j)=>[['Вопрос','Изменяем','Сохраняем','Прогноз'][j],esc(p[k])]))).join('')+
      (db.locked?'':'<h3>Черновик</h3>'+planKeys.map(k=>para(n[k])).join(''))+
      '<h2>Источники</h2>'+table(sources[0],sources.slice(1))+para(n.sources)+
      '<h2>Ход эксперимента на SSH32</h2><p>24 эпизода E09–E32. Единица оценки — эпизод. Метка означает необходимость проверки.</p>'+
      table(['№ · прогноз','Условия','TP / FP / FN / TN','Заметка'],db.runs.map(r=>{
        const x=evaluate(train,r.c);
        return [r.number+' · №'+r.plan,configText(r.c),[x.TP,x.FP,x.FN,x.TN].join(' / '),esc(r.memo)];
      }))+para(n.sensitivity)+para(n.lost)+'<h2>Сверка с автором</h2>'+para(configText(c))+
      table(['Метрика','Автор','Мой вариант','Разность'],compareRows())+para(n.compare)+
      '<h3>Очередь при изменении окна</h3>'+graph+'<pre>'+cmd(c)+'</pre>'+findings(m,'SSH32')+
      '<h2>Перенос</h2>'+(db.transfer?para(db.transfer.forecast)+table(statsHead,[stats('SSH32',m),stats('SSH16',evaluate(transfer,c))])+
        '<pre>'+cmd(c,true)+'</pre>'+findings(evaluate(transfer,c),'SSH16'):'Проверка ещё не проводилась.')+para(n.reflection)+
      '<h2>Стоимость в текущем сценарии</h2>'+para(configText(db.config)+' · лимит '+db.limit)+table(['Правило','Тревоги','FP','FN','Потери','В лимите'],lossRows())+
      '<h2>Вывод</h2>'+para(n.conclusion)+'<h2>Рекомендации</h2>'+para(n.recommendations)+'</html>';
  }
  function download(kind){
    const files={
      json:['notebook.json','application/json',()=>JSON.stringify(db,null,2)],
      sources:['sources.csv','text/csv',()=>csv(sourcesRows())],
      experiments:['experiments.csv','text/csv',()=>csv(experimentRows())],
      comparison:['comparison.csv','text/csv',()=>csv([['Набор','Условия','Показатель','Автор','Вы','Разность'],...compareRows().map(r=>['SSH32',configText(picked()),...r])])],
      conclusion:['conclusion.txt','text/plain',()=>db.notes.conclusion],
      recommendations:['recommendations.txt','text/plain',()=>db.notes.recommendations],
      html:['research.html','text/html',report]
    };
    const [name,mime,get]=files[kind],value=get();
    if(!value?.trim()){$('export-note').textContent='Сначала заполните соответствующее поле в шаге 9.';return;}
    const link=document.createElement('a');
    link.download=name;link.href=URL.createObjectURL(new Blob([value],{type:mime+';charset=utf-8'}));
    section.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
    $('export-note').textContent='Запрошено скачивание '+name+'. Проверьте папку загрузок.';
  }
  all('[data-save]').forEach(b=>b.onclick=()=>download(b.dataset.save));
  all('.copy').forEach(b=>b.onclick=async()=>{
    const el=b.parentElement.querySelector('code');
    try{await navigator.clipboard.writeText(el.textContent);b.textContent='Скопировано';}
    catch{
      const range=document.createRange();range.selectNodeContents(el);
      const selection=getSelection();selection.removeAllRanges();selection.addRange(range);
      b.textContent='Нажмите Ctrl+C';
    }
    setTimeout(()=>b.textContent='Скопировать',2000);
  });
  restore();
  if(root===document){
    const anchor=()=>{if(location.hash==='#answer')section.querySelector('#answer')?.setAttribute('open','');};
    const nav=()=>{
      let current=0;
      all('section').forEach((el,i)=>{if(el.getBoundingClientRect().top<=100)current=i;});
      all('nav a').forEach((a,i)=>i===current?a.setAttribute('aria-current','step'):a.removeAttribute('aria-current'));
    };
    addEventListener('hashchange',anchor);addEventListener('scroll',nav,{passive:true});anchor();nav();
  }
}
