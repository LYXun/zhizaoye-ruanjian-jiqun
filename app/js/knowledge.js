/* 知识图谱页：单系统图谱 / 业务链路 / 实体探索 / 层级依赖 */
(function () {
  const SYS = window.MFG_SYSTEMS.systems, W = window.MFG_WIKI, KG = window.MFG_KNOWLEDGE;
  const byId = {}; SYS.forEach(s => byId[s.id] = s);
  const nodeById = {}; KG.nodes.forEach(n => nodeById[n.id] = n);
  S.nav('knowledge');
  (function(){ const a=document.getElementById('kgNodes'), b=document.getElementById('kgRels'), f=document.getElementById('kgFoot');
    if(a) a.textContent=KG.nodes.length; if(b) b.textContent=KG.relations.length;
    if(f) f.textContent='节点 '+KG.nodes.length+' · 关系 '+KG.relations.length+' · 单系统知识包 '+Object.keys(KG.bySystem||{}).length; })();

  const TYPE_COLOR = { category: '#f59e0b', layer: '#a78bfa', system: '#0ea5e9', kpi: '#22c55e', standard: '#38bdf8', object: '#14b8a6', term: '#94a3b8', resource: '#64748b', chain: '#ec4899', pattern: '#fb923c', industry: '#eab308', role: '#60a5fa' };
  const TYPE_NAME = { category: '业务大类', layer: 'ISA-95 层级', system: '系统', kpi: '指标 KPI', standard: '标准', object: '数据对象', term: '术语', resource: '公开资源', chain: '业务链路', pattern: '接入模式', industry: '行业', role: '角色' };
  const REL_NAME = { in_category: '属于大类', in_layer: '所在层级', uses_standard: '遵循标准', measures_kpi: '衡量指标', owns_object: '管理数据对象', references_resource: '参考资源', upstream_of: '上游→下游', includes_system: '链路包含系统', involves_system: '链路涉及系统', requires_system: '模式涉及系统', should_know: '岗位需掌握', related_term: '相关术语' };
  const REL_COLOR = { upstream_of: '#0ea5e9', measures_kpi: '#22c55e', uses_standard: '#38bdf8', owns_object: '#14b8a6', related_term: '#64748b', references_resource: '#475569', includes_system: '#ec4899', involves_system: '#ec4899', requires_system: '#fb923c', should_know: '#60a5fa' };

  /* ---------- 顶部页签 ---------- */
  const panes = { ego: 'pane-ego', chains: 'pane-chains', explore: 'pane-explore', global: 'pane-global' };
  function switchTab(t) {
    S.qsa('#ktabs .btn').forEach(b => b.classList.toggle('on', b.dataset.t === t));
    Object.keys(panes).forEach(k => document.getElementById(panes[k]).style.display = k === t ? '' : 'none');
    if (t === 'ego') { resizeEgo(); drawEgo(); }
  }
  S.qsa('#ktabs .btn').forEach(b => b.addEventListener('click', () => switchTab(b.dataset.t)));

  /* ================= 1. 单系统自我图谱 ================= */
  const dl = document.getElementById('sysList');
  dl.innerHTML = SYS.map(s => `<option value="${s.id} ${S.esc(s.name)} ${S.esc(s.abbr)}">${s.id} · ${S.esc(s.name)}（${S.esc(s.abbr)}）</option>`).join('');
  const canvas = document.getElementById('egoCanvas');
  let curId = null, hitNodes = [], hoverNode = null, animT = 0;

  function resolveSys(q) {
    q = (q || '').trim().toLowerCase(); if (!q) return null;
    const parts = q.split(/\s+/);
    const cand = SYS.filter(s => (s.id + ' ' + s.name + ' ' + s.abbr).toLowerCase().includes(parts[0]));
    let hit = cand.find(s => (s.id + ' ' + s.name + ' ' + s.abbr).toLowerCase().includes(q)) || cand[0];
    if (!hit) { const s2 = SYS.find(s => (s.description || '').toLowerCase().includes(q)); hit = s2; }
    return hit || null;
  }

  function buildEgo(s) {
    const pack = KG.bySystem[s.id] || {};
    const groups = [
      { key: 'up', label: '上游系统', color: '#0ea5e9', items: (pack.upstream || []).map(x => ({ id: x.id, label: x.id + ' ' + (x.abbr || ''), sub: x.name, type: 'system' })) },
      { key: 'down', label: '下游系统', color: '#38bdf8', items: (pack.downstream || []).map(x => ({ id: x.id, label: x.id + ' ' + (x.abbr || ''), sub: x.name, type: 'system' })) },
      { key: 'kpi', label: '指标 KPI', color: TYPE_COLOR.kpi, items: (pack.kpis_info || []).slice(0, 6).map(x => ({ id: 'KPI:' + x.name, label: x.name, sub: x.formula || '', type: 'kpi' })) },
      { key: 'std', label: '标准合规', color: TYPE_COLOR.standard, items: (pack.standards_info || []).slice(0, 6).map(x => ({ id: 'STD:' + x.code, label: x.code, sub: x.name, type: 'standard' })) },
      { key: 'obj', label: '数据对象', color: TYPE_COLOR.object, items: (pack.objects_info || []).slice(0, 6).map(x => ({ id: 'OBJ:' + x.name, label: x.name, sub: x.kind || '', type: 'object' })) },
      { key: 'term', label: '相关术语', color: TYPE_COLOR.term, items: (pack.terms || []).slice(0, 8).map(x => ({ id: 'TERM:' + (x.id || x.term), label: x.term || x.name, sub: '', type: 'term' })) },
      { key: 'chain', label: '业务链路', color: TYPE_COLOR.chain, items: (pack.chains || []).map(x => ({ id: 'CHAIN:' + x.chain_id, label: x.chain_id, sub: x.chain_name, type: 'chain' })) },
      { key: 'pat', label: '接入模式', color: TYPE_COLOR.pattern, items: (pack.patterns || []).map(x => ({ id: 'PAT:' + x.id, label: x.id, sub: x.name, type: 'pattern' })) },
      { key: 'ind', label: '适用行业', color: TYPE_COLOR.industry, items: (pack.industries || []).slice(0, 4).map(x => ({ id: 'IND:' + x.key, label: x.name, sub: '', type: 'industry' })) },
      { key: 'role', label: '相关岗位', color: TYPE_COLOR.role, items: (pack.roles || []).slice(0, 4).map(x => ({ id: 'ROLE:' + x.key, label: x.name, sub: '', type: 'role' })) }
    ].filter(g => g.items.length);
    return groups;
  }

  function resizeEgo() {
    const wrap = canvas.parentElement; const dpr = window.devicePixelRatio || 1;
    const w = Math.max(320, wrap.clientWidth || 800);
    canvas.style.width = w + 'px'; canvas.style.height = '640px';
    canvas.width = w * dpr; canvas.height = 640 * dpr;
    const ctx = canvas.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function drawEgo() {
    const ctx = canvas.getContext('2d'); const w = canvas.clientWidth, h = 640;
    ctx.clearRect(0, 0, w, h);
    hitNodes = [];
    if (!curId) {
      ctx.fillStyle = '#64809f'; ctx.font = '14px "Microsoft YaHei UI",sans-serif'; ctx.textAlign = 'center';
      ctx.fillText('在上方输入系统名或编号，例如：MES、M3-01、APS、批次追溯', w / 2, h / 2);
      return;
    }
    const s = byId[curId]; const groups = buildEgo(s);
    const cx = w / 2, cy = h / 2;
    const R = Math.min(280, h / 2 - 42, w / 2 - 150); // 最大半径：保证标签不出画布
    const scale = 1;
    // 分组角度：按数量分配
    const total = groups.reduce((a, g) => a + g.items.length + 0.6, 0);
    let ang = -Math.PI / 2;
    const placed = [];
    groups.forEach((g, gi) => {
      const span = (g.items.length + 0.6) / total * Math.PI * 2;
      g.items.forEach((it, i) => {
        const a = ang + span * (i + 0.5) / g.items.length;
        const baseRing = (g.key === 'up' || g.key === 'down') ? 0.55 : (['kpi', 'std', 'obj'].includes(g.key) ? 0.80 : 1.0);
        const ring = baseRing * (i % 2 === 0 ? 1.0 : 0.90);
        const r = R * ring * scale;
        const nx = cx + Math.cos(a) * r, ny = cy + Math.sin(a) * r;
        placed.push({ x: nx, y: ny, color: g.color, label: it.label, sub: it.sub, id: it.id, type: it.type, group: g.label, gkey: g.key });
      });
      ang += span;
    });
    // 连线
    placed.forEach(n => {
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(n.x, n.y);
      const isHover = hoverNode === n;
      ctx.strokeStyle = isHover ? n.color : 'rgba(120,170,230,.22)';
      ctx.lineWidth = isHover ? 1.6 : 1; ctx.stroke();
      // 方向箭头
      if (n.gkey === 'up') drawArrow(ctx, n.x, n.y, cx, cy, n.color);
      else if (n.gkey === 'down') drawArrow(ctx, cx, cy, n.x, n.y, n.color);
    });
    // 外圈分组弧线提示
    // 节点
    placed.forEach(n => {
      ctx.beginPath(); ctx.arc(n.x, n.y, n.type === 'system' ? 6.5 : 4.5, 0, Math.PI * 2);
      ctx.fillStyle = n.color; ctx.fill();
      ctx.strokeStyle = 'rgba(7,20,38,.9)'; ctx.lineWidth = 1.5; ctx.stroke();
      // 标签
      ctx.font = (n.type === 'system' ? '600 11px' : '10.5px') + ' "Microsoft YaHei UI",sans-serif';
      ctx.textAlign = n.x >= cx ? 'left' : 'right';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = hoverNode === n ? '#fff' : '#c5d8f0';
      let label = n.label.length > 13 ? n.label.slice(0, 12) + '…' : n.label;
      const off = n.x >= cx ? 9 : -9;
      ctx.fillText(label, n.x + off, n.y);
    });
    // 中心节点
    const cg = ctx.createRadialGradient(cx, cy, 4, cx, cy, 40); cg.addColorStop(0, '#fbbf24'); cg.addColorStop(1, '#b45309');
    ctx.beginPath(); ctx.arc(cx, cy, 30, 0, Math.PI * 2); ctx.fillStyle = cg; ctx.fill();
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.5; ctx.globalAlpha = .35; ctx.stroke(); ctx.globalAlpha = 1;
    ctx.fillStyle = '#0b1f3a'; ctx.font = '700 12px "Microsoft YaHei UI",sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(s.abbr.slice(0, 8), cx, cy - 4);
    ctx.font = '10px "Microsoft YaHei UI",sans-serif'; ctx.fillText(s.id, cx, cy + 10);
    hitNodes = placed.concat([{ x: cx, y: cy, id: s.id, type: 'system', self: true }]);
    // 图例
    document.getElementById('egoLegend').innerHTML = `<b style="color:#fbbf24">中心：${S.esc(s.abbr)}</b>` + groups.map(g => `<span><i style="background:${g.color}"></i>${g.label} ${g.items.length}</span>`).join('') + `<span class="dim">← 上游给数据 · 下游收数据 →</span>`;
  }
  function drawArrow(ctx, x1, y1, x2, y2, color) {
    const a = Math.atan2(y2 - y1, x2 - x1); const t = 10;
    const px = x2 - Math.cos(a) * t, py = y2 - Math.sin(a) * t;
    ctx.beginPath(); ctx.moveTo(px, py);
    ctx.lineTo(px - Math.cos(a - 0.4) * 7, py - Math.sin(a - 0.4) * 7);
    ctx.lineTo(px - Math.cos(a + 0.4) * 7, py - Math.sin(a + 0.4) * 7);
    ctx.closePath(); ctx.fillStyle = color; ctx.fill();
  }

  function egoInfo(s) {
    const pack = KG.bySystem[s.id] || {};
    const list = (arr, fn) => (arr || []).length ? arr.map(fn).join('') : '<span class="dim">—</span>';
    document.getElementById('egoInfo').innerHTML = `
      <div class="small mono dim">${s.id} · ${s.category} ${S.esc(s.category_name)} · ${s.layer}</div>
      <h3 style="margin:2px 0 6px">${S.esc(s.name)} <span class="tag amber">${S.esc(s.abbr)}</span> <span class="tag ${S.prioCls(s.priority)}">${s.priority}</span></h3>
      <p class="small muted">${S.esc(s.description)}</p>
      <div style="display:flex;gap:6px;margin:8px 0;flex-wrap:wrap"><a class="btn sm" href="index.html#sys=${s.id}">在系统全景中打开</a>
        <button class="btn sm" data-export="json">导出 JSON</button><button class="btn sm" data-export="md">导出 Markdown</button></div>
      <h3 class="sub">上下游（${(pack.upstream || []).length} 上 / ${(pack.downstream || []).length} 下）</h3>
      <div class="chips">${(pack.upstream || []).map(x => `<a class="chip" href="#" data-open="${x.id}" title="${S.esc(x.name)}">↑ ${x.id} ${S.esc(x.abbr || '')}</a>`).join('')}
      ${(pack.downstream || []).map(x => `<a class="chip" href="#" data-open="${x.id}" title="${S.esc(x.name)}">↓ ${x.id} ${S.esc(x.abbr || '')}</a>`).join('')}</div>
      <h3 class="sub">业务链路（${(pack.chains || []).length}）</h3>
      <div class="chips">${(pack.chains || []).map(c => `<a class="chip" href="#" data-chain="${c.chain_id}">${c.chain_id} ${S.esc(c.chain_name)} · #${c.step_no}</a>`).join('') || '<span class="dim">—</span>'}</div>
      <h3 class="sub">衡量它的指标（${(pack.kpis_info || []).length}）</h3>
      <ul class="clean small">${list(pack.kpis_info, k => `<li><b>${S.esc(k.name)}</b> <span class="dim mono">${S.esc(k.formula || '')}</span><br><span class="muted">${S.esc(k.pitfall || '')}</span></li>`)}</ul>
      <h3 class="sub">遵循标准（${(pack.standards_info || []).length}）</h3>
      <div class="chips">${(pack.standards_info || []).map(x => `<a class="chip" href="glossary.html#std=${encodeURIComponent(x.code)}">${S.esc(x.code)}</a>`).join('') || '<span class="dim">—</span>'}</div>
      <h3 class="sub">核心数据对象（${(pack.objects_info || []).length}）</h3>
      <div class="chips">${(pack.objects_info || []).map(x => `<a class="chip" href="glossary.html#obj=${encodeURIComponent(x.name)}">${S.esc(x.name)}</a>`).join('') || '<span class="dim">—</span>'}</div>
      <h3 class="sub">接入/集成模式（${(pack.patterns || []).length}）</h3>
      ${(pack.patterns || []).map(p => `<div class="callout small"><b>${p.id} ${S.esc(p.name)}</b><br><span class="muted">${S.esc(p.scenario || '')}</span></div>`).join('') || '<span class="dim small">—</span>'}`;
    S.qsa('#egoInfo [data-export]').forEach(btn => btn.addEventListener('click', () => {
      const fmt = btn.dataset.export;
      if (fmt === 'md') { S.download(s.id + '_knowledge_pack.md', S.packToMarkdown(s.id), 'text/markdown;charset=utf-8'); S.toast('已导出 ' + s.id + ' 知识包 Markdown'); }
      else { S.download(s.id + '_knowledge_pack.json', JSON.stringify(KG.bySystem[s.id] || {}, null, 2), 'application/json;charset=utf-8'); S.toast('已导出 ' + s.id + ' 知识包 JSON'); }
    }));
    S.qsa('#egoInfo [data-open]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); openEgo(a.dataset.open); }));
    S.qsa('#egoInfo [data-chain]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); switchTab('chains'); selectChain(a.dataset.chain); }));
  }
  function openEgo(id) {
    if (!byId[id]) return;
    curId = id;
    document.getElementById('egoSearch').value = id + ' ' + byId[id].name + ' ' + byId[id].abbr;
    history.replaceState(null, '', '#sys=' + id);
    document.getElementById('egoHint').textContent = `${byId[id].id} ${byId[id].name} · 上游 ${(KG.bySystem[id].upstream || []).length} / 下游 ${(KG.bySystem[id].downstream || []).length} / 指标 ${(KG.bySystem[id].kpis_info || []).length} / 标准 ${(KG.bySystem[id].standards_info || []).length}`;
    resizeEgo(); drawEgo(); egoInfo(byId[id]);
  }
  document.getElementById('egoGo').addEventListener('click', () => { const s = resolveSys(document.getElementById('egoSearch').value); if (s) openEgo(s.id); else S.toast('没找到这个系统，试试输入 MES / APS / M3-01'); });
  document.getElementById('egoSearch').addEventListener('keydown', e => { if (e.key === 'Enter') document.getElementById('egoGo').click(); });
  document.getElementById('egoExport').addEventListener('click', () => {
    if (!curId) return S.toast('请先选择一个系统');
    S.download(curId + '_knowledge_pack.json', JSON.stringify(KG.bySystem[curId], null, 2), 'application/json;charset=utf-8');
    S.toast('已导出 ' + curId + ' 知识包 JSON');
  });
  document.getElementById('egoExportMd').addEventListener('click', () => {
    if (!curId) return S.toast('请先选择一个系统');
    const md = S.packToMarkdown(curId);
    if (!md) return S.toast('未找到该系统的知识包');
    S.download(curId + '_knowledge_pack.md', md, 'text/markdown;charset=utf-8');
    S.toast('已导出 ' + curId + ' 知识包 Markdown');
  });
  canvas.addEventListener('mousemove', e => {
    const r = canvas.getBoundingClientRect(); const x = e.clientX - r.left, y = e.clientY - r.top;
    let best = null, bd = 16;
    hitNodes.forEach(n => { const d = Math.hypot(n.x - x, n.y - y); if (d < bd) { bd = d; best = n; } });
    if (best !== hoverNode) { hoverNode = best; canvas.style.cursor = best ? 'pointer' : 'default'; drawEgo(); }
  });
  canvas.addEventListener('click', () => {
    if (!hoverNode) return;
    if (hoverNode.self || hoverNode.type === 'system') { if (byId[hoverNode.id]) openEgo(hoverNode.id); return; }
    // 非系统节点：跳到对应词典/探索
    if (hoverNode.type === 'kpi') location.href = 'glossary.html#kpi=' + encodeURIComponent(hoverNode.label);
    else if (hoverNode.type === 'standard') location.href = 'glossary.html#std=' + encodeURIComponent(hoverNode.label);
    else if (hoverNode.type === 'object') location.href = 'glossary.html#obj=' + encodeURIComponent(hoverNode.label);
    else if (hoverNode.type === 'term') location.href = 'glossary.html#term=' + encodeURIComponent(hoverNode.label);
    else if (hoverNode.type === 'chain') { switchTab('chains'); selectChain(hoverNode.label); }
  });
  window.addEventListener('resize', () => { if (document.getElementById('pane-ego').style.display !== 'none') { resizeEgo(); drawEgo(); } });

  /* ================= 2. 业务链路 ================= */
  const chains = KG.chains || [];
  document.getElementById('chainList').innerHTML = chains.map(c => `<div class="ci" data-id="${c.id}">
    <b>${c.id} ${S.esc(c.name)}</b><span>${S.esc(c.alias || '')} · ${c.steps.length} 步 · ${(c.systems || []).length} 个系统</span></div>`).join('');
  S.qsa('#chainList .ci').forEach(el => el.addEventListener('click', () => selectChain(el.dataset.id)));
  function selectChain(cid) {
    const c = chains.find(x => x.id === cid) || chains[0]; if (!c) return;
    S.qsa('#chainList .ci').forEach(x => x.classList.toggle('on', x.dataset.id === c.id));
    history.replaceState(null, '', '#chain=' + c.id);
    document.getElementById('chainDetail').innerHTML = `
      <div class="panel" style="margin-bottom:12px">
        <div class="small mono dim">${c.id}</div>
        <h3 style="margin:2px 0 4px">${S.esc(c.name)} <span class="tag amber">${S.esc(c.alias || '')}</span></h3>
        <p class="small muted" style="margin:4px 0">${S.esc(c.goal || '')}</p>
        <dl class="kv small">
          <dt>触发事件</dt><dd>${S.esc(c.trigger || '')}</dd>
          <dt>主导部门</dt><dd>${S.esc(c.owner || '')}</dd>
          <dt>要看的结果</dt><dd>${(c.kpis || []).map(k => `<span class="tag green">${S.esc(k)}</span>`).join(' ')}</dd>
          <dt>典型失败模式</dt><dd>${(c.failure_modes || []).map(f => `<div style="color:#fca5a5">· ${S.esc(f)}</div>`).join('')}</dd>
        </dl>
      </div>
      <div>${c.steps.map(st => `<div class="step"><div class="n">${st.n}</div><div class="box">
        <h4>${S.esc(st.title)} <span class="tag cyan">${st.system} ${S.esc(st.system_abbr || '')}</span> <span class="small dim">${S.esc(st.system_name || '')}</span></h4>
        <div class="row"><em>谁来做</em><span>${S.esc(st.role || '')}</span></div>
        <div class="row"><em>做什么</em><span>${S.esc(st.action || '')}</span></div>
        <div class="row"><em>产出</em><span>${S.esc(st.output || '')}</span></div>
        <div class="row pain"><em>常见卡点</em><span>${S.esc(st.pain || '')}</span></div>
        <div class="small"><a href="index.html#sys=${st.system}">在系统全景中打开 ${st.system} →</a></div>
      </div></div>`).join('')}</div>`;
  }

  /* ================= 3. 实体探索 ================= */
  const nodes = KG.nodes;
  const relByNode = {};
  KG.relations.forEach(r => { (relByNode[r.s] = relByNode[r.s] || []).push({ dir: 'out', to: r.t, r: r.r }); (relByNode[r.t] = relByNode[r.t] || []).push({ dir: 'in', to: r.s, r: r.r }); });
  const exTypes = ['all', 'system', 'kpi', 'standard', 'object', 'term', 'pattern', 'chain', 'industry', 'role', 'resource'];
  const typeLabels = Object.assign({}, TYPE_NAME, { all: '全部' });
  let exType = 'all';
  document.getElementById('exTypes').innerHTML = exTypes.map(t => `<span class="chip ${t === 'all' ? 'on' : ''}" data-t="${t}">${typeLabels[t] || t}</span>`).join('');
  S.qsa('#exTypes .chip').forEach(ch => ch.addEventListener('click', () => { exType = ch.dataset.t; S.qsa('#exTypes .chip').forEach(x => x.classList.toggle('on', x === ch)); renderExplore(); }));
  const exSearch = document.getElementById('exSearch');
  exSearch.addEventListener('input', renderExplore);
  function nodeTitle(n) { return n.type === 'system' ? `${n.name}（${n.abbr}）` : n.name; }
  function renderExplore() {
    const q = exSearch.value.trim().toLowerCase();
    const host = document.getElementById('exResults');
    const match = nodes.filter(n => (exType === 'all' || n.type === exType) && (!q || (n.name + ' ' + (n.abbr || '') + ' ' + (n.full || '') + ' ' + (n.id || '')).toLowerCase().includes(q)));
    const arr = match.slice(0, 60);
    host.innerHTML = arr.map(n => `<div class="card" data-nid="${S.esc(n.id)}" style="cursor:pointer">
      <div class="top"><span class="sid">${TYPE_NAME[n.type] || n.type}</span><span class="tag" style="border-color:${TYPE_COLOR[n.type]};color:${TYPE_COLOR[n.type]}">${n.type}</span></div>
      <h4>${S.esc(nodeTitle(n))}</h4>
      <div class="desc">${S.esc(n.tagline || n.sys_id || n.unit || n.kind || n.cat || n.scenario || n.alias || n.url || '')}</div>
      <div class="foot"><span class="tag gray">${(relByNode[n.id] || []).length} 条关系</span></div></div>`).join('') || '<div class="empty" style="grid-column:1/-1">没有匹配的实体</div>';
    if (match.length > 60) host.insertAdjacentHTML('beforeend', `<div class="small dim" style="grid-column:1/-1">共 ${match.length} 条，仅显示前 60 条，请继续输入缩小范围</div>`);
    S.qsa('#exResults [data-nid]').forEach(el => el.addEventListener('click', () => showEntity(el.dataset.nid)));
    if (q && match.length === 1) showEntity(match[0].id);
  }
  function showEntity(id) {
    const n = nodeById[id]; if (!n) return;
    const rels = relByNode[id] || [];
    const groups = {};
    rels.forEach(x => { const k = (x.r === 'upstream_of') ? (x.dir === 'out' ? 'upstream_of_out' : 'upstream_of_in') : x.r; (groups[k] = groups[k] || []).push(x.to); });
    const relLabel = Object.assign({}, REL_NAME, { upstream_of_out: '它的下游（它把数据给谁）', upstream_of_in: '它的上游（谁给它数据）' });
    let detail = '';
    if (n.type === 'system' && byId[n.sys_id]) {
      const s = byId[n.sys_id];
      detail = `<p class="small muted">${S.esc(s.description)}</p><div style="margin:6px 0"><a class="btn sm" href="index.html#sys=${s.id}">打开系统详情</a> <button class="btn sm" id="exToEgo">看它的知识图谱</button></div>`;
    } else if (n.type === 'kpi' || n.type === 'standard' || n.type === 'object') {
      detail = `<div class="small dim">词典详情见 <a href="glossary.html#${n.type === 'kpi' ? 'kpi' : n.type === 'standard' ? 'std' : 'obj'}=${encodeURIComponent(n.name)}">${n.name}</a></div>`;
    }
    const host = document.getElementById('exDetail');
    host.style.display = '';
    host.innerHTML = `<h3 class="sub" style="margin-top:0">${TYPE_NAME[n.type]} · ${S.esc(nodeTitle(n))} <span class="tag gray mono">${S.esc(n.id)}</span></h3>${detail}
      ${Object.keys(groups).map(k => `<div class="relgroup"><h5>${relLabel[k] || REL_NAME[k] || k}（${groups[k].length}）</h5><div class="chips">${groups[k].slice(0, 120).map(t => `<span class="chip" data-nid2="${S.esc(t)}">${S.esc(nodeTitle(nodeById[t] || { name: t, type: 'system' }))}</span>`).join('')}</div></div>`).join('') || '<p class="dim">暂无关系</p>'}`;
    S.qsa('#exDetail [data-nid2]').forEach(el => el.addEventListener('click', () => { const t = nodeById[el.dataset.nid2]; if (t && t.type === 'system') { switchTab('ego'); openEgo(t.sys_id); } else { showEntity(el.dataset.nid2); host.scrollIntoView({ behavior: 'smooth' }); } }));
    const b = document.getElementById('exToEgo'); if (b) b.addEventListener('click', () => { switchTab('ego'); openEgo(byId[n.sys_id].id); });
    host.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
  renderExplore();

  /* ================= 4. 全网层级依赖矩阵 ================= */
  (function () {
    const layers = W.layers.map(l => l.code);
    const sysLayer = {}; SYS.forEach(s => sysLayer[s.id] = s.layer);
    const m = {}; let total = 0;
    KG.relations.forEach(r => {
      if (r.r !== 'upstream_of') return;
      const a = nodeById[r.s], b = nodeById[r.t]; if (!a || !b) return;
      const la = sysLayer[a.sys_id], lb = sysLayer[b.sys_id]; if (!la || !lb) return;
      m[la + '>' + lb] = (m[la + '>' + lb] || 0) + 1; total++;
    });
    let max = 1; Object.values(m).forEach(v => { if (v > max) max = v; });
    const html = `<table class="tbl matrix"><thead><tr><th>上游 ↓ / 下游 →</th>${layers.map(l => `<th>${l}</th>`).join('')}</tr></thead><tbody>` +
      layers.map(la => `<tr><th>${la}</th>` + layers.map(lb => {
        if (la === lb) return `<td class="dim">—</td>`;
        const v = m[la + '>' + lb] || 0; const t = v / max;
        const bg = v ? `background:rgba(14,165,233,${0.08 + t * 0.6});color:#fff` : 'color:#64809f';
        return `<td><div class="heat" style="${bg}" title="${la} → ${lb}：${v} 条依赖">${v || '·'}</div></td>`;
      }).join('') + '</tr>').join('') + '</tbody></table>';
    document.getElementById('matrix').innerHTML = html;
    const relCount = {}; KG.relations.forEach(r => relCount[r.r] = (relCount[r.r] || 0) + 1);
    const nodeCount = {}; nodes.forEach(n => nodeCount[n.type] = (nodeCount[n.type] || 0) + 1);
    document.getElementById('globalStats').innerHTML = `<h3 class="sub" style="margin-top:0">全网统计</h3>
      <div class="small" style="line-height:2">
        <b>节点 ${nodes.length}</b>：${Object.keys(nodeCount).map(k => `${TYPE_NAME[k] || k} ${nodeCount[k]}`).join(' · ')}<br>
        <b>关系 ${KG.relations.length}</b>：${Object.keys(relCount).map(k => `${REL_NAME[k] || k} ${relCount[k]}`).join(' · ')}<br>
        <b>系统间依赖边 ${total}</b>（由各系统 upstream/downstream 双向校验补齐）</div>`;
  })();

  /* ---------- 初始化（深链支持 #sys= / #chain= / #tab=） ---------- */
  const hp = S.hashParams();
  if (hp.chain) { switchTab('chains'); selectChain(hp.chain); }
  else if (hp.sys) { switchTab('ego'); openEgo(hp.sys); }
  else if (hp.tab && panes[hp.tab]) switchTab(hp.tab);
  else { switchTab('ego'); resizeEgo(); drawEgo(); const first = byId['M3-01'] ? 'M3-01' : SYS[0].id; openEgo(first); }
})();