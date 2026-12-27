/* 文档中心：三栏阅读器（目录 / 正文 / 本文目录）+ 字号·宽屏·纸感 */
(function () {
  S.nav('docs');
  const DATA = window.MFG_DOCS || { docs: [] };
  const docs = DATA.docs || [];
  let cur = null, curIdx = -1, q = '';
  const listEl = document.getElementById('dlist'), contentEl = document.getElementById('dcontent'),
    metaEl = document.getElementById('dmeta'), tochEl = document.getElementById('dtoch'),
    pagerEl = document.getElementById('dpager'), progEl = document.getElementById('dprog'),
    tocBox = document.getElementById('dtoc');
  let heads = [], ticking = false;

  /* ---------- 阅读偏好 ---------- */
  const PKEY = 'mfg_docs_pref_v1';
  let pref = { size: 15.5, wide: false, paper: false };
  try { Object.assign(pref, JSON.parse(localStorage.getItem(PKEY) || '{}')); } catch (e) {}
  function savePref() { try { localStorage.setItem(PKEY, JSON.stringify(pref)); } catch (e) {} }
  function applyPref() {
    document.body.style.setProperty('--read', pref.size + 'px');
    document.body.classList.toggle('wide', !!pref.wide);
    document.body.classList.toggle('paper', !!pref.paper);
    document.getElementById('dWide').classList.toggle('on', !!pref.wide);
    document.getElementById('dPaper').classList.toggle('on', !!pref.paper);
    document.getElementById('dfDec').disabled = pref.size <= 13;
    document.getElementById('dfInc').disabled = pref.size >= 19;
    savePref();
  }
  document.getElementById('dfDec').onclick = () => { pref.size = Math.max(13, pref.size - 1); applyPref(); };
  document.getElementById('dfInc').onclick = () => { pref.size = Math.min(19, pref.size + 1); applyPref(); };
  document.getElementById('dWide').onclick = () => { pref.wide = !pref.wide; applyPref(); };
  document.getElementById('dPaper').onclick = () => { pref.paper = !pref.paper; applyPref(); };
  applyPref();

  /* ---------- 左侧文档列表 ---------- */
  function renderList() {
    const kw = q.trim().toLowerCase();
    const arr = docs.filter(d => !kw || (d.title + ' ' + d.path + ' ' + (d.group || '')).toLowerCase().includes(kw));
    const groups = {};
    arr.forEach(d => { (groups[d.group || '未分组'] = groups[d.group || '未分组'] || []).push(d); });
    listEl.innerHTML = Object.keys(groups).map(g => `<div class="dgroup"><h5>${S.esc(g)} · ${groups[g].length}</h5>${groups[g].map(d => `<div class="ditem ${cur && cur.id === d.id ? 'on' : ''}" data-id="${S.esc(d.id)}">${S.esc(d.title)}<small>${d.words || 0} 字</small></div>`).join('')}</div>`).join('') || '<div class="dempty" style="padding:24px">没有匹配的文档</div>';
    S.qsa('.ditem', listEl).forEach(el => el.addEventListener('click', () => { const d = docs.find(x => x.id === el.dataset.id); if (d) open(d); }));
  }

  /* ---------- 正文后处理：去重目录、表格包裹、引用框分类 ---------- */
  function enhance() {
    // 1) 去掉 Markdown 里的「本文目录」（改用右侧悬浮目录）
    S.qsa('h2', contentEl).forEach(h => {
      if (h.textContent.includes('本文目录')) {
        let n = h.nextElementSibling;
        h.remove();
        while (n && (n.tagName === 'UL' || n.tagName === 'OL')) { const k = n.nextElementSibling; n.remove(); n = k; }
      }
    });
    // 2) 表格横向滚动容器
    S.qsa('table', contentEl).forEach(t => {
      const w = document.createElement('div'); w.className = 'tblwrap';
      t.parentNode.insertBefore(w, t); w.appendChild(t);
    });
    // 3) 引用框按开头 emoji/关键字自动着色
    S.qsa('blockquote', contentEl).forEach(b => {
      const t = (b.textContent || '').trim();
      let c = 'q-link';
      if (/^(⚠️|⛔|注意|警告|风险|避坑)/.test(t)) c = 'q-warn';
      else if (/^(💡|💬|提示|技巧|建议|窍门)/.test(t)) c = 'q-tip';
      else if (/^(📌|🧭|❓|📖|用法|适用|导读|说明|填写说明)/.test(t)) c = 'q-note';
      b.classList.add(c);
    });
  }

  /* ---------- 右侧本文目录 ---------- */
  function buildToc() {
    heads = S.qsa('h2, h3', contentEl).filter(h => !h.textContent.includes('文档导航'));
    if (!heads.length) { tocBox.style.display = 'none'; return; }
    tocBox.style.display = '';
    tochEl.innerHTML = heads.map((h, i) => {
      if (!h.id) h.id = 'h-' + i;
      return `<a href="#${S.esc(h.id)}" data-i="${i}" class="${h.tagName === 'H3' ? 'lv3' : 'lv2'}">${S.esc(h.textContent.trim())}</a>`;
    }).join('');
    S.qsa('a', tochEl).forEach(a => a.addEventListener('click', e => {
      e.preventDefault();
      const h = heads[+a.dataset.i];
      if (h) { window.scrollTo({ top: h.getBoundingClientRect().top + window.scrollY - 104, behavior: 'smooth' }); }
    }));
    spy();
  }
  function spy() {
    if (!heads.length) return;
    let active = 0;
    const y = window.scrollY + 130;
    for (let i = 0; i < heads.length; i++) { if (heads[i].getBoundingClientRect().top + window.scrollY <= y) active = i; else break; }
    S.qsa('a', tochEl).forEach((a, i) => a.classList.toggle('on', i === active));
    // 让当前项在目录中可见
    const act = tochEl.querySelector('a.on');
    if (act && tocBox.scrollHeight > tocBox.clientHeight) {
      const rt = act.offsetTop, rb = rt + act.offsetHeight;
      if (rt < tocBox.scrollTop + 20 || rb > tocBox.scrollTop + tocBox.clientHeight - 20) tocBox.scrollTop = rt - tocBox.clientHeight / 2;
    }
  }
  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      const doc = document.documentElement;
      const max = doc.scrollHeight - window.innerHeight;
      progEl.style.width = (max > 0 ? Math.min(100, Math.max(0, (window.scrollY / max) * 100)) : 0) + '%';
      spy();
      ticking = false;
    });
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', () => { spy(); onScroll(); });

  /* ---------- 打开一篇文档 ---------- */
  function open(d) {
    cur = d; curIdx = docs.indexOf(d);
    history.replaceState(null, '', '#doc=' + encodeURIComponent(d.id));
    const mins = Math.max(1, Math.round((d.words || 0) / 400));
    metaEl.innerHTML = `<span class="chipm" title="${S.esc(d.path)}">📄 ${S.esc(d.path)}</span><span class="chipm">${d.words || 0} 字</span><span class="chipm">约 ${mins} 分钟</span><span class="chipm">${S.esc(d.group || '')}</span>`;
    contentEl.innerHTML = S.md(d.content || '');
    enhance();
    buildToc();
    renderPager();
    window.scrollTo({ top: 0 });
    onScroll();
    renderList();
    const act = listEl.querySelector('.ditem.on');
    if (act) act.scrollIntoView({ block: 'nearest' });
  }
  function renderPager() {
    const prev = docs[curIdx - 1], next = docs[curIdx + 1];
    pagerEl.innerHTML =
      (prev ? `<a href="#doc=${encodeURIComponent(prev.id)}" data-id="${S.esc(prev.id)}"><small>⬅️ 上一篇</small><b>${S.esc(prev.title)}</b></a>` : '<span></span>') +
      (next ? `<a class="nx" href="#doc=${encodeURIComponent(next.id)}" data-id="${S.esc(next.id)}"><small>下一篇 ➡️</small><b>${S.esc(next.title)}</b></a>` : '<span></span>');
    S.qsa('a', pagerEl).forEach(a => a.addEventListener('click', e => { e.preventDefault(); const d = docs.find(x => x.id === a.dataset.id); if (d) open(d); }));
  }

  document.getElementById('dq').addEventListener('input', e => { q = e.target.value; renderList(); });
  window.addEventListener('hashchange', () => {
    const hp = S.hashParams();
    if (hp.doc) { const d = docs.find(x => x.id === hp.doc); if (d && (!cur || d.id !== cur.id)) open(d); }
  });

  renderList();
  const hp = S.hashParams();
  if (hp.doc) { const d = docs.find(x => x.id === hp.doc); if (d) { open(d); return; } }
  if (docs.length) open(docs[0]); else contentEl.innerHTML = '<div class="dempty">暂无文档：请先运行 scripts/build_docs_index.py 生成 docs-data.js</div>';
})();