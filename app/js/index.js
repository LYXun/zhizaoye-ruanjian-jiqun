/* 系统全景页：筛选、卡片墙、详情抽屉 */
(function () {
  const SYS = window.MFG_SYSTEMS, WIKI = window.MFG_WIKI, KG = window.MFG_KNOWLEDGE;
  const list = SYS.systems, byId = {}; list.forEach(s => byId[s.id] = s);
  const catName = {}; WIKI.categories.forEach(c => catName[c.code] = c);
  const layerName = {}; WIKI.layers.forEach(l => layerName[l.code] = l);
  const CMP_KEY = 'mfg_atlas_compare_v1';
  function loadCmp() { try { const a = JSON.parse(localStorage.getItem(CMP_KEY) || '[]'); return Array.isArray(a) ? a.filter(id => byId[id]).slice(0, 3) : []; } catch (e) { return []; } }
  let cmpSel = loadCmp(), cmpOnlyDiff = false;
  S.nav('index');

  /* ---------- 统计 ---------- */
  const p0 = list.filter(s => s.priority === 'P0').length;
  const chainCovered = new Set(); (KG.chains || []).forEach(c => (c.steps || []).forEach(st => chainCovered.add(st.system)));
  document.getElementById('stats').innerHTML = [
    [list.length, '系统总数'], [WIKI.categories.length, '业务大类'], [WIKI.layers.length, 'ISA-95 层级'],
    [p0, 'P0 必建系统'], [KG.chains.length, '端到端业务链路'], [KG.nodes.length, '知识图谱节点'], [KG.relations.length, '知识图谱关系'],
    [S.progress.count(), '我已学习']
  ].map(x => `<div class="stat"><b>${x[0]}</b><span>${x[1]}</span></div>`).join('');

  /* ---------- 下拉与大类 chips ---------- */
  const fCat = document.getElementById('fCat'), fLayer = document.getElementById('fLayer'), fStatus = document.getElementById('fStatus'), fPrio = document.getElementById('fPrio');
  WIKI.categories.forEach(c => fCat.insertAdjacentHTML('beforeend', `<option value="${c.code}">${c.code} ${S.esc(c.name)}（${c.count}）</option>`));
  WIKI.layers.forEach(l => fLayer.insertAdjacentHTML('beforeend', `<option value="${l.code}">${l.code} ${S.esc(l.name)}（${l.count}）</option>`));
  ['已上线', '试运行', '建设中', '试点中', '立项中', '规划中'].forEach(x => fStatus.insertAdjacentHTML('beforeend', `<option>${x}</option>`));
  const chipHost = document.getElementById('catChips');
  chipHost.innerHTML = `<span class="chip on" data-cat="">全部 12 类</span>` + WIKI.categories.map(c =>
    `<span class="chip" data-cat="${c.code}" title="${S.esc(c.tagline)}">${c.code} ${S.esc(c.name)} <b class="dim">${c.count}</b></span>`).join('');
  chipHost.addEventListener('click', e => {
    const c = e.target.closest('.chip'); if (!c) return;
    S.qsa('.chip', chipHost).forEach(x => x.classList.remove('on')); c.classList.add('on'); fCat.value = c.dataset.cat; render();
  });

  /* ---------- 筛选渲染 ---------- */
  const q = document.getElementById('q'), sortBy = document.getElementById('sortBy'), onlyDone = document.getElementById('onlyDone');
  const cards = document.getElementById('cards'), empty = document.getElementById('empty'), countEl = document.getElementById('count');
  let state = { q: '', cat: '', layer: '', prio: '', status: '', sort: 'id', done: false };
  function readState() {
    state = { q: q.value.trim().toLowerCase(), cat: fCat.value, layer: fLayer.value, prio: fPrio.value, status: fStatus.value, sort: sortBy.value, done: onlyDone.checked };
  }
  function match(s) {
    if (state.cat && s.category !== state.cat) return false;
    if (state.layer && s.layer !== state.layer) return false;
    if (state.prio && s.priority !== state.prio) return false;
    if (state.status && s.project.status !== state.status) return false;
    if (state.done && !S.progress.isDone(s.id)) return false;
    if (state.q) {
      const hay = [s.id, s.name, s.abbr, s.description, (s.functions || []).join(' '), (s.kpis || []).join(' '), (s.vendors_intl || []).join(' '), (s.vendors_cn || []).join(' '), s.category_name, s.layer_name].join(' ').toLowerCase();
      if (!hay.includes(state.q)) return false;
    }
    return true;
  }
  const prioRank = { P0: 0, P1: 1, P2: 2 };
  function render() {
    readState();
    let arr = list.filter(match);
    arr.sort((a, b) => {
      if (state.sort === 'prio') return prioRank[a.priority] - prioRank[b.priority] || a.id.localeCompare(b.id);
      if (state.sort === 'progress') return b.project.progress - a.project.progress || a.id.localeCompare(b.id);
      if (state.sort === 'name') return a.name.localeCompare(b.name, 'zh');
      return a.id.localeCompare(b.id, undefined, { numeric: true });
    });
    countEl.textContent = `显示 ${arr.length} / ${list.length}`;
    empty.style.display = arr.length ? 'none' : 'block';
    cards.innerHTML = arr.map(s => `
      <article class="card" data-id="${s.id}" data-layer="${S.esc(s.layer)}">
        <div class="top">
          <span class="sid">${s.id} · ${S.esc(s.category_name)}</span>
          <span class="tag ${S.prioCls(s.priority)}">${s.priority}</span>
        </div>
        <h4>${S.esc(s.name)}<span class="ab">${S.esc(s.abbr)}</span></h4>
        <div class="desc">${S.esc(s.description || '')}</div>
        <div class="foot">
          <span class="tag ${S.layerCls(s.layer)}">${S.esc(s.layer)} ${S.esc((s.layer_name || '').replace(/^.*·\s*/, '').slice(0, 14))}</span>
          ${S.statusDot(s.project.status)}
          <span class="tag gray">${s.weeks}</span>
        </div>
        <button class="cmp-pick ${cmpSel.includes(s.id) ? 'on' : ''}" data-pick="${s.id}" title="加入/移出选型对比（最多 3 个）">${cmpSel.includes(s.id) ? '✓ 已选' : '＋ 对比'}</button>
        ${S.progress.isDone(s.id) ? '<span class="done">✓ 已学</span>' : ''}
      </article>`).join('');
    renderCmpTray();
  }
  [q, fCat, fLayer, fPrio, fStatus, sortBy, onlyDone].forEach(el => el.addEventListener('input', render));
  fCat.addEventListener('change', () => { S.qsa('.chip', chipHost).forEach(x => x.classList.toggle('on', x.dataset.cat === fCat.value)); render(); });
  document.getElementById('reset').addEventListener('click', () => {
    q.value = ''; fCat.value = ''; fLayer.value = ''; fPrio.value = ''; fStatus.value = ''; sortBy.value = 'id'; onlyDone.checked = false;
    S.qsa('.chip', chipHost).forEach(x => x.classList.toggle('on', x.dataset.cat === '')); render();
  });

  /* ---------- 详情抽屉 ---------- */
  const drawer = document.getElementById('drawer'), mask = document.getElementById('mask');
  let cur = null, curTab = 'overview';
  function openDrawer(id) {
    const s = byId[id]; if (!s) return;
    cur = s; curTab = 'overview';
    document.getElementById('dSid').textContent = `${s.id} · ${s.category} ${s.category_name} · ${s.layer} ${s.layer_name}`;
    document.getElementById('dName').textContent = s.name + (s.abbr ? ' · ' + s.abbr : '');
    drawer.classList.add('show'); mask.classList.add('show'); drawer.setAttribute('aria-hidden', 'false');
    history.replaceState(null, '', '#sys=' + id);
    renderDrawer();
  }
  function closeDrawer() { drawer.classList.remove('show'); mask.classList.remove('show'); drawer.setAttribute('aria-hidden', 'true'); cur = null; history.replaceState(null, '', location.pathname); }
  document.getElementById('dClose').addEventListener('click', closeDrawer);
  mask.addEventListener('click', closeDrawer);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') { if (document.getElementById('cmpModal').classList.contains('show')) closeCmpModal(); else closeDrawer(); }
  });
  cards.addEventListener('click', e => {
    const pick = e.target.closest('.cmp-pick');
    if (pick) { e.preventDefault(); e.stopPropagation(); toggleCmp(pick.dataset.pick); return; }
    const c = e.target.closest('.card'); if (c) openDrawer(c.dataset.id);
  });

  const TABS = [['overview', '概览·痛点·功能'], ['arch', '上下游与链路'], ['std', '指标·标准·数据'], ['vendor', '厂商与选型'], ['res', '公开资源与档案'], ['pm', '建设总纲·资料包']];
  function rerenderOnly() { render(); }

  function renderDrawer() {
    const s = cur;
    document.getElementById('dTags').innerHTML = `<span class="tag ${S.prioCls(s.priority)}">${s.priority}</span>
      <span class="tag ${S.layerCls(s.layer)}">${S.esc(s.layer)} ${S.esc(s.layer_name)}</span>
      ${S.statusDot(s.project.status)} <span class="tag gray">进度 ${s.project.progress}%</span> <span class="tag gray">${S.esc(s.deploy)}</span>`;
    document.getElementById('dTabs').innerHTML = TABS.map(t => `<span class="tab ${t[0] === curTab ? 'on' : ''}" data-tab="${t[0]}">${t[1]}</span>`).join('');
    const b = document.getElementById('dBody');
    if (curTab === 'overview') b.innerHTML = tabOverview(s);
    else if (curTab === 'arch') b.innerHTML = tabArch(s);
    else if (curTab === 'std') b.innerHTML = tabStd(s);
    else if (curTab === 'vendor') b.innerHTML = tabVendor(s);
    else if (curTab === 'pm') b.innerHTML = tabPm(s);
    else b.innerHTML = tabRes(s);
    S.qsa('#dTabs .tab').forEach(t => t.addEventListener('click', () => { curTab = t.dataset.tab; renderDrawer(); }));
    S.qsa('[data-goto]', b).forEach(a => a.addEventListener('click', e => { e.preventDefault(); openDrawer(a.dataset.goto); }));
    const doneBtn = document.getElementById('doneBtn');
    if (doneBtn) doneBtn.addEventListener('click', () => { const on = S.progress.toggle(s.id); S.toast(on ? '已标记为学过：' + s.abbr : '已取消标记'); rerenderOnly(); renderDrawer(); });
    const expBtn = document.getElementById('expBtn');
    if (expBtn) expBtn.addEventListener('click', () => {
      S.download(s.id + '_knowledge_pack.json', JSON.stringify(KG.bySystem[s.id] || {}, null, 2), 'application/json;charset=utf-8');
      S.toast('已导出单系统知识包 JSON');
    });
    const expMdBtn = document.getElementById('expMdBtn');
    if (expMdBtn) expMdBtn.addEventListener('click', () => {
      S.download(s.id + '_knowledge_pack.md', S.packToMarkdown(s.id), 'text/markdown;charset=utf-8');
      S.toast('已导出单系统知识包 Markdown');
    });
    const pmBtn = document.getElementById('pmGoBtn');
    if (pmBtn) pmBtn.addEventListener('click', () => { location.href = 'ops/playbook.html#sys=' + encodeURIComponent(s.id); });
  }
  function tabPm(s) {
    const PM = window.MFG_PM || {};
    const stages = PM.stages || [];
    const p = (PM.projects || []).find(x => x.id === s.id);
    const folder = p ? p.folder : `pm/projects/${s.id}-${s.name}`;
    const rows = stages.map(st => `<tr>
      <td><b>${S.esc(st.code)}</b></td><td>${S.esc(st.name)}</td>
      <td><span class="tag ${st.user_item.indexOf('补充') === 0 ? 'purple' : 'cyan'}">${st.user_item.indexOf('补充') === 0 ? '补充' : '第 ' + S.esc(st.user_item) + ' 项'}</span></td>
      <td>${S.esc(st.primary)}</td><td><span class="tag gray">${S.esc(st.gate)}</span></td>
      <td class="small muted">${S.esc(st.cycle_rule)}</td>
      <td class="small">${st.outputs.map(o => S.esc(o)).join('、')}</td>
      <td class="small mono">${S.esc(st.folder)}/</td></tr>`).join('');
    return `<div class="callout cyan"><b>项目管理文件夹</b>：<code>${S.esc(folder)}/</code>（11 阶段目录 + 资料卡 + 项目 README；已知字段自动带入，真实决策与签字在「④ 决策与签字区」填写）</div>
      <div style="display:flex;gap:8px;margin:10px 0">
        <button class="btn sm primary" id="pmGoBtn">打开该子系统建设总纲工作台 →</button>
        <a class="btn sm" href="docs.html#doc=pm__00-建设总纲与执行规范">阅读总纲规范</a>
        <a class="btn sm" href="docs.html#doc=pm__README">pm/ 使用说明</a>
      </div>
      <dl class="kv">
        <dt>建设优先级 / Wave</dt><dd>${S.esc(s.priority)} · ${p ? S.esc(p.wave) : '—'}</dd>
        <dt>归口部门 / 部署形态</dt><dd>${S.esc(s.project.owner)} · ${S.esc(s.deploy)}</dd>
        <dt>参考周期 / 预算量级</dt><dd>${S.esc(s.weeks)} · ${S.esc(s.budget)}</dd>
        <dt>上下游与契约规模</dt><dd>上游 ${(s.upstream || []).length} / 下游 ${(s.downstream || []).length} · 接口 ${p ? p.contracts : '—'} 条 · 主数据对象 ${(s.data_objects || []).length} 个</dd>
        <dt>贯穿门禁</dt><dd>G0~G8（与 <code>ci/checks.yaml</code> 同源），任一阻断项未关闭不放行</dd>
      </dl>
      <h3 class="sub">十一阶段资料清单（含你提出的 8 项 + 3 项补充）</h3>
      <table class="tbl"><thead><tr><th>阶段</th><th>名称</th><th>来源</th><th>主责</th><th>门禁</th><th>周期基线</th><th>必备交付物</th><th>资料目录</th></tr></thead>
      <tbody>${rows}</tbody></table>
      <p class="small dim">说明：模板在 <code>pm/templates/</code>（13 份），阶段作业指导书在 <code>pm/stages/</code>（11 份），完整 RACI 见 <code>pm/03-角色责任与权限分工.md</code>。</p>`;
  }
  function sysLink(id) {
    const t = byId[id]; if (!t) return `<span class="mono dim">${id}</span>`;
    return `<a href="#" data-goto="${t.id}">${t.id} ${S.esc(t.name)}（${S.esc(t.abbr)}）</a> <span class="tag">${t.layer}</span>`;
  }
  function tabOverview(s) {
    const p = s.project;
    const kv = [['建设优先级', `<span class="tag ${S.prioCls(s.priority)}">${s.priority}</span>（P0 必建 / P1 重要 / P2 锦上添花）`],
      ['归口部门', S.esc(p.owner)], ['部署形态', S.esc(s.deploy)], ['参考周期', S.esc(s.weeks)], ['预算量级', S.esc(s.budget)],
      ['适用行业', (s.industries || []).map(x => `<span class="tag cyan">${S.esc(x)}</span>`).join(' ')],
      ['建设状态（模拟）', `${S.statusDot(p.status)} · 进度 ${p.progress}% · ${S.esc(p.phase)}`],
      ['参考厂商（模拟）', S.esc(p.vendor_sim || '—')], ['下一步里程碑', S.esc(p.milestone || '—')]];
    return `<div class="callout cyan">${S.esc(s.description)}</div>
      <div style="display:flex;gap:8px;margin:10px 0">
        <button class="btn sm ${S.progress.isDone(s.id) ? 'on' : ''}" id="doneBtn">${S.progress.isDone(s.id) ? '✓ 已学过（点击取消）' : '标记为已学'}</button>
        <button class="btn sm" id="expBtn">导出知识包 JSON</button>
        <button class="btn sm" id="expMdBtn">导出知识包 Markdown</button>
      </div>
      <dl class="kv">${kv.map(x => `<dt>${x[0]}</dt><dd>${x[1]}</dd>`).join('')}</dl>
      <h3 class="sub">业务痛点 → 为什么要上</h3>
      <ul class="clean">${(s.pain_points || []).map(x => `<li>${S.esc(x)}</li>`).join('') || '<li class="dim">暂无</li>'}</ul>
      <h3 class="sub">核心功能（能做什么）</h3>
      <ul class="clean">${(s.functions || []).map(x => `<li>${S.esc(x)}</li>`).join('')}</ul>
      <h3 class="sub">常见踩坑</h3>
      <ul class="clean">${(s.pitfalls || []).map(x => `<li>${S.esc(x)}</li>`).join('')}</ul>`;
  }
  function tabArch(s) {
    const pack = KG.bySystem[s.id] || {};
    const ups = pack.upstream || [], dns = pack.downstream || [];
    const tbl = (arr, empty) => arr.length ? `<table class="tbl"><thead><tr><th>系统</th><th>层级</th><th>点击查看</th></tr></thead><tbody>${arr.map(x => `<tr><td>${x.id} ${S.esc(x.name)}（${S.esc(x.abbr || '')}）</td><td><span class="tag">${x.layer || ''}</span></td><td><a href="#" data-goto="${x.id}">查看 →</a></td></tr>`).join('')}</tbody></table>` : `<p class="dim">${empty}</p>`;
    const chains = pack.chains || [];
    return `<h3 class="sub">上游系统（给它供数据 / 指令）· ${ups.length}</h3>${tbl(ups, '无上游，属于数据源头系统')}
      <h3 class="sub">下游系统（消费它的输出）· ${dns.length}</h3>${tbl(dns, '无下游，处在链路末端')}
      <h3 class="sub">参与的业务链路 · ${chains.length}</h3>
      ${chains.length ? `<table class="tbl"><thead><tr><th>链路</th><th>步骤</th><th>角色</th><th>动作</th><th>产出物</th><th>典型卡点</th></tr></thead><tbody>${chains.map(c => `<tr><td>${c.chain_id} ${S.esc(c.chain_name)}</td><td>#${c.step_no}</td><td>${S.esc(c.role)}</td><td>${S.esc(c.action)}</td><td>${S.esc(c.output || '')}</td><td class="muted">${S.esc(c.pain || '')}</td></tr>`).join('')}</tbody></table>
        <p class="small dim">在 <a href="knowledge.html#chain=${encodeURIComponent(chains[0].chain_id)}">知识图谱 · 业务链路</a> 中查看完整端到端流程。</p>` : '<p class="dim">未编入 16 条核心链路。</p>'}
      <h3 class="sub">涉及的集成模式</h3>
      ${(pack.patterns || []).length ? (pack.patterns || []).map(p => `<div class="callout"><b>${p.id} ${S.esc(p.name)}</b>：${S.esc(p.scenario || '')}</div>`).join('') : '<p class="dim">暂无特定模式，通常走标准接口或批量文件。</p>'}`;
  }
  function tabStd(s) {
    const pack = KG.bySystem[s.id] || {};
    const kpis = pack.kpis_info || [], stds = pack.standards_info || [], objs = pack.objects_info || [];
    return `<h3 class="sub">衡量它的指标（KPI）· ${kpis.length}</h3>
      ${kpis.length ? `<table class="tbl"><thead><tr><th>指标</th><th>公式</th><th>口径/坑</th></tr></thead><tbody>${kpis.map(k => `<tr><td><a href="glossary.html#kpi=${encodeURIComponent(k.name)}">${S.esc(k.name)}</a> <span class="dim small">${S.esc(k.en || '')}</span></td><td class="mono small">${S.esc(k.formula || '')}</td><td class="muted">${S.esc(k.pitfall || '')}</td></tr>`).join('')}</tbody></table>` : '<p class="dim">见主数据/人工指标</p>'}
      <h3 class="sub">遵循的标准与合规 · ${stds.length}</h3>
      ${stds.length ? `<table class="tbl"><thead><tr><th>标准</th><th>发布组织</th><th>为什么适用</th></tr></thead><tbody>${stds.map(x => `<tr><td><a href="glossary.html#std=${encodeURIComponent(x.code)}">${S.esc(x.code)}</a> ${S.esc(x.name || '')}</td><td class="dim">${S.esc(x.org || '')}</td><td>${S.esc(x.why || '')}</td></tr>`).join('')}</tbody></table>` : '<p class="dim">无强制标准。</p>'}
      <h3 class="sub">主数据 / 核心数据对象 · ${objs.length}</h3>
      ${objs.length ? `<table class="tbl"><thead><tr><th>对象</th><th>主责系统</th><th>定义</th><th>易错点</th></tr></thead><tbody>${objs.map(o => `<tr><td><b>${S.esc(o.name)}</b> <span class="dim small">${S.esc(o.en || '')}</span></td><td>${S.esc(o.owner_name || o.owner || '')}</td><td>${S.esc(o.def || '')}</td><td class="muted">${S.esc(o.pitfall || '')}</td></tr>`).join('')}</tbody></table>` : ''}
      <h3 class="sub">数据资产摘要</h3><p class="small muted">对象：${(s.data_assets && s.data_assets.objects || []).join('、') || '—'}<br>指标：${(s.data_assets && s.data_assets.kpis || []).join('、') || '—'}</p>
      <h3 class="sub">必须搞懂的相关术语</h3><div class="chips">${(pack.terms || []).map(t => `<a class="chip" href="glossary.html#term=${encodeURIComponent(t.term || t.name || '')}">${S.esc(t.term || t.name || '')}</a>`).join('') || '<span class="dim">—</span>'}</div>`;
  }
  function tabVendor(s) {
    const pack = KG.bySystem[s.id] || {};
    return `<div class="grid g2">
      <div class="panel tight"><h3 class="sub" style="margin-top:0">国际阵营</h3><ul class="clean">${(s.vendors_intl || []).map(v => `<li>${S.esc(v)}</li>`).join('')}</ul></div>
      <div class="panel tight"><h3 class="sub" style="margin-top:0">国产阵营</h3><ul class="clean">${(s.vendors_cn || []).map(v => `<li>${S.esc(v)}</li>`).join('')}</ul></div>
    </div>
    <h3 class="sub">选型建议</h3><ul class="clean">${(s.selection_tips || []).map(v => `<li>${S.esc(v)}</li>`).join('')}</ul>
    <h3 class="sub">适用行业</h3><div class="chips">${(s.industries || []).map(x => `<span class="tag cyan">${S.esc(x)}</span>`).join(' ')}</div>
    <h3 class="sub">参考厂商画像（来自厂商名录）</h3>
    <div class="chips">${(pack.industries || []).map(i => `<span class="tag purple">${S.esc(i.name || i)}</span>`).join(' ')}</div>
    <p class="small dim">更多厂商对比见 <a href="vendors.html">厂商格局</a>。</p>`;
  }
  function tabRes(s) {
    const links = s.links || [];
    return `<h3 class="sub">验证过的公开资源 · ${links.length} 条</h3>
      ${links.length ? `<table class="tbl"><thead><tr><th>资源</th><th>类型</th><th>为什么相关</th></tr></thead><tbody>${links.map(l => `<tr><td><a href="${S.esc(l.url)}" target="_blank" rel="noopener">${S.esc(l.name)}</a> <span class="dim small">${l.id}</span></td><td><span class="tag">${S.esc(l.type || '')}</span></td><td class="muted">${S.esc(l.why || '')}</td></tr>`).join('')}</tbody></table>` : '<p class="dim">暂无链接</p>'}
      <h3 class="sub">单系统建设档案（仓库 systems/ 目录，四件套）</h3>
      <table class="tbl"><tbody>
        <tr><td>建设档案主文件</td><td><code>systems/${s.id}/README.md</code></td></tr>
        <tr><td>项目文档清单</td><td><code>systems/${s.id}/docs/README.md</code></td></tr>
        <tr><td>数据资产说明</td><td><code>systems/${s.id}/data/README.md</code></td></tr>
        <tr><td>文件目录与交付物</td><td><code>systems/${s.id}/files/README.md</code></td></tr>
      </tbody></table>
      <p class="small dim">可直接用记事本 / VS Code 打开，在 <a href="docs.html">文档中心</a> 里也能浏览全部文档。</p>`;
  }

  /* ---------- v1.1：选型对比器（2~3 个系统并列比较差异） ---------- */
  const cmpTray = document.getElementById('cmpTray'), cmpModal = document.getElementById('cmpModal');
  const cmpSelHost = document.getElementById('cmpSel'), cmpBody = document.getElementById('cmpBody');
  const cmpCount = document.getElementById('cmpCount'), cmpAddSel = document.getElementById('cmpAddSel');
  const cmpOnlyDiffEl = document.getElementById('cmpOnlyDiff');
  cmpAddSel.innerHTML = '<option value="">选择系统加入对比…</option>' + list.map(s =>
    `<option value="${s.id}">${s.id} · ${S.esc(s.name)}（${S.esc(s.abbr)}）</option>`).join('');

  function renderCmpTray() {
    cmpCount.textContent = `(${cmpSel.length}/3)`;
    cmpSelHost.innerHTML = cmpSel.map(id => `<span>${id} ${S.esc(byId[id].abbr)}<em data-rm="${id}" title="移出对比">×</em></span>`).join('') || '<span class="small dim">尚未选择系统</span>';
    cmpTray.classList.toggle('show', cmpSel.length > 0);
    const start = document.getElementById('cmpStart');
    start.disabled = cmpSel.length < 2;
    start.textContent = cmpSel.length < 2 ? '开始对比（至少选 2 个）' : `开始对比（${cmpSel.length} 个）`;
  }
  function saveCmp() {
    try { localStorage.setItem(CMP_KEY, JSON.stringify(cmpSel)); } catch (e) { }
    render(); if (cmpModal.classList.contains('show')) renderCmpModal();
  }
  function toggleCmp(id) {
    if (!byId[id]) return;
    const i = cmpSel.indexOf(id);
    if (i >= 0) cmpSel.splice(i, 1);
    else if (cmpSel.length >= 3) return S.toast('最多同时对比 3 个系统，请先移出一个');
    else cmpSel.push(id);
    saveCmp();
  }
  function openCmpModal() {
    cmpModal.classList.add('show'); cmpModal.setAttribute('aria-hidden', 'false');
    history.replaceState(null, '', '#cmp=' + cmpSel.join(','));
    renderCmpModal();
  }
  function closeCmpModal() {
    cmpModal.classList.remove('show'); cmpModal.setAttribute('aria-hidden', 'true');
    if (cur) history.replaceState(null, '', '#sys=' + cur.id); else history.replaceState(null, '', location.pathname);
  }
  const bullets = arr => (arr || []).length ? `<ul class="clean">${arr.map(x => `<li>${S.esc(x)}</li>`).join('')}</ul>` : '<span class="dim">—</span>';
  const tagList = arr => (arr || []).length ? arr.map(x => `<span class="tag">${S.esc(x)}</span>`).join('') : '<span class="dim">—</span>';
  const sysListHtml = ids => (ids || []).length ? ids.map(id => byId[id] ? `<a href="#" data-goto="${id}">${id} ${S.esc(byId[id].abbr)}</a>` : S.esc(id)).join('、') : '<span class="dim">—</span>';
  const CMP_DIMS = [
    ['基本信息', [
      ['编号', s => s.id, s => `<b class="mono">${s.id}</b>`],
      ['名称 / 缩写', s => s.name + ' ' + s.abbr, s => `${S.esc(s.name)} <span class="ab">${S.esc(s.abbr)}</span>`],
      ['业务大类', s => s.category + ' ' + s.category_name, s => `${s.category} ${S.esc(s.category_name)}`],
      ['ISA-95 层级', s => s.layer + ' ' + s.layer_name, s => `<span class="tag ${S.layerCls(s.layer)}">${S.esc(s.layer)} ${S.esc(String(s.layer_name || '').replace(new RegExp('^' + s.layer + '\\s*'), ''))}</span>`],
      ['建设优先级', s => s.priority, s => `<span class="tag ${S.prioCls(s.priority)}">${s.priority}</span>`],
      ['建设状态（模拟）', s => `${s.project.status} ${s.project.progress}%`, s => `${S.statusDot(s.project.status)} 进度 ${s.project.progress}%`],
      ['归口部门 / 部署', s => `${s.project.owner} / ${s.deploy}`, s => `${S.esc(s.project.owner)} · ${S.esc(s.deploy)}`],
      ['参考周期 / 预算', s => `${s.weeks} / ${s.budget}`, s => `${S.esc(s.weeks)} · ${S.esc(s.budget)}`],
      ['适用行业', s => (s.industries || []).join('、'), s => tagList(s.industries)],
      ['一句话定位', s => s.description, s => S.esc(s.description)]
    ]],
    ['能力与风险', [
      ['业务痛点', s => (s.pain_points || []).join('；'), s => bullets(s.pain_points)],
      ['核心功能', s => (s.functions || []).join('；'), s => bullets(s.functions)],
      ['常见踩坑', s => (s.pitfalls || []).join('；'), s => bullets(s.pitfalls)]
    ]],
    ['架构与集成', [
      ['上游系统', s => (KG.bySystem[s.id] && KG.bySystem[s.id].upstream || []).map(x => x.id).join(','),
        s => sysListHtml((KG.bySystem[s.id] && KG.bySystem[s.id].upstream || []).map(x => x.id))],
      ['下游系统', s => (KG.bySystem[s.id] && KG.bySystem[s.id].downstream || []).map(x => x.id).join(','),
        s => sysListHtml((KG.bySystem[s.id] && KG.bySystem[s.id].downstream || []).map(x => x.id))],
      ['参与业务链路', s => (KG.bySystem[s.id] && KG.bySystem[s.id].chains || []).map(x => x.chain_id + x.chain_name).join('；'),
        s => bullets((KG.bySystem[s.id] && KG.bySystem[s.id].chains || []).map(x => x.chain_id + ' ' + x.chain_name))]
    ]],
    ['指标 · 标准 · 数据', [
      ['衡量指标 KPI', s => (s.kpis || []).join('、'), s => tagList(s.kpis)],
      ['遵循标准', s => (s.standards || []).join('、'), s => tagList(s.standards)],
      ['核心数据对象', s => (s.data_objects || []).join('、'), s => tagList(s.data_objects)]
    ]],
    ['厂商与选型', [
      ['国际阵营', s => (s.vendors_intl || []).join('、'), s => bullets(s.vendors_intl)],
      ['国产阵营', s => (s.vendors_cn || []).join('、'), s => bullets(s.vendors_cn)],
      ['选型建议', s => (s.selection_tips || []).join('；'), s => bullets(s.selection_tips)],
      ['参考厂商（模拟）', s => s.project.vendor_sim || '—', s => S.esc(s.project.vendor_sim || '—')]
    ]],
    ['公开资源与档案', [
      ['验证过的公开资源', s => `${(s.links || []).length} 条`, s => `<b>${(s.links || []).length}</b> 条 · ${(s.links || []).slice(0, 2).map(l => S.esc(l.name)).join('、') || '—'}`],
      ['建设档案路径', s => `systems/${s.id}/README.md`, s => `<code>systems/${s.id}/README.md</code>`]
    ]]
  ];
  function renderCmpModal() {
    const picked = cmpSel.map(id => byId[id]).filter(Boolean);
    if (picked.length < 2) {
      cmpBody.innerHTML = `<div class="empty">至少选择 <b>2 个</b>（最多 3 个）系统才能对比。<br>可在上方下拉框添加，或在卡片右上角点「＋ 对比」。<br>当前已选：${picked.length} 个</div>`;
      return;
    }
    let total = 0, diff = 0;
    const parts = ['<table class="cmp-table"><thead><tr><th class="rowh">对比维度</th>' +
      picked.map(s => `<th><span class="mono small dim">${s.id}</span><br>${S.esc(s.name)} <span class="ab">${S.esc(s.abbr)}</span><br>
        <button class="btn sm" data-rm="${s.id}" style="margin-top:4px">移出</button></th>`).join('') + '</tr></thead><tbody>'];
    CMP_DIMS.forEach(([gname, dims]) => {
      let rowsHtml = '';
      dims.forEach(([label, get, render]) => {
        total++;
        const vals = picked.map(get);
        const isDiff = new Set(vals).size > 1;
        if (isDiff) diff++;
        if (cmpOnlyDiffEl.checked && !isDiff) return;
        rowsHtml += `<tr class="${isDiff ? 'is-diff' : ''}"><td class="rowh">${label}</td>` +
          picked.map((s, i) => `<td>${render ? render(s) : S.esc(vals[i])}</td>`).join('') + '</tr>';
      });
      if (rowsHtml) parts.push(`<tr class="grp"><td colspan="${picked.length + 1}">${gname}</td></tr>` + rowsHtml);
    });
    parts.push('</tbody></table>');
    document.getElementById('cmpTip').textContent = `共 ${total} 个对比维度，其中 ${diff} 个存在差异 · ${cmpOnlyDiffEl.checked ? '仅显示差异' : '显示全部'}`;
    cmpBody.innerHTML = parts.join('');
  }
  document.getElementById('cmpOpen').addEventListener('click', openCmpModal);
  document.getElementById('cmpStart').addEventListener('click', openCmpModal);
  document.getElementById('cmpClose').addEventListener('click', closeCmpModal);
  cmpModal.addEventListener('click', e => { if (e.target === cmpModal) closeCmpModal(); });
  cmpOnlyDiffEl.addEventListener('change', renderCmpModal);
  document.getElementById('cmpClear').addEventListener('click', () => { cmpSel = []; saveCmp(); if (cmpModal.classList.contains('show')) renderCmpModal(); });
  cmpSelHost.addEventListener('click', e => { const rm = e.target.closest('[data-rm]'); if (rm) toggleCmp(rm.dataset.rm); });
  cmpBody.addEventListener('click', e => {
    const rm = e.target.closest('[data-rm]'); if (rm) { toggleCmp(rm.dataset.rm); return; }
    const g = e.target.closest('[data-goto]'); if (g) { e.preventDefault(); closeCmpModal(); openDrawer(g.dataset.goto); }
  });
  document.getElementById('cmpAddBtn').addEventListener('click', () => {
    const id = cmpAddSel.value; if (!id) return S.toast('请先选择要加入的系统');
    if (cmpSel.includes(id)) return S.toast('该系统已在对比列表中');
    toggleCmp(id); cmpAddSel.value = '';
  });

  /* ---------- 初始化 ---------- */
  render();
  const hp = S.hashParams();
  if (hp.cmp) {
    cmpSel = hp.cmp.split(',').map(x => x.trim()).filter(x => byId[x]).slice(0, 3);
    render(); openCmpModal();
  } else if (hp.sys) {
    openDrawer(hp.sys);
    if (hp.tab === 'pm') { curTab = 'pm'; renderDrawer(); }
    if (hp.pmStage) history.replaceState(null, '', '#sys=' + hp.sys + '&pmStage=' + hp.pmStage + (hp.tab === 'pm' ? '&tab=pm' : ''));
  }
})();