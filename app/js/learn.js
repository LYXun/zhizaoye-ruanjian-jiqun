/* 30 天学习路线 + 岗位地图 */
(function () {
  const W = window.MFG_WIKI, SYS = window.MFG_SYSTEMS.systems, byId = {}; SYS.forEach(s => byId[s.id] = s);
  S.nav('learn');
  const KEY = 'mfg_atlas_learn_v1';
  let done = {};
  try { done = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { done = {}; }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(done)); } catch (e) { } };
  let weekFilter = 0;

  function pct() {
    const d = W.roadmap.filter(r => (r.tasks || []).length && r.tasks.every((t, i) => done[r.day + ':' + i])).length;
    return d;
  }
  function refreshHead() {
    const d = pct();
    const p = Math.round(d / W.roadmap.length * 100);
    document.getElementById('pct').textContent = p + '%';
    document.getElementById('gbar').style.width = p + '%';
    document.getElementById('ptext').textContent = `已完成 ${d} / ${W.roadmap.length} 天 · 勾选任务自动保存到本机浏览器`;
  }
  document.getElementById('weekbar').innerHTML = W.weeks.map(w => `<div class="w"><b>第 ${w.week} 周</b>${S.esc(w.theme)}<div class="dim small" style="margin-top:3px">${S.esc(w.desc)}</div></div>`).join('');
  document.getElementById('weekfilter').innerHTML = `<span class="chip on" data-w="0">全部 30 天</span>` + W.weeks.map(w => `<span class="chip" data-w="${w.week}">第 ${w.week} 周 · ${S.esc(w.theme)}</span>`).join('');
  S.qsa('#weekfilter .chip').forEach(ch => ch.addEventListener('click', () => { weekFilter = +ch.dataset.w; S.qsa('#weekfilter .chip').forEach(x => x.classList.toggle('on', x === ch)); renderDays(); }));

  function dayDone(r) { return (r.tasks || []).length && r.tasks.every((t, i) => done[r.day + ':' + i]); }
  function renderDays() {
    const arr = W.roadmap.filter(r => !weekFilter || r.week === weekFilter);
    document.getElementById('days').innerHTML = arr.map(r => `<div class="day ${dayDone(r) ? 'done' : ''}" id="day-${r.day}">
      <div class="h"><span class="num">DAY ${String(r.day).padStart(2, '0')}</span><h4>${S.esc(r.title)}</h4><span class="kind">${S.esc(r.kind || '')}</span><span class="tag gray">第 ${r.week} 周</span></div>
      <div class="goal">${S.esc(r.goal)}</div>
      <div>${(r.tasks || []).map((t, i) => `<label class="task ${done[r.day + ':' + i] ? 'done' : ''}"><input type="checkbox" data-day="${r.day}" data-i="${i}" ${done[r.day + ':' + i] ? 'checked' : ''}><span>${S.esc(t)}</span></label>`).join('')}</div>
      <div class="out">📦 产出：${S.esc(r.output || '')}</div>
      <div class="sysrefs">${(r.systems || []).map(id => byId[id] ? `<a class="chip" href="index.html#sys=${id}">${id} ${S.esc(byId[id].abbr)}</a>` : '').join('')}</div>
    </div>`).join('');
    S.qsa('#days input[type=checkbox]').forEach(cb => cb.addEventListener('change', () => {
      const k = cb.dataset.day + ':' + cb.dataset.i;
      if (cb.checked) done[k] = 1; else delete done[k];
      save(); refreshHead(); renderDays();
    }));
    refreshHead();
  }
  document.getElementById('resetLearn').addEventListener('click', () => { if (confirm('确定清空全部 30 天勾选进度吗？')) { done = {}; save(); renderDays(); } });

  /* 角色 */
  document.getElementById('roles').innerHTML = W.roles.map(r => `<div class="rolecard">
    <h4>${S.esc(r.name)} <span class="tag amber">建议先看第 ${S.esc(r.days)} 天</span></h4>
    <div class="concern">「${S.esc(r.concern)}」</div>
    <div class="small dim">必懂系统（${(r.must || []).length}）</div>
    <div class="chips" style="margin:4px 0">${(r.must || []).map(id => byId[id] ? `<a class="chip" href="index.html#sys=${id}">${id} ${S.esc(byId[id].name)}</a>` : '').join('')}</div>
    <div class="small dim">盯住的指标</div>
    <div class="chips" style="margin:4px 0">${(r.kpis || []).map(k => `<a class="chip" href="glossary.html#kpi=${encodeURIComponent(k)}">${S.esc(k)}</a>`).join('')}</div>
    <div class="advice"><b>一句忠告：</b>${S.esc(r.advice)}</div>
  </div>`).join('');

  const panes = { plan: 'pane-plan', roles: 'pane-roles' };
  S.qsa('#ltabs .btn').forEach(b => b.addEventListener('click', () => {
    S.qsa('#ltabs .btn').forEach(x => x.classList.toggle('on', x === b));
    Object.keys(panes).forEach(k => document.getElementById(panes[k]).style.display = k === b.dataset.t ? '' : 'none');
  }));
  renderDays();
})();