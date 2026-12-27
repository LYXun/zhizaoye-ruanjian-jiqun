/* 词典页：术语 / 指标 / 对象 / 标准 / 集成模式 */
(function () {
  const W = window.MFG_WIKI, SYS = window.MFG_SYSTEMS.systems, byId = {}; SYS.forEach(s => byId[s.id] = s);
  const IDX = window.MFG_SEARCH_INDEX || { meta: {}, docs: [], index: {} };
  S.nav('glossary');
  const TABS = { glossary: '术语词典', kpis: '指标 KPI', objects: '数据对象', standards: '标准合规', patterns: '集成模式', search: '全文检索' };
  const TYPE_LABEL = { term: '术语', kpi: '指标', object: '数据对象', standard: '标准', pattern: '集成模式' };
  let curTab = 'glossary', curItem = null, curCat = '';

  function items() { return W[curTab] || []; }
  function title(it) {
    if (curTab === 'glossary') return it.term;
    if (curTab === 'kpis') return it.name;
    if (curTab === 'objects') return it.name;
    if (curTab === 'standards') return it.code;
    return it.id + ' ' + it.name;
  }
  function subTitle(it) {
    if (curTab === 'glossary') return it.en || it.id;
    if (curTab === 'kpis') return it.en || it.id;
    if (curTab === 'objects') return it.en || it.kind || '';
    if (curTab === 'standards') return it.name || '';
    return it.scenario || '';
  }
  function summary(it) {
    if (curTab === 'glossary') return it.def;
    if (curTab === 'kpis') return it.formula;
    if (curTab === 'objects') return it.def;
    if (curTab === 'standards') return it.what;
    return it.scenario;
  }
  function catOf(it) {
    if (curTab === 'objects') return it.kind; if (curTab === 'standards') return it.region; if (curTab === 'patterns') return '模式'; return it.cat;
  }

  function renderCats() {
    const host = document.getElementById('gcats');
    if (curTab === 'search') {
      const types = [['', '全部 ' + (IDX.docs || []).length], ['term', '术语'], ['kpi', '指标'], ['object', '数据对象'], ['standard', '标准'], ['pattern', '集成模式']];
      host.innerHTML = types.map(([code, label]) => `<span class="chip ${curCat === code ? 'on' : ''}" data-c="${code}">${label}</span>`).join('');
      S.qsa('#gcats .chip').forEach(ch => ch.addEventListener('click', () => { curCat = ch.dataset.c; curItem = null; renderCats(); renderList(); }));
      return;
    }
    const cats = Array.from(new Set(items().map(catOf)));
    host.innerHTML = `<span class="chip ${curCat === '' ? 'on' : ''}" data-c="">全部</span>` + cats.map(c => `<span class="chip ${curCat === c ? 'on' : ''}" data-c="${S.esc(c)}">${S.esc(c)}</span>`).join('');
    S.qsa('#gcats .chip').forEach(ch => ch.addEventListener('click', () => { curCat = ch.dataset.c; curItem = null; renderCats(); renderList(); }));
  }

  /* ---- v1.1：倒排索引全文检索 ---- */
  function queryTokens(q) {
    const out = new Set();
    (q.match(/[a-z0-9]+/gi) || []).forEach(w => out.add(w.toLowerCase()));
    (q.match(/[\u3400-\u4dbf\u4e00-\u9fff]+/g) || []).forEach(run => {
      if (run.length === 1) out.add(run);
      else for (let i = 0; i < run.length - 1; i++) out.add(run.slice(i, i + 2));
    });
    return out;
  }
  function queryPieces(q) {
    const out = new Set();
    (q.match(/[a-z0-9]+/gi) || []).forEach(w => out.add(w));
    (q.match(/[\u3400-\u4dbf\u4e00-\u9fff]+/g) || []).forEach(run => {
      out.add(run);
      for (let i = 0; i < run.length - 1; i++) out.add(run.slice(i, i + 2));
    });
    return Array.from(out).filter(Boolean).sort((a, b) => b.length - a.length);
  }
  function queryIndex(q) {
    const docs = IDX.docs || [], index = IDX.index || {};
    if (!q) return docs.map((d, i) => Object.assign({}, d, { _i: i, _score: 0 }));
    const scores = new Map();
    queryTokens(q).forEach(tok => {
      const pl = index[tok]; if (!pl) return;
      const idf = Math.log(1 + docs.length / (1 + pl.length));
      pl.forEach(pair => scores.set(pair[0], (scores.get(pair[0]) || 0) + pair[1] * idf));
    });
    const full = q.toLowerCase();
    return Array.from(scores.entries()).map(([i, score]) => {
      const d = docs[i];
      const bonus = (d.title.toLowerCase().includes(full) ? 20 : 0) + (d.snippet.toLowerCase().includes(full) ? 5 : 0);
      return Object.assign({}, d, { _i: i, _score: score + bonus });
    }).sort((a, b) => b._score - a._score || a._i - b._i);
  }
  function hl(text, pieces) {
    const s = String(text || '');
    if (!pieces.length) return S.esc(s);
    const rx = new RegExp('(' + pieces.map(p => p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'gi');
    let out = '', last = 0, m;
    while ((m = rx.exec(s)) !== null) {
      out += S.esc(s.slice(last, m.index)) + '<mark class="hit">' + S.esc(m[0]) + '</mark>';
      last = m.index + m[0].length;
      if (!m[0].length) rx.lastIndex++;
    }
    return out + S.esc(s.slice(last));
  }
  function jumpToHit(hit) {
    switchTab(hit.tab, true);
    document.getElementById('gq').value = '';
    renderCats(); renderList(hit.key);
    history.replaceState(null, '', '#' + hit.k + '=' + encodeURIComponent(hit.key));
  }

  function renderList(focusId) {
    const q = document.getElementById('gq').value.trim().toLowerCase();
    if (curTab === 'search') {
      const hits = queryIndex(q).filter(h => !curCat || h.t === curCat);
      const total = (IDX.docs || []).length;
      document.getElementById('gcount').textContent = q ? `${hits.length} / ${total} 条命中（倒排索引）` : `全部 ${hits.length} / ${total} 条 · 输入关键词跨类检索`;
      const pieces = queryPieces(q);
      document.getElementById('glist').innerHTML = hits.map(it => `<div class="item" data-k="${S.esc(keyOf(it))}">
        <div class="sr-meta">${S.esc(TYPE_LABEL[it.t] || it.t)}${it.sub ? ' · ' + S.esc(it.sub) : ''}</div>
        <h4>${hl(it.title, pieces)}</h4>
        <p>${hl(it.snippet || it.sub, pieces)}</p></div>`).join('') || '<div class="empty" style="grid-column:1/-1">没有匹配词条，换个关键词试试</div>';
      S.qsa('#glist .item').forEach(el => el.addEventListener('click', () => { const it = hits.find(x => keyOf(x) === el.dataset.k); if (it) jumpToHit(it); }));
      return;
    }
    const arr = items().filter(it => {
      if (curCat && catOf(it) !== curCat) return false;
      if (q) { const hay = Object.values(it).map(v => Array.isArray(v) ? v.join(' ') : String(v)).join(' ').toLowerCase(); if (!hay.includes(q)) return false; }
      return true;
    });
    document.getElementById('gcount').textContent = `${arr.length} / ${items().length} 条`;
    document.getElementById('glist').innerHTML = arr.map(it => `<div class="item ${curItem && keyOf(it) === keyOf(curItem) ? 'on' : ''}" data-k="${S.esc(keyOf(it))}">
      <h4>${S.esc(title(it))}<span>${S.esc(it.id || it.code || '')}${it.cat ? ' · ' + S.esc(it.cat) : ''}${it.unit ? ' · 单位 ' + S.esc(it.unit) : ''}</span></h4>
      <p>${S.esc(summary(it))}</p></div>`).join('') || '<div class="empty" style="grid-column:1/-1">没有匹配条目</div>';
    S.qsa('#glist .item').forEach(el => el.addEventListener('click', () => { const it = arr.find(x => keyOf(x) === el.dataset.k); if (it) select(it); }));
    if (focusId) { const it = arr.find(x => keyOf(x) === focusId); if (it) select(it, true); }
  }
  function keyOf(it) {
    if (curTab === 'search') return it.tab + ':' + it.key;
    return curTab === 'glossary' ? it.term : curTab === 'standards' ? it.code : curTab === 'patterns' ? it.id : it.name;
  }

  function sysChips(ids) {
    return (ids || []).map(id => `<a class="chip" href="index.html#sys=${id}">${id} ${S.esc((byId[id] && byId[id].abbr) || '')}</a>`).join('') || '<span class="dim">—</span>';
  }
  function select(it, noScroll) {
    curItem = it;
    const host = document.getElementById('gdetail'); const t = curTab;
    const ul = (arr) => `<ul class="clean">${(arr || []).map(x => `<li>${S.esc(x)}</li>`).join('')}</ul>`;
    let h = '';
    if (t === 'glossary') {
      h = `<div class="small mono dim">${it.id} · ${S.esc(it.cat || '')}</div><h3>${S.esc(it.term)}</h3><div class="small dim">${S.esc(it.en || '')}</div>
        <div class="def">${S.esc(it.def)}</div>${it.analogy ? `<div class="ana"><b>大白话：</b>${S.esc(it.analogy)}</div>` : ''}
        <h3 class="sub">相关系统</h3><div class="chips">${sysChips(it.related)}</div>`;
    } else if (t === 'kpis') {
      h = `<div class="small mono dim">${it.id} · ${S.esc(it.cat || '')} · ${it.direction === 'down' ? '越低越好 ↓' : '越高越好 ↑'}</div><h3>${S.esc(it.name)}</h3><div class="small dim">${S.esc(it.en || '')}</div>
        <div class="formula">${S.esc(it.formula || '')}</div>
        <h3 class="sub">计算口径</h3><div class="def">${S.esc(it.caliber || '')}</div>
        <div class="callout red"><b>常见算错：</b>${S.esc(it.pitfall || '')}</div>
        <h3 class="sub">用它衡量的系统</h3><div class="chips">${sysChips(it.systems)}</div>`;
    } else if (t === 'objects') {
      h = `<div class="small mono dim">${it.id} · ${S.esc(it.kind || '')} · 单位 ${S.esc(it.unit || '')}</div><h3>${S.esc(it.name)}</h3><div class="small dim">${S.esc(it.en || '')}</div>
        <div class="def">${S.esc(it.def || it.desc || '')}</div>
        <h3 class="sub">主责系统</h3><div class="chips">${it.owner ? `<a class="chip" href="index.html#sys=${it.owner}">${it.owner} ${S.esc(it.owner_name || '')}</a>` : '<span class="dim">—</span>'}</div>
        <h3 class="sub">关键字段</h3><div class="chips">${(it.fields || []).map(f => `<span class="tag">${S.esc(typeof f === 'string' ? f : f.name || JSON.stringify(f))}</span>`).join(' ')}</div>
        <div class="callout red" style="margin-top:10px"><b>易错点：</b>${S.esc(it.pitfall || '')}</div>
        <h3 class="sub">读写它的系统</h3><div class="chips">${sysChips(it.systems)}</div>`;
    } else if (t === 'standards') {
      h = `<div class="small mono dim">${it.id || ''} · ${S.esc(it.org || '')} · ${S.esc(it.region || '')} · ${S.esc(it.level || '')}</div><h3>${S.esc(it.code)}</h3><div class="small dim">${S.esc(it.name || '')}</div>
        <h3 class="sub">这是什么</h3><div class="def">${S.esc(it.what || '')}</div>
        <div class="callout"><b>为什么和你的系统有关：</b>${S.esc(it.why || '')}</div>
        <h3 class="sub">相关系统</h3><div class="chips">${sysChips(it.systems)}</div>`;
    } else {
      h = `<div class="small mono dim">${it.id}</div><h3>${S.esc(it.name)}</h3>
        <div class="def">${S.esc(it.scenario || '')}</div>
        <h3 class="sub">怎么接（数据流）</h3><div class="def">${S.esc(it.how || '')}</div>
        <h3 class="sub">设计要点</h3>${ul(it.keys)}
        <div class="callout red"><b>踩坑：</b>${ul(it.pitfalls)}</div>
        <h3 class="sub">涉及系统</h3><div class="chips">${sysChips(it.systems)}</div>`;
    }
    host.innerHTML = h;
    S.qsa('#glist .item').forEach(el => el.classList.toggle('on', el.dataset.k === keyOf(it)));
    if (!noScroll) host.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function switchTab(t, keepQuery) {
    curTab = t; curItem = null; curCat = '';
    if (!keepQuery || t !== 'search') document.getElementById('gq').value = '';
    S.qsa('#gtabs .btn').forEach(b => b.classList.toggle('on', b.dataset.t === t));
    document.getElementById('gdetail').innerHTML = '<div class="empty">点左侧任意条目查看详情</div>';
    renderCats(); renderList();
  }
  S.qsa('#gtabs .btn').forEach(b => b.addEventListener('click', () => { switchTab(b.dataset.t); history.replaceState(null, '', location.pathname + '#tab=' + b.dataset.t); }));
  document.getElementById('gq').addEventListener('input', () => renderList());

  /* 深链 */
  const hp = S.hashParams();
  const mapKey = { kpi: 'kpis', std: 'standards', obj: 'objects', term: 'glossary', pat: 'patterns', tab: null };
  if (hp.q) { switchTab('search'); document.getElementById('gq').value = hp.q; renderList(); }
  else if (hp.tab && TABS[hp.tab]) { switchTab(hp.tab); }
  else {
    const k = Object.keys(hp).find(x => mapKey[x]);
    if (k) { switchTab(mapKey[k]); curCat = ''; renderCats(); renderList(decodeURIComponent(hp[k])); if (!curItem) renderList(); }
    else switchTab('glossary');
  }
})();