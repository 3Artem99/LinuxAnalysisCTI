// Состояние учебного расследования существует отдельно от отметок о прохождении курса.
const mountInvestigation = (() => {
  'use strict';
  const key = 'linuxanalysiscti.ait.inc20220124.v1';
  const sources = {
    Apache: 'apache2/intranet.smith.russellmitchell.com-access.log.2',
    Auth: 'auth.log', Audit: 'audit/audit.log'
  };
  // Выдержки из intranet-server.zip. Соседние строки помечены отдельно.
  const cards = [
    {"line":"8529","time":"03:59:48","src":"Apache","what":"GET · HTTP 200","ip":"172.19.131.174","raw":"172.19.131.174 … [24/Jan/2022:03:59:48 +0000] \"GET … HTTP/1.1\" 200 506902","detail":"Адрес клиента стоит в начале. Число после 200 обозначает размер тела ответа в байтах. Сеанс Linux и PID обработчика здесь не указаны."},
    {"line":"8530","time":"04:37:25","src":"Apache","what":"GET · HTTP 200","ip":"172.19.131.174","raw":"172.19.131.174 … [24/Jan/2022:04:37:25 +0000] \"GET … HTTP/1.1\" 200 506741","detail":"Конец файла доступа. Статус описывает результат HTTP-запроса. Для связи с программой на сервере нужен идентификатор запроса у обработчика."},
    {"line":"145","time":"04:37:40","src":"Auth","what":"su · www-data → jhall","pid":"27950","acct":"jhall","tty":"pts/1","raw":"Jan 24 04:37:40 intranet-server su[27950]: Successful su for jhall by www-data","detail":"После for указана цель, после by — инициатор. Терминал взят из соседней строки 146 для того же PID. В самой 145 его нет. Год и UTC восстановлены по Audit."},
    {"line":"1863","time":"04:37:40.627","src":"Audit","what":"USER_START · jhall","pid":"27950","acct":"jhall","tty":"pts/1","raw":"type=USER_START msg=audit(1642999060.627:2229): pid=27950 uid=33 … acct=\"jhall\" exe=\"/bin/su\" … terminal=/dev/pts/1 res=success","detail":"2229 — номер события Audit. PID связывает сообщение с программой su. Указаны цель, терминал и успешное открытие сеанса."},
    {"line":"149","time":"04:37:58","src":"Auth","what":"sudo · jhall","acct":"jhall","tty":"pts/1","raw":"Jan 24 04:37:58 intranet-server sudo:    jhall : TTY=pts/1 …","detail":"В этом фрагменте есть пользователь и терминал. PID не указан. Нельзя перенести сюда PID более позднего вызова только по имени программы."},
    {"line":"150","time":"04:38:06","src":"Auth","what":"sudo · jhall","acct":"jhall","tty":"pts/1","raw":"Jan 24 04:38:06 intranet-server sudo:    jhall : TTY=pts/1 …","detail":"Сравните секунду с USER_CMD. Отсутствие PID в этом сообщении ограничивает уверенность в сопоставлении."},
    {"line":"1864","time":"04:38:06.239","src":"Audit","what":"USER_CMD · pts/1","pid":"27966","tty":"pts/1","raw":"type=USER_CMD msg=audit(1642999086.239:2230): pid=27966 uid=1002 … terminal=pts/1 res=success","detail":"Путь /usr/bin/sudo указан в соседней строке 1865 с PID 27966. В 1864 нет имени jhall. Для связи UID и имени нужна таблица учётных записей этого узла."}
  ];
  const byLine = Object.fromEntries(cards.map(c => [c.line, c]));
  const initial = ['150', '8529', '1863', '149', '8530', '1864', '145'];
  const levels = ['Высокая', 'Средняя', 'Низкая', 'Не установлена'];
  const columns = ['observation','link_key','confidence','alternative','missing_evidence'];
  const labels = ['Факт', 'Общее поле', 'Уверенность', 'Альтернатива', 'Чего не хватает'];
  const when = c => '2022-01-24T' + c.time + 'Z';
  const ms = c => Date.parse(when(c));
  // Любая доля секунды совместима с целой секундой auth.log.
  const sameSecond = (a,b) => a.time.slice(0,8) === b.time.slice(0,8);
  const title = c => c.src + ' · ' + c.line;
  const pairId = (a,b) => [a,b].sort().join('-');
  const fields = {pid:'PID',tty:'Терминал',acct:'Учётная запись',ip:'IP'};
  const keys = Object.keys(fields);
  const frame = {
    early: 'Первое предположение и способ его проверить',
    inventory: 'Границы файлов и основание для UTC',
    web: 'Два HTTP-запроса и адрес клиента',
    su: 'Смена пользователя и опорные строки',
    sudo: 'Процессы и использование sudo',
    prior: 'Моё решение перед сверкой',
    after: 'Что изменила разметка',
    free: 'Другие наблюдения'
  };
  const report = {
    summary: 'Решение для дежурного', facts: 'Факты и границы времени',
    links: 'Связи и степень уверенности', alternative: 'Другое объяснение',
    limits: 'Ограничения и разметка', next: 'Дальнейшая проверка',
    advice: 'Рекомендации и проверка результата'
  };
  const prompts = {
    summary:'Какое событие вы проверите первым и почему?',
    facts:'Узел, исходные строки, год и UTC, два интервала. Где заканчивается файл доступа?',
    links:'Какие поля совпали? Что относится к одному процессу и где только предполагается связь?',
    alternative:'Как те же записи могли появиться при другом развитии событий?',
    limits:'Что изменилось после сверки с AIT? Что по-прежнему неизвестно?',
    next:'Назовите два источника, нужные поля и ожидаемые результаты при разных версиях.',
    advice:'Предложите меру для узла и способ убедиться, что после неё доказательств стало больше.'
  };
  const versions = ['Веб-запрос привёл к переходу', 'Проводились согласованные работы',
    'Использован ранее открытый сеанс', 'Запрос и смена пользователя независимы'];
  const verdicts = ['Есть основания', 'Есть противоречие', 'Остаётся открытой'];
  const sections = ['Записал исходную версию', 'Проверил границы файлов', 'Разобрал адрес и HTTP',
    'Подтвердил переход', 'Сопоставил процессы', 'Проверил хронологию',
    'Пересмотрел версии', 'Сохранил вывод и таблицу'];
  const text = value => typeof value === 'string' ? value.slice(0, 5000) : '';
  const pick = (items, value, fallback = '') => items.includes(value) ? value : fallback;
  const isOrder = xs => Array.isArray(xs) && xs.length === initial.length &&
    initial.every(x => xs.includes(x));
  function read(data = {}) {
    const s = {order:isOrder(data.order) ? data.order.slice() : initial.slice(),
      current:pick(initial,data.current,'145'), a:pick(initial,data.a,'145'), b:pick(initial,data.b,'1863'),
      highlight:pick(keys,data.highlight), pairs:{}, notes:{}, rows:{}, review:[], checks:[],
      labels:data.labels === true, first:text(data.first)};
    if (s.a === s.b) s.b = initial.find(v => v !== s.a);
    for (const k of [...Object.keys(frame), ...Object.keys(report)]) s.notes[k] = text(data.notes?.[k]);
    s.checks = sections.map((_,i) => data.checks?.[i] === true);
    s.review = versions.map((_,i) => ({
      before:pick(verdicts,data.review?.[i]?.before), after:pick(verdicts,data.review?.[i]?.after),
      proof:text(data.review?.[i]?.proof)
    }));
    for (const i of initial) {
      s.rows[i] = columns.map((_,j) => j === 2 ? pick(levels,data.rows?.[i]?.[j]) :
        text(data.rows?.[i]?.[j]).replace(/[\r\n]+/g,' ').slice(0,360));
      for (const j of initial) {
        const id = pairId(i,j), entry = data.pairs?.[id];
        if (i !== j && entry) s.pairs[id] = {level:pick(levels,entry.level), reason:text(entry.reason)};
      }
    }
    return s;
  }
  function elapsed(a,b) {
    if (sameSecond(a,b)) return 'Обе отметки в пределах одной секунды. Более точный порядок неизвестен.';
    const diff = Math.abs(ms(a)-ms(b)), seconds = diff/1000;
    const value = Number.isInteger(seconds) ? String(seconds) : seconds.toFixed(3).replace('.',',');
    return value + ' с' + (seconds >= 60 ? ' · ' + Math.floor(seconds/60) + ' мин ' +
      (seconds%60).toFixed(diff%1000 ? 3 : 0).replace('.',',') + ' с' : '') +
      (a.src !== b.src && diff%1000 ? '. Это разность отметок. Один журнал показывает только целые секунды.' : '');
  }

  function reviewPair(a,b,level) {
    const web = [a,b].filter(c=>c.src==='Apache').length;
    const has = line => a.line === line || b.line === line;
    const certain = level === levels[0];
    if (web === 2) return 'Общий адрес и код 200 видны в обеих строках. Они не идентифицируют пользователя или один сеанс. Сопоставьте идентификаторы запросов и сеанса приложения.';
    if (web) return (certain ? 'Для высокой уверенности нужен ещё один переход между источниками. ' : '') +
      'Промежуток во времени сужает поиск. Где указан PID обработчика именно этого запроса? Затем понадобится цепочка запуска процессов на том же узле.';
    if (a.pid && a.pid === b.pid) return (certain ? 'Высокая оценка обоснована для самого открытия сеанса. ' : 'Проверьте, достаточно ли вы учли совпадения. ') +
      'В 145 и 1863 совпадают PID, цель и секунда. Программу подтверждает /bin/su, а терминал для 145 уточняет строка 146. Разрешение на переход выясняют отдельно.';
    if (has('150') && has('1864')) return 'Секунда и терминал согласуются. Путь к sudo взят из 1865 с PID 27966. В 150 нет PID, поэтому проверьте идентификатор сеанса и происхождение процесса.';
    if (has('149') && has('150')) return 'Одна учётная запись и один TTY встречаются дважды. Два сообщения с интервалом 8 секунд не устанавливают общий PID или одинаковую команду.';
    return (certain ? 'Проверьте, доказано ли продолжение сеанса. ' : '') +
      'Терминал совпадает. Восстановите цепочку PID и PPID с учётом времени запуска. Процессы могли иметь общего предка или относиться к разным действиям.';
  }

  let memory;
  return function mount(root) {
    const page = root.querySelector('.case06');
    if (!page || page.dataset.mounted) return;
    page.dataset.mounted = 'yes';
    const $ = sel => page.querySelector(sel);
    const all = sel => Array.from(page.querySelectorAll(sel));
    const make = (tag, cls, value) => {
      const e = document.createElement(tag);
      if (cls) e.className = cls;
      if (value !== undefined) e.textContent = value;
      return e;
    };
    function button(label, fn, cls = 'iv-btn') {
      const el = make('button',cls,label);
      el.type='button';
      el.addEventListener('click',fn);
      return el;
    }
    function select(options, current, onChange, hint) {
      const el = make('select');
      el.autocomplete='off';
      if (hint) el.add(new Option(hint,''));
      options.forEach(item => el.add(Array.isArray(item) ? new Option(item[1],item[0]) : new Option(item,item)));
      el.value = current;
      el.onchange = () => onChange(el.value);
      return el;
    }
    function label(name, control) {
      const l = make('label','iv-label');
      l.append(make('span','',name),control);
      return l;
    }
    function area(value, prompt, onInput, lines=3) {
      const el=make('textarea');
      el.rows=lines;
      el.maxLength=5000;
      el.value=value;
      el.placeholder=prompt;
      el.oninput=()=>onInput(el.value);
      return el;
    }
    function status(node,message,bad=false) {
      node.textContent=message;
      node.classList.toggle('iv-warn', bad);
    }
    let s, writable = true;
    try {
      s = memory || read(JSON.parse(localStorage.getItem(key) || '{}'));
    } catch { s = memory || read(); writable = false; }
    function save() {
      memory=s;
      try {
        if(writable) localStorage.setItem(key,JSON.stringify(s));
      } catch { writable=false; }
      sync();
    }
    function sync() {
      const progress=s.checks.filter(Boolean).length + ' из 8';
      for(const counter of all('[data-iv-progress]')) counter.textContent=progress;
      for(const el of all('[data-iv-status]')) status(el, writable ?
        'Записи сохраняются в этом браузере. Для переноса скачайте копию.' :
        'Хранилище недоступно. Записи останутся в этой вкладке до перезагрузки. Скачайте копию.',!writable);
      all('[data-iv-check]').forEach(el => {el.checked=s.checks[Number(el.dataset.ivCheck)];});
      const completed = initial.filter(i => s.rows[i].every(v => v.trim())).length;
      $('[data-iv-count]').textContent = 'Заполнено карточек — ' + completed + ' из 7';
      const done = Object.keys(report).filter(k=>s.notes[k].trim()).length;
      $('[data-iv-written]').textContent='Разделов с ответом — ' + done + ' из 7';
    }
    function note(k, rows=3) {
      const field = area(s.notes[k],prompts[k]||'Запишите наблюдение, источник и номер строки…',value=>{
        s.notes[k]=value;
        for(const other of all('[data-iv-field="'+k+'"]')) if(other!==field) other.value=value;
        save();
      },rows);
      field.dataset.ivField=k;
      return label(frame[k]||report[k],field);
    }
    function check(i) {
      const wrap = make('label','iv-check');
      const el = make('input');
      el.type='checkbox';
      el.dataset.ivCheck=i;
      el.checked=s.checks[i];
      el.onchange=()=>{s.checks[i]=el.checked;save();};
      wrap.append(el,sections[i]);
      return wrap;
    }
    function hypotheses() {
      for (const el of all('[data-iv-versions]')) {
        el.replaceChildren();
        const after = el.dataset.ivVersions==='after';
        versions.forEach((v,i)=>{
          const line=make('div','iv-version');
          const item=s.review[i];
          const choice=select(verdicts,after ? item.after : item.before,val=>{
            item[after ? 'after' : 'before']=val;
            for(const prev of all('[data-iv-v="'+i+'"]')) prev.textContent='До сверки · '+(item.before||'нет оценки');
            save();
          },'Ваша оценка');
          choice.disabled = !after && s.labels;
          line.append(label('H'+(i+1)+' · '+v,choice));
          if(after) {
            const prev=make('small','','До сверки · '+(item.before||'нет оценки'));
            prev.dataset.ivV=i;
            line.append(prev,label('Опора или возражение',area(item.proof,'Номер строки и предел вывода',value=>{item.proof=value;save();},2)));
          }
          el.append(line);
        });
      }
    }

    const tape=$('[data-iv-tape]'), orderNote=$('[data-iv-order]'), csvNote=$('[data-iv-csv-note]');
    function mistake() {
      const i = s.order.findIndex((line,j) => j>0 && byLine[line].time.slice(0,8) <
        byLine[s.order[j-1]].time.slice(0,8));
      return i < 0 ? '' : 'Сравните строки '+s.order[i-1]+' и '+s.order[i]+
        '. Более ранняя секунда оказалась ниже. Переместите карточку стрелкой вверх.';
    }
    function move(line, dir) {
      const index=s.order.indexOf(line), target=index+dir;
      if (target<0 || target>=s.order.length) return;
      s.order.splice(index,1);
      s.order.splice(target,0,line);
      save();
      status(orderNote,'Строка '+line+' теперь на месте '+(target+1)+' из 7.');
      status(csvNote,'');
      renderTape();
      const row=tape.children[target];
      const focus=row.querySelector(dir>0?'[data-dir="1"]':'[data-dir="-1"]');
      (focus.disabled ? row.querySelector('[data-dir]:not(:disabled)') : focus).focus({preventScroll:true});
    }
    const cardNote=$('[data-iv-card]');
    function showCard(jump=false) {
      const c=byLine[s.current];
      cardNote.replaceChildren();
      const top=make('div','iv-tools');
      const list=select(s.order.map(i=>[i,title(byLine[i])]),s.current,line=>{
        s.current=line; save(); renderTape(); showCard();
        cardNote.querySelector('select').focus({preventScroll:true});
      });
      top.append(label('Карточка для CSV',list), make('strong','iv-time',when(c)));
      const path=make('code','iv-path',sources[c.src]+' · '+c.line);
      const note=make('p','iv-detail',c.detail);
      const raw=make('pre','iv-raw',c.raw);
      const form=make('div','iv-grid');
      columns.forEach((name,j)=>{
        const store=value=>{
          s.rows[c.line][j]=value;
          save();
          updateFill(c.line);
          status(csvNote,'');
        };
        let input;
        if(j===2) input=select(levels,s.rows[c.line][j],store,'Степень связи с переходом');
        else {
          input=make('input');
          input.type='text';
          input.maxLength=360;
          input.placeholder=['Что именно видно?','Поле и значение','','Другая версия','Конкретное поле или документ'][j];
          input.value=s.rows[c.line][j];
          input.oninput=()=>store(input.value);
        }
        input.dataset.ivColumn=name;
        form.append(label('DEFGH'[j]+' · '+labels[j],input));
      });
      const tools=make('div','iv-tools');
      const index=s.order.indexOf(c.line);
      const go=dir=> {
        s.current=s.order[index+dir]; save(); renderTape(); showCard();
        cardNote.querySelector('[data-iv-column]').focus({preventScroll:true});
      };
      const back=button('← Назад',()=>go(-1)), next=button('Далее →',()=>go(1));
      back.disabled=index===0; next.disabled=index===6;
      tools.append(back,make('span','iv-sub','Карточка '+(index+1)+' из 7'),next);
      cardNote.append(top,path,raw,note,form,tools);
      if(jump) {cardNote.focus({preventScroll:true});cardNote.scrollIntoView({block:'nearest'});}
    }
    function updateFill(line) {
      const mark=tape.querySelector('[data-iv-fill="'+line+'"]');
      const n=s.rows[line].filter(v=>v.trim()).length;
      mark.textContent=n===5?'✓':n+'/5';
      mark.title='Заполнено полей — '+n+' из 5';
    }
    function renderTape() {
      tape.replaceChildren();
      const target=byLine[s.current][s.highlight];
      for(const [index,line] of s.order.entries()) {
        const c=byLine[line];
        const item=make('li','iv-event');
        item.dataset.ivLine=line;
        item.dataset.src=c.src;
        if(s.highlight && target && c[s.highlight]===target) item.classList.add('iv-match');
        const open=button('',()=>{
          s.current=line;save();renderTape();showCard(true);
        },'iv-open');
        open.setAttribute('aria-pressed',String(line===s.current));
        const stamp=make('span','iv-time',c.time);
        const facts=make('span','iv-facts');
        facts.append(make('strong','',title(c)),make('span','',c.what));
        const badge=make('span','iv-value',s.highlight ? (c[s.highlight]||'—') : c.pid?'PID '+c.pid:c.tty||'HTTP');
        const mark=make('span','iv-fill');
        mark.dataset.ivFill=line;
        open.append(stamp,facts,badge,mark);
        const actions=make('div','iv-arrows');
        for(const dir of [-1,1]) {
          const arrow=button(dir===1?'↓':'↑',()=>{move(line,dir);showCard();});
          arrow.dataset.dir=dir;
          arrow.title=title(c)+(dir===1?' ниже':' выше');
          arrow.setAttribute('aria-label',arrow.title);
          arrow.disabled=index+dir<0 || index+dir>=initial.length;
          actions.append(arrow);
        }
        item.append(open,actions);tape.append(item);
        updateFill(line);
      }
      const n=target ? cards.filter(c=>c[s.highlight]===target).length : 0;
      const label=s.highlight ? target ? 'Строка '+s.current+' · '+fields[s.highlight]+' '+target+
        '. Совпадений вместе с выбранной строкой — '+n+'.' :
        'У строки '+s.current+' это поле неизвестно. Два прочерка не означают совпадения.' :
        'Выбрана строка '+s.current+'. Откройте любую запись, чтобы увидеть поля под лентой.';
      status($('[data-iv-highlight-note]'),label);
    }
    function renderPairs() {
      const list=$('[data-iv-pairs]');
      list.replaceChildren();
      for (const [id,p] of Object.entries(s.pairs)) {
        if (!p.level && !p.reason.trim()) continue;
        const [i,j]=id.split('-');
        const buttonForPair=button(i+' ↔ '+j+' · '+(p.level||'Черновик'),()=>{
          s.a=i; s.b=j; save(); compare();
          $('[data-side=a]').focus();
        });
        buttonForPair.setAttribute('aria-pressed',String(id===pairId(s.a,s.b)));
        list.append(buttonForPair);
      }
      list.hidden=!list.childElementCount;
    }
    function compare() {
      const box=$('[data-iv-compare]');
      box.replaceChildren();
      const choices=make('div','iv-grid');
      for(const k of ['a','b']) {
        const menu=select(s.order.map(i=>[i,title(byLine[i])+' · '+byLine[i].time]),s[k],v=>{
          const other=k==='a'?'b':'a';
          if(v===s[other]) s[other]=s[k];
          s[k]=v;
          save();compare();
          box.querySelector('[data-side="'+k+'"]').focus({preventScroll:true});
        });
        menu.dataset.side=k;
        choices.append(label(k==='a'?'Запись А':'Запись Б',menu));
      }
      const a=byLine[s.a], b=byLine[s.b], id=pairId(s.a,s.b);
      const entry=s.pairs[id] || {level:'',reason:''};
      const shared=keys.filter(k=>a[k]&&a[k]===b[k]).map(k=>fields[k]+' '+a[k]);
      const summary=make('div','iv-delta');
      summary.append(make('strong','',elapsed(a,b)),
        make('div','',a.what+' ↔ '+b.what),
        make('div','',shared.length ? 'Общие поля · '+shared.join(' · ') :
        'Среди IP, PID, учётной записи и TTY общих известных значений нет.'));
      if (shared.includes('Терминал pts/1') && (s.a==='145'||s.b==='145'))
        summary.append(make('small','','Для 145 добавлен терминал из строки 146.'));
      const feedback=make('div','iv-feedback');
      feedback.setAttribute('role','status');
      const explain=()=>{feedback.textContent=entry.level ? reviewPair(a,b,entry.level) :
        'Оцените связь, чтобы увидеть подсказку наставника.';};
      const choose=select(levels,entry.level,value=>{
        entry.level=value;s.pairs[id]=entry;save();explain();renderPairs();
      },'Выберите оценку');
      choose.dataset.ivConfidence='';
      const reasoning=area(entry.reason,'Какие поля совпали? Что ещё нужно выяснить?',value=>{
        const changed=Boolean(entry.reason.trim())!==Boolean(value.trim());
        entry.reason=value;s.pairs[id]=entry;save();
        if(changed) renderPairs();
      },2);
      explain();
      box.append(choices,summary,label('Уверенность в связи этой пары',choose),
        label('Почему вы так решили',reasoning),feedback);
      renderPairs();
    }
    function download(name,data,type='text/plain') {
      const url=URL.createObjectURL(new Blob([data],{type:type+';charset=utf-8'}));
      const link=make('a');
      link.href=url;link.download=name;
      document.body.append(link);link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
    }
    function csv() {
      const problem=mistake();
      if(problem){status(csvNote,problem,true);return;}
      const rows=[['time_utc','source_file','line',...columns]];
      for(const i of s.order) {
        const c=byLine[i], data=s.rows[i].map(v=>v.trim());
        const j=data.findIndex(v=>!v || /^[=+@-]/.test(v));
        if(j>=0){
          s.current=i;save();renderTape();showCard();
          const msg=title(c)+' · '+labels[j]+'. '+(data[j] ?
            'Начните со слова, чтобы таблица не приняла запись за формулу.' :
            'Заполните поле перед выгрузкой CSV.');
          status(csvNote,msg,true);
          cardNote.querySelectorAll('[data-iv-column]')[j].focus();
          return;
        }
        rows.push([when(c),sources[c.src],i,...data]);
      }
      const quote=x=>/[",\n\r]/.test(x) ? '"'+x.replace(/"/g,'""')+'"' : x;
      download('timeline.csv',rows.map(r=>r.map(quote).join(',')).join('\r\n')+'\r\n','text/csv');
      status(csvNote,'Запрошена загрузка timeline.csv. Проверьте имя и папку файла перед проверкой в терминале.');
    }
    function body(names) {
      return Object.entries(names).map(([k,v])=>v+'\n'+(s.notes[k].trim()||'…')).join('\n\n');
    }
    function notes() {
      const lines=['INC-2022-0124 · Блокнот аналитика',...sections.map((v,i)=>(s.checks[i]?'[x] ':'[ ] ')+v),
        '',body(frame),'','Версии до и после сверки'];
      versions.forEach((v,i)=>{
        const item=s.review[i];
        lines.push('H'+(i+1)+' · '+v,(item.before||'…')+' → '+(item.after||'…'),item.proof||'…');
      });
      if(s.labels) lines.push('','На момент открытия меток',s.first||'Решение не записано');
      lines.push('','Оценки пар');
      for(const [id,p] of Object.entries(s.pairs)) {
        if(p.reason||p.level) lines.push(id.split('-').map(x=>title(byLine[x])).join(' ↔ ')+' · '+
          (p.level||'…')+' · '+(p.reason||'…'));
      }
      lines.push('','Хронология · черновик');
      for(const line of s.order) {
        const c=byLine[line];
        lines.push(when(c)+' · '+title(c),labels.map((v,i)=>v+' — '+(s.rows[line][i]||'…')).join(' / '));
      }
      lines.push('',body(report));
      download('notes-lab06.txt',lines.join('\n')+'\n');
    }

    const drawer=$('#iv-drawer');
    const transfer=$('[data-iv-transfer]');
    function render() {
      all('[data-iv-note]').forEach(node=>node.replaceChildren(note(node.dataset.ivNote)));
      $('[data-iv-list]').replaceChildren(...sections.map((_,i)=>check(i)));
      $('[data-iv-notes]').replaceChildren(...Object.keys(frame).map(k=>note(k,2)));
      $('[data-iv-report]').replaceChildren(...Object.keys(report).map(k=>note(k)));
      all('[data-iv-finish]').forEach((el,i)=>el.replaceChildren(check(i)));
      hypotheses();
      const labelBox=$('[data-iv-labels]');
      labelBox.hidden=!s.labels;
      $('[data-iv-reveal]').hidden=s.labels;
      $('[data-iv-snapshot]').textContent=s.labels ? 'До открытия меток вы записали → '+
        (s.first||'Решение осталось пустым. Укажите это ограничение в заключении.') : '';
      const mode=select([['','Без подсветки'],...Object.entries(fields)],s.highlight,v=>{
        s.highlight=v;save();renderTape();
      });
      mode.dataset.ivMode='';
      $('[data-iv-filter]').replaceChildren(label('Подсветить совпадения',mode));
      renderTape();showCard();compare();sync();
      status(csvNote,'');status(orderNote,'');
    }
    all('[data-iv-open]').forEach(btn=>btn.onclick=()=>{
      if(!drawer.open) drawer.showModal();
      drawer.scrollTop=0;
    });
    $('[data-iv-close]').onclick=()=>drawer.close();
    $('[data-iv-download]').onclick=notes;
    $('[data-iv-backup]').onclick=()=>download('lab06.json',JSON.stringify({format:key,state:s},null,2),'application/json');
    const file=$('[data-iv-file]');
    $('[data-iv-restore]').onclick=()=>file.click();
    $('[data-iv-fresh]').onclick=()=>{
      if(!confirm('Начать расследование заново? Записи и оценки №6 в этом браузере будут очищены. Если хотите их сохранить, нажмите «Отмена» и скачайте копию JSON.'))return;
      s=read();render();save();
      status(transfer,'Открыта новая попытка. Файлы на диске и отметка о прохождении в портале сохранены.');
    };
    file.onchange=async()=>{
      const f=file.files[0];file.value='';
      if(!f)return;
      try{
        if(f.size>2000000) throw Error();
        const data=JSON.parse(await f.text());
        if(data?.format!==key || !isOrder(data.state?.order) || !data.state?.notes || !data.state?.rows)
          throw Error();
        if(!confirm('Заменить записи, хронологию и решения ЛР №6 данными из этой копии?'))return;
        s=read(data.state);render();save();
        status(transfer,'Копия загружена. Проверьте записи в блокноте.');
      }catch{status(transfer,'Копия не распознана. Выберите lab06.json, сохранённый из этой работы.',true);}
    };
    $('[data-iv-check-order]').onclick=()=>{
      const problem=mistake();
      status(orderNote,problem||'Порядок согласуется с точностью журналов. Внутри 04:37:40 и 04:38:06 допустимы обе перестановки.',Boolean(problem));
    };
    $('[data-iv-restart]').onclick=()=>{
      s.order=initial.slice();save();renderTape();showCard();compare();
      status(orderNote,'Восстановлен исходный порядок. Все записи сохранены.');status(csvNote,'');
    };
    $('[data-iv-csv]').onclick=csv;
    $('[data-iv-reveal]').onclick=()=>{
      s.first=s.notes.prior.trim();
      s.labels=true;render();save();
      const heading=$('[data-iv-snapshot]');
      heading.focus({preventScroll:true});heading.scrollIntoView({block:'center'});
    };
    $('[data-iv-conclusion]').onclick=()=>{
      const missing=Object.keys(report).find(k=>!s.notes[k].trim());
      const msg=$('[data-iv-report-note]');
      if(missing){
        status(msg,'Осталось заполнить раздел «'+report[missing]+'». Черновик доступен через блокнот.',true);
        $('[data-iv-field="'+missing+'"]').focus();return;
      }
      download('conclusion.txt','INC-2022-0124 · intranet-server\n\n'+body(report)+'\n');
      status(msg,'Запрошена загрузка conclusion.txt. Проверьте содержимое файла в Mousepad.');
    };
    render();
  };
})();
