/* 厂商格局页 */
(function () {
  const W = window.MFG_WIKI, SYS = window.MFG_SYSTEMS.systems;
  S.nav('vendors');
  const vendors = W.vendors, cats = W.categories, catName = {}; cats.forEach(c => catName[c.code] = c.name);
  let camp = '', cat = '';
  const vcat = document.getElementById('vcat');
  cats.forEach(c => vcat.insertAdjacentHTML('beforeend', `<option value="${c.code}">${c.code} ${S.esc(c.name)}</option>`));
  S.qsa('#vcamp .chip').forEach(ch => ch.addEventListener('click', () => { camp = ch.dataset.c; S.qsa('#vcamp .chip').forEach(x => x.classList.toggle('on', x === ch)); render(); }));
  document.getElementById('vq').addEventListener('input', render);
  vcat.addEventListener('change', () => { cat = vcat.value; render(); });

  function render() {
    const q = document.getElementById('vq').value.trim().toLowerCase();
    const arr = vendors.filter(v => {
      if (camp && v.camp !== camp) return false;
      if (cat && !(v.tracks || []).includes(cat)) return false;
      if (q && !(v.name + ' ' + v.products + ' ' + v.note + ' ' + v.fit + ' ' + (v.tracks || []).map(t => catName[t] || t).join(' ')).toLowerCase().includes(q)) return false;
      return true;
    });
    document.getElementById('vcount').textContent = `显示 ${arr.length} / ${vendors.length} 家`;
    document.getElementById('vgrid').innerHTML = arr.map(v => `<div class="vcard ${v.camp === '国际' ? 'intl' : 'cn'}">
      <div style="display:flex;justify-content:space-between;gap:8px"><h4>${S.esc(v.name)}</h4><span class="tag ${v.camp === '国际' ? 'cyan' : 'amber'}">${S.esc(v.camp)} · ${S.esc(v.country)}</span></div>
      <div class="prod">${S.esc(v.products)}</div>
      <div class="note">${S.esc(v.note)}</div>
      <div class="tracks">${(v.tracks || []).map(t => `<a class="tag" href="index.html#cat=${t}" title="${S.esc(catName[t] || '')}">${t} ${S.esc((catName[t] || '').slice(0, 6))}</a>`).join('')}</div>
      <div class="fit"><b>适合谁：</b>${S.esc(v.fit)}</div>
    </div>`).join('') || '<div class="empty" style="grid-column:1/-1">没有匹配的厂商</div>';
  }
  render();

  /* 聚合：每个大类下国际/国产厂商出现频次 */
  document.getElementById('land').innerHTML = cats.map(c => {
    const intl = {}, cn = {};
    SYS.filter(s => s.category === c.code).forEach(s => {
      (s.vendors_intl || []).forEach(v => intl[v] = (intl[v] || 0) + 1);
      (s.vendors_cn || []).forEach(v => cn[v] = (cn[v] || 0) + 1);
    });
    const top = (o, n) => Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, n);
    return `<div class="catv">
      <b><span class="mono" style="color:var(--amber2)">${c.code}</span> ${S.esc(c.name)} <span class="tag">${c.count} 个系统</span></b>
      <div class="who">${top(intl, 10).map(([v, n]) => `<span title="覆盖 ${n} 个系统">${S.esc(v)}</span>`).join('') || '<span class="dim">—</span>'}</div>
      <div class="who">${top(cn, 10).map(([v, n]) => `<span class="cn" title="覆盖 ${n} 个系统">${S.esc(v)}</span>`).join('') || '<span class="dim">—</span>'}</div>
    </div>`;
  }).join('');
})();