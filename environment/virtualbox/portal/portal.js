(() => {
  'use strict';
  const $ = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const home = $('#home');
  const workspace = $('#workspace');
  const reading = $('#reading');
  const cards = all('.tile', home);
  const complete = $('.complete');
  const help = $('#help-box');
  const homeTitle = document.title;
  const number = n => String(n).padStart(2, '0');
  const valid = n => Number.isInteger(n) && n > 0 && n <= cards.length;
  const storageKey = 'linuxanalysiscti.virtualbox.v1';
  const done = new Set();
  const bonusKey = 'linuxanalysiscti.virtualbox.research.progress.v1';
  let bonus = {done: false, step: 0};
  let last = null;
  let lab = 0;
  let steps = [];
  let links = [];

  function storageWarning() {
    $('#storage-note').textContent = 'Отметки доступны только до закрытия страницы.';
  }
  function readProgress() {
    let saved;
    try {
      const state = JSON.parse(localStorage.getItem(bonusKey));
      bonus = {done: state?.done === true,
        step: Number.isInteger(state?.step) && state.step >= 1 && state.step <= 10 ? state.step : 0};
    } catch { storageWarning(); }
    try { saved = JSON.parse(localStorage.getItem(storageKey) || '{}') || {}; }
    catch { storageWarning(); return; }
    done.clear();
    if (Array.isArray(saved.done)) saved.done.filter(valid).forEach(n => done.add(n));
    const mark = saved.last;
    if (mark && valid(mark.lab) && Number.isInteger(mark.step) && mark.step >= 0 && mark.step <= 8) {
      last = mark;
    } else last = null;
  }
  readProgress();
  addEventListener('storage', event => {
    if (![storageKey, bonusKey, null].includes(event.key)) return;
    readProgress();
    if (lab) updateButton();
    else updateHome();
  });
  function save() {
    if (lab === 7) {
      try { localStorage.setItem(bonusKey, JSON.stringify(bonus)); }
      catch { storageWarning(); }
      return;
    }
    try {
      localStorage.setItem(storageKey, JSON.stringify({done: Array.from(done), last}));
    } catch { storageWarning(); }
  }
  function updateHome() {
    $('#bonus-state').textContent = bonus.done ? '★ Исследование выполнено' :
      bonus.step ? 'Продолжить · шаг ' + bonus.step + ' из 10' : 'Начать исследование';
    $('#bonus').href = '#lab07' + (bonus.step && !bonus.done ? '/step' + bonus.step : '');
    const resume = last && !done.has(last.lab);
    const first = cards.findIndex((_, i) => !done.has(i + 1)) + 1;
    const target = resume ? last.lab : first || 1;
    const start = $('.start');
    start.href = '#lab' + number(target) + (resume && last.step ? '/step' + last.step : '');
    $('span', start).textContent = resume ? 'Продолжить работу ' + number(target)
      : !first ? 'Повторить курс' : done.size ? 'Начать работу ' + number(target) : 'Начать практикум';
    $('.hint').textContent = resume && last.step ? 'Шаг ' + last.step + ' из 8' : '6 работ · 48 шагов';
    $('#meter-text strong').textContent = done.size + ' из ' + cards.length;
    all('#meter i').forEach((el, i) => el.classList.toggle('done', i < done.size));
    cards.forEach((card, i) => {
      $('.tag', card)?.remove();
      const finished = done.has(i + 1);
      if (!finished && !(resume && last.lab === i + 1)) return;
      const tag = document.createElement('span');
      tag.className = finished ? 'tag' : 'tag current';
      if (finished) tag.append($('svg', complete).cloneNode(true));
      tag.append(finished ? 'Выполнена' : 'В работе');
      $('.num', card).before(tag);
    });
  }
  function updateButton() {
    const finished = lab === 7 ? bonus.done : done.has(lab);
    complete.setAttribute('aria-pressed', String(finished));
    $('span', complete).textContent = finished ? 'Выполнена' : 'Отметить выполненной';
    complete.title = finished ? 'Снять отметку о выполнении' : 'Отметить работу выполненной';
  }
  complete.onclick = () => {
    if (lab === 7) bonus.done = !bonus.done;
    else if (done.has(lab)) done.delete(lab);
    else done.add(lab);
    updateButton();
    save();
  };
  $('.help').onclick = () => help.showModal();
  help.addEventListener('click', event => {
    if (event.target !== help) return;
    const box = help.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right ||
        event.clientY < box.top || event.clientY > box.bottom) help.close();
  });

  async function copyCommand(button) {
    const code = $('code', button.closest('.cmd'));
    const text = code.textContent.trimEnd();
    let copied = false;
    try {
      await navigator.clipboard.writeText(text);
      copied = true;
    } catch {
      const field = document.createElement('textarea');
      field.value = text;
      field.style.cssText = 'position:fixed;left:-200vw;top:0';
      document.body.append(field);
      field.select();
      try { copied = document.execCommand('copy'); } catch {}
      field.remove();
      button.focus({preventScroll: true});
    }
    if (!copied) {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
    }
    button.textContent = copied ? 'Скопировано' : 'Нажмите Ctrl+C';
    setTimeout(() => { button.textContent = 'Скопировать'; }, 2200);
  }

  function wireLesson() {
    if (lab === 7) mountResearch(reading);
    if (lab === 6) mountInvestigation(reading);
    steps = all('section[id^=step]', reading);
    links = all('nav a', reading);
    all('a[href^="#"]', reading).forEach(a => {
      const anchor = a.getAttribute('href').slice(1);
      a.href = '#lab' + number(lab) + '/' + anchor;
      a.addEventListener('click', event => {
        if (a.hash === location.hash && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
          event.preventDefault();
          goTo(anchor);
        }
      });
    });
    all('a[href^="https:"]', reading).forEach(a => {
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
    });
    mountViewer(reading);
    if (lab === 7) return;
    all('.copy', reading).forEach(b => { b.onclick = () => copyCommand(b); });
    $('.print', reading).onclick = () => window.print();
  }

  function track() {
    // При уходе с урока прокрутка к новому якорю может опередить hashchange.
    if (!lab || !location.hash.startsWith('#lab' + number(lab))) return;
    let step = 0;
    steps.forEach((section, i) => {
      if (section.getBoundingClientRect().top <= 148) step = i + 1;
    });
    if (scrollY + innerHeight >= document.documentElement.scrollHeight - 1) step = steps.length;
    const position = lab === 7 ? bonus.step : last?.lab === lab ? last.step : -1;
    if (position === step && $('nav [aria-current]', reading)) return;
    links.forEach((link, i) => {
      if (i === Math.max(0, step - 1)) link.setAttribute('aria-current', 'step');
      else link.removeAttribute('aria-current');
    });
    if (lab === 7) bonus.step = step;
    else last = {lab, step};
    save();
  }
  function goTo(anchor) {
    if (anchor === 'answer') $('#answer', reading).open = true;
    if (anchor && anchor !== 'top') $('#' + anchor, reading).scrollIntoView();
    else window.scrollTo(0, 0);
    track();
  }
  function neighbor(selector, n, label) {
    const link = $(selector);
    link.hidden = !valid(n);
    if (!link.hidden) {
      link.href = '#lab' + number(n);
      link.title = label + ' · ' + $('h3', cards[n - 1]).textContent;
      link.setAttribute('aria-label', link.title);
    }
  }
  function route() {
    const match = /^#lab0([1-7])(?:\/(step(?:[1-9]|10)|answer|top))?$/.exec(location.hash);
    const n = match ? Number(match[1]) : 0;
    if (n < 7 && ['step9', 'step10'].includes(match?.[2])) match[2] = 'top';
    if (help.open) help.close();
    $('#iv-drawer[open]', reading)?.close();
    $('#viewer[open]', reading)?.close();
    home.hidden = Boolean(n);
    workspace.hidden = !n;
    document.documentElement.classList.toggle('in-lab', Boolean(n));
    if (!n) {
      lab = 0;
      steps = links = [];
      reading.replaceChildren();
      document.title = homeTitle;
      updateHome();
      window.scrollTo(0, 0);
      return;
    }
    if (lab !== n) {
      lab = n;
      const title = n === 7 ? '07 ★ · Исследовательский практикум' :
        number(n) + ' / ' + number(cards.length) + ' · ' + $('h3', cards[n - 1]).textContent;
      document.title = title + ' · LinuxAnalysisCTI';
      $('.current-title').textContent = title;
      neighbor('.prev', n - 1, 'Предыдущая работа');
      neighbor('.next', n + 1, 'Следующая работа');
      updateButton();
      reading.replaceChildren($('#lesson-' + number(n)).content.cloneNode(true));
      wireLesson();
    }
    goTo(match[2]);
  }
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  addEventListener('hashchange', route);
  addEventListener('scroll', track, {passive: true});
  addEventListener('resize', track);
  route();
})();
