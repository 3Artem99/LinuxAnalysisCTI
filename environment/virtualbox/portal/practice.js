// Учебные примеры работают и в отдельной методичке, и в сменяемых разделах портала.
(() => {
  'use strict';

  document.addEventListener('click', event => {
    const button = event.target.closest('.inspect [data-field]');
    if (!button) return;
    const block = button.closest('.inspect');
    for (const token of block.querySelectorAll('[data-field]')) {
      token.setAttribute('aria-pressed', String(token === button));
    }
    for (const note of block.querySelectorAll('[data-explain]')) {
      note.hidden = note.dataset.explain !== button.dataset.field;
    }
  });

  function preview(panel) {
    const tag = panel.querySelector('[data-filter="tag"]').value;
    const level = panel.querySelector('[data-filter="level"]').value;
    const since = panel.querySelector('[data-filter="since"]').value;
    const lines = panel.querySelectorAll('[data-priority]');
    let count = 0;
    for (const row of lines) {
      // Все отметки тренажёра относятся к одной дате и записаны как ЧЧ:ММ:СС.
      const keep = (!tag || row.dataset.tag === tag) &&
        (!since || row.dataset.time >= since) &&
        (level === '' || (level === '4..4' ? row.dataset.priority === '4' :
          Number(row.dataset.priority) <= Number(level)));
      row.hidden = !keep;
      if (keep) count++;
    }
    panel.querySelector('output').textContent = 'Показано ' + count + ' из ' + lines.length;
    panel.querySelector('[data-empty]').hidden = count !== 0;
    panel.querySelector('[data-query]').textContent = 'journalctl -b' +
      (tag ? ' -t ' + tag : '') + (level ? ' -p ' + level : '') +
      (since ? ' --since "' + since + '"' : '') + ' --no-pager';
  }

  // В таблице остаются видны и отобранные, и пропущенные строки.
  function compare(panel) {
    const choice = Array.from(panel.querySelectorAll('select'), s => s.value);
    const rows = Array.from(panel.querySelectorAll('tr[data-row]'));
    const [mode, limit] = choice;
    const matches = [];
    for (const row of rows) {
      const d = row.dataset;
      let hit;
      switch (panel.dataset.exercise) {
        case 'ssh':
          hit = (mode === 'all' || d.port === mode) && d.result === 'failed';
          break;
        case 'sources': {
          const a = d.a === '1', b = d.b === '1' && limit === 'late';
          hit = {a, b, either: a || b, both: a && b}[mode];
          break;
        }
        case 'http':
          hit = mode === 'all' || d.code === mode || (mode === 'rest' && d.code !== '404');
          break;
        case 'audit':
          hit = mode === 'all' || d[mode] === limit;
          break;
      }
      if (hit) matches.push(row);
      row.toggleAttribute('data-hit', Boolean(hit));
      row.lastElementChild.textContent = hit ? 'Да' : '—';
    }
    let result;
    const ids = matches.map(r => r.dataset.row).join(', ') || 'нет';
    switch (panel.dataset.exercise) {
      case 'ssh':
        result = 'Отказов в группе — ' + matches.length + '. При пороге ' + limit +
          (matches.length >= Number(limit) ? ' нужна проверка.' : ' порог не достигнут.') +
          ' Номера строк — ' + ids + '.';
        break;
      case 'sources':
        if (limit === 'early' && (mode === 'b' || mode === 'both')) {
          result = 'Нет данных. Для этого отбора нужна выгрузка B. Она поступит в 09:10. Повторите отбор в 09:15.';
          break;
        }
        result = 'Адресов в выборке — ' + matches.length + '. Номера строк — ' + ids + '.' +
          (limit === 'early' ? ' Источник B на этот момент ещё недоступен. Его вклад неизвестен.' : ' Доступны обе выгрузки.');
        break;
      case 'http': {
        const sum = (list, key) => list.reduce((n, r) => n + Number(r.dataset[key]), 0);
        const marked = sum(matches, 'marked'), other = sum(matches, 'other');
        result = 'Запросов на проверку — ' + (marked + other) + '. С меткой — ' + marked +
          ', без метки — ' + other + '. Пропущено с меткой — ' + (sum(rows, 'marked') - marked) + '.';
        break;
      }
      case 'audit':
        result = 'Подходящих строк — ' + matches.length + ' из ' + rows.length + '. Номера — ' + ids + '.';
        break;
    }
    panel.querySelector('output').textContent = result;
  }

  document.addEventListener('change', event => {
    const panel = event.target.closest('.journal-demo');
    if (panel) preview(panel);
    const example = event.target.closest('[data-exercise]');
    if (example) compare(example);
  });
  document.addEventListener('click', event => {
    const clear = event.target.closest('[data-reset-exercise]');
    if (clear) {
      const example = clear.closest('[data-exercise]');
      for (const field of example.querySelectorAll('select')) field.selectedIndex = 0;
      compare(example);
      return;
    }
    const reset = event.target.closest('[data-reset-journal]');
    if (!reset) return;
    const panel = reset.closest('.journal-demo');
    for (const field of panel.querySelectorAll('[data-filter]')) field.selectedIndex = 0;
    preview(panel);
  });
})();
