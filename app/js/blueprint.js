/* 建设方案与资料包中心：方案总览 / 资料包中心 / 五位数端口总表 / 180 子系统建设看板 */
(function () {
  const B = window.MFG_BLUEPRINT || {};
  const P = window.MFG_PORTS || {};
  const S = window.S;
  const esc = S.esc;
  const hp = S.hashParams();
  const views = [['overview', '建设方案总览'], ['packs', '资料包中心'], ['ports', '五位数端口总表'], ['systems', '180 子系统看板']];
  const state = {
    view: views.some(v => v[0] === hp.view) ? hp.view : 'overview',
    group: hp.group || '', cat: hp.cat || '', prio: hp.prio || '', q: hp.q || ''
  };
  S.nav('blueprint');
  const root = document.getElementById('bpApp');

  function setHash(patch) {
    const h = Object.assign({}, S.hashParams(), patch);
    Object.keys(h).forEach(k => { if (h[k] === '') delete h[k]; });
    history.replaceState(null, '', '#' + Object.entries(h).map(([k, v]) => k + '=' + encodeURIComponent(v)).join('&'));
  }

  function hero(eyebrow, title, lead) {
    return `<section class="bp-hero">
      <div class="bp-eyebrow">${esc(eyebrow)}</div>
      <h1>${title}</h1>
      <p class="bp-lead">${esc(lead)}</p>
      <div class="bp-metrics">
        <div class="bp-metric"><b>${B.stats.systems}</b><span>子系统建设资料包</span></div>
        <div class="bp-metric"><b>${B.stats.tables}</b><span>数据表（含核心 19）</span></div>
        <div class="bp-metric"><b>${B.stats.subsystem_ports}</b><span>五位数子系统端口</span></div>
        <div class="bp-metric"><b>${B.stats.packs}</b><span>组规整资料包</span></div>
        <div class="bp-metric"><b>${B.stats.stages}</b><span>建设阶段 / 44 门禁</span></div>
      </div>
    </section>
    <div class="bp-seg" id="bpSeg">${views.map(([k, label]) =>
      `<button type="button" data-view="${k}" class="${state.view === k ? 'on' : ''}">${esc(label)}</button>`).join('')}</div>`;
  }

  function renderOverview() {
    const o = B.overview || {};
    return hero('BLUEPRINT · v2.1', '把建设方案与资料包<br>规整成<em>一处可见</em>',
      '从 180 系统全景、ADR 技术裁决、S00~S10 总纲到 12 域 58 表与五位数端口，全部以单一事实源派生，前台一页直达。') +
      `<div class="tp-banner" style="margin-top:0">
         <div><h3>模板先行 · M3-01 制造执行系统（端口 22079）</h3>
           <p>先验收一个完整子系统模板，再按同一工程基线建设其余 179 个子系统；当前状态：待用户验收签字。</p></div>
         <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
           <span class="tp-status">待验收签字</span>
           <a class="btn sm" href="template.html">查看模板子系统 →</a>
         </div></div>
       <h2 class="bp-section-title">设计原则</h2>
       <p class="bp-section-sub">所有资料、端口、契约与页面都遵循同一套工程约束。</p>
       <div class="bp-principles">${(o.principles || []).map((p, i) =>
         `<div class="bp-principle"><div class="bp-num">0${i + 1}</div><p>${esc(p)}</p></div>`).join('')}</div>
       <h2 class="bp-section-title">版本演进</h2>
       <p class="bp-section-sub">每一版都完整保留可追溯的建设成果与决策依据。</p>
       <div class="bp-timeline">${(o.milestones || []).map(m =>
         `<div class="bp-mile"><div class="v">${esc(m.code)}</div><div><div class="t">${esc(m.title)}</div><div class="d">${esc(m.detail)}</div></div></div>`).join('')}</div>
       <h2 class="bp-section-title" style="margin-top:38px">架构决策 ADR（9 份）</h2>
       <p class="bp-section-sub">参考技术栈与边界约束的正式记录；偏离须新立 ADR 由 ARCH 签字。</p>
       <div class="bp-adr">${(B.adrs || []).map(a =>
         `<a href="${esc(a.href)}"><code>${esc(a.id)}</code><span>${esc(a.title)}</span></a>`).join('')}</div>
       <h2 class="bp-section-title" style="margin-top:38px">五位数端口总规划</h2>
       <p class="bp-section-sub">全集群 206 个端口全为五位数且唯一；180 个子系统一对一绑定 22001–22180。</p>
       <div class="bp-grid">
         <div class="bp-card"><span class="bp-tag">20000–20012</span><h3>平台核心</h3>
           <p>网关、身份审计、集成底座、本地网站控制面（20010）与 MES 独立实例（20012）。</p>
           <div class="bp-links"><a href="#view=ports&group=core">查看核心端口 →</a></div></div>
         <div class="bp-card"><span class="bp-tag">21001–21012</span><h3>12 业务域服务组</h3>
           <p>按 ADR-0009 以 12 个模块化服务组承载 180 系统、39 个业务资源与 58 张表。</p>
           <div class="bp-links"><a href="#view=ports&group=domains">查看域端口 →</a><a href="ops/v2.html">v2.0 控制台 →</a></div></div>
         <div class="bp-card"><span class="bp-tag">22001–22180</span><h3>180 子系统一对一</h3>
           <p>按系统台账稳定顺序分配，22181–22999 预留扩容；编号、项目文件夹与端口三者绑定。</p>
           <div class="bp-links"><a href="#view=ports&group=subsystems">查看子系统端口 →</a><a href="#view=systems">子系统看板 →</a></div></div>
         <div class="bp-card"><span class="bp-tag">30000 / 40000 段</span><h3>可观测性与基础设施</h3>
           <p>Loki / Tempo / Prometheus / Grafana、PostgreSQL / Redis / RabbitMQ / MQTT / S3。</p>
           <div class="bp-links"><a href="#view=ports&group=infra">查看端口 →</a></div></div>
       </div>
       <p class="bp-note">单一事实源：<code>skeleton/config/base.yaml</code> → <code>config/base.yaml</code> 与 <code>config/port-registry.yaml</code>；
       完整文档见 <a href="../docs/五位数端口分配总表.md">docs/五位数端口分配总表.md</a>。</p>`;
  }

  function renderPacks() {
    const groups = Array.from(new Set((B.packs || []).map(p => p.group)));
    const rows = (B.packs || []).filter(p => !state.group || p.group === state.group);
    return hero('RESOURCE PACKS', '建设方案与资料包<em>中心</em>',
      '把分散在 docs、skeleton、pm、db、config、services 的工程建设成果归整为 10 组可直达的资料包。') +
      `<div class="bp-toolbar"><span class="bp-hint">按类别筛选：</span>
        <span class="chip ${state.group === '' ? 'on' : ''}" data-group="">全部（${(B.packs || []).length}）</span>
        ${groups.map(g => `<span class="chip ${state.group === g ? 'on' : ''}" data-group="${esc(g)}">${esc(g)}</span>`).join('')}
        <span class="spacer"></span><button type="button" class="btn sm" id="bpExpPacks">导出资料包清单 Markdown</button></div>
       <div class="bp-grid">${rows.map(p =>
         `<div class="bp-card"><span class="bp-tag">${esc(p.tag)}</span><span class="bp-group">${esc(p.group)}</span>
           <h3>${esc(p.title)}</h3><p>${esc(p.desc)}</p>
           <div class="bp-links">${(p.links || []).map(([label, href]) => `<a href="${esc(href)}">${esc(label)}</a>`).join('')}</div>
           <div class="bp-count">${p.count} ${esc(p.unit)}</div></div>`).join('')}</div>
       <p class="bp-note">所有资料卡「④ 决策与签字区」中的人工填写内容在重建时受保护；企业真实组织、预算、排期与签字保持 <code>&lt;待填&gt;</code>。</p>`;
  }

  function portRows() {
    const g = state.group || 'all';
    const q = state.q.toLowerCase();
    let rows = [];
    if (g === 'all' || g === 'core') rows.push(...(P.core || []).map(x => ({ ...x, group: '平台核心' })));
    if (g === 'all' || g === 'domains') rows.push(...(P.domains || []).map(x => ({ ...x, group: '业务域服务', note: `${x.code} · ${x.api}/v1/meta` })));
    if (g === 'all' || g === 'subsystems') rows.push(...(P.subsystems || []).map(x => ({
      port: x.port, name: x.name, id: x.id, group: x.category_name, note: `${x.id} · ${x.abbr}`,
      folder: x.folder, priority: x.priority
    })));
    if (g === 'all' || g === 'infra') {
      rows.push(...(P.observability || []).map(x => ({ ...x, group: '可观测性' })));
      rows.push(...(P.infrastructure || []).map(x => ({ ...x, group: '基础设施' })));
    }
    if (q) rows = rows.filter(r => (r.port + ' ' + (r.name || '') + ' ' + (r.id || '') + ' ' + (r.group || '') + ' ' + (r.note || '')).toLowerCase().includes(q));
    return rows.sort((a, b) => a.port - b.port);
  }

  function renderPorts() {
    const rows = portRows();
    const segs = [['all', '全部 206'], ['core', '核心 5'], ['domains', '12 域'], ['subsystems', '180 子系统'], ['infra', '观测与基础设施 9']];
    return hero('FIVE-DIGIT PORTS', '全集群<em>五位数端口</em>总表',
      '从核心平台到 180 个子系统全部使用五位数端口（10000–65535），206 个端口唯一且一对一绑定项目文件夹。') +
      `<div class="bp-toolbar"><span class="bp-hint">端口段：</span>
        ${segs.map(([k, label]) => `<span class="chip ${(state.group || 'all') === k ? 'on' : ''}" data-group="${k}">${label}</span>`).join('')}
        <input type="search" id="bpPortQ" value="${esc(state.q)}" placeholder="搜索端口 / 系统编号 / 名称 / 用途…">
        <button type="button" class="btn sm" id="bpExpPorts">导出当前端口表 Markdown</button>
        <span class="bp-hint">命中 ${rows.length} 条</span></div>
       <div class="bp-table-wrap"><table class="bp-table"><thead><tr>
         <th style="width:96px">端口</th><th style="width:210px">名称</th><th>分组 / 用途</th><th style="width:110px">类别</th><th style="width:230px">直达</th>
       </tr></thead><tbody>${rows.map(r => `<tr>
         <td><span class="port">${r.port}</span></td>
         <td><span class="nm">${esc(r.name || r.key)}</span>${r.id ? `<div class="sid">${esc(r.id)}</div>` : ''}</td>
         <td>${esc(r.group)}${r.note ? `<div class="sid">${esc(r.note)}</div>` : ''}</td>
         <td>${r.priority ? `<span class="bp-pill ${esc(r.priority.toLowerCase())}">${esc(r.priority)}</span>` : '<span class="sid">登记端口</span>'}</td>
         <td>${r.folder ? `<a href="../${esc(r.folder)}/README.md">项目文件夹</a> · <a href="ops/playbook.html#sys=${encodeURIComponent(r.id)}">建设总纲</a>`
           : r.api ? `<a href="${esc(r.api)}/docs" target="_blank">OpenAPI</a> · <a href="${esc(r.api)}/v1/meta" target="_blank">元数据</a>`
           : `<a href="../config/port-registry.yaml">机读总表</a>`}</td>
       </tr>`).join('') || '<tr><td colspan="5" style="text-align:center;color:#86868b;padding:32px">无匹配端口</td></tr>'}</tbody></table></div>
       <p class="bp-note">机读全表：<a href="../config/port-registry.yaml">config/port-registry.yaml</a> ·
        文档总表：<a href="../docs/五位数端口分配总表.md">docs/五位数端口分配总表.md</a> ·
        单一事实源：<code>skeleton/config/base.yaml</code>。</p>`;
  }

  function renderSystems() {
    const q = state.q.toLowerCase();
    const rows = (B.systems || []).filter(s => {
      if (state.cat && s.category !== state.cat) return false;
      if (state.prio && s.priority !== state.prio) return false;
      if (!q) return true;
      return (s.port + ' ' + s.id + ' ' + s.name + ' ' + s.abbr + ' ' + s.category_name).toLowerCase().includes(q);
    });
    const cats = Array.from(new Set((B.systems || []).map(s => s.category)));
    return hero('180 SUBSYSTEMS', '180 套子系统<em>建设看板</em>',
      '每套子系统拥有唯一五位数端口、11 阶段项目文件夹、全阶段交付物与对应业务域 API，按总纲逐套施工。') +
      `<div class="bp-toolbar">
        <input type="search" id="bpSysQ" value="${esc(state.q)}" placeholder="搜索系统编号 / 名称 / 缩写 / 五位数端口…">
        <select id="bpCat"><option value="">全部 12 业务域</option>${cats.map(c =>
          `<option value="${esc(c)}" ${state.cat === c ? 'selected' : ''}>${esc(c)} · ${esc((B.systems || []).find(x => x.category === c).category_name)}</option>`).join('')}</select>
        <select id="bpPrio"><option value="">全部优先级</option>${['P0', 'P1', 'P2'].map(p =>
          `<option value="${p}" ${state.prio === p ? 'selected' : ''}>${p}</option>`).join('')}</select>
        <button type="button" class="btn sm" id="bpExpSys">导出当前清单 Markdown</button>
        <span class="bp-hint">命中 ${rows.length} / ${(B.systems || []).length}</span></div>
       <div class="bp-table-wrap"><table class="bp-table"><thead><tr>
         <th style="width:96px">端口</th><th style="width:88px">编号</th><th>子系统</th><th style="width:82px">优先级</th>
         <th style="width:100px">业务域</th><th style="width:100px">交付物</th><th style="width:250px">直达</th>
       </tr></thead><tbody>${rows.map(s => `<tr>
         <td><span class="port">${s.port}</span></td>
         <td><span class="sid">${esc(s.id)}</span></td>
         <td><span class="nm">${esc(s.name)}</span><div class="sid">${esc(s.abbr)} · ${esc(s.status || '')}</div></td>
         <td><span class="bp-pill ${esc(s.priority.toLowerCase())}">${esc(s.priority)}</span></td>
         <td>${esc(s.domain)}</td>
         <td><span class="sid">${s.deliverables} 份</span></td>
         <td><a href="../${esc(s.folder)}/README.md">项目文件夹</a> · <a href="ops/playbook.html#sys=${encodeURIComponent(s.id)}">建设总纲</a> · <a href="${esc(s.api)}/docs" target="_blank">API</a></td>
       </tr>`).join('') || '<tr><td colspan="7" style="text-align:center;color:#86868b;padding:32px">无匹配子系统</td></tr>'}</tbody></table></div>
       <p class="bp-note">项目文件夹根索引：<a href="../pm/projects/_INDEX.md">pm/projects/_INDEX.md</a> ·
        建设总纲工作台：<a href="ops/playbook.html">playbook.html</a> · v2.0 数据与服务控制台：<a href="ops/v2.html">v2.html</a>。</p>`;
  }

  function downloadTable(title, headers, rows) {
    const lines = [`# ${title}`, '', `> 导出自「建设方案与资料包中心」 · ${B.version}`, '',
      '| ' + headers.join(' | ') + ' |', '|' + headers.map(() => '---').join('|') + '|'];
    rows.forEach(r => lines.push('| ' + r.map(x => String(x == null ? '' : x).replace(/\|/g, '\\|')).join(' | ') + ' |'));
    S.download(`${title}.md`, lines.join('\n'), 'text/markdown;charset=utf-8');
    S.toast(`已导出 ${title}`);
  }

  function bind() {
    S.qsa('#bpSeg button').forEach(b => b.addEventListener('click', () => {
      state.view = b.dataset.view; setHash({ view: state.view });
      render();
    }));
    S.qsa('[data-group]').forEach(el => el.addEventListener('click', () => {
      state.group = el.dataset.group; setHash({ group: state.group, q: '' }); state.q = ''; render();
    }));
    const refocus = id => {
      const el = document.getElementById(id);
      if (!el) return;
      el.focus();
      try { el.setSelectionRange(el.value.length, el.value.length); } catch (e) { }
    };
    const pq = document.getElementById('bpPortQ');
    if (pq) pq.addEventListener('input', e => { state.q = e.target.value; setHash({ q: state.q }); render(); refocus('bpPortQ'); });
    const sq = document.getElementById('bpSysQ');
    if (sq) sq.addEventListener('input', e => { state.q = e.target.value; setHash({ q: state.q }); render(); refocus('bpSysQ'); });
    const cat = document.getElementById('bpCat');
    if (cat) cat.addEventListener('change', e => { state.cat = e.target.value; setHash({ cat: state.cat }); render(); });
    const prio = document.getElementById('bpPrio');
    if (prio) prio.addEventListener('change', e => { state.prio = e.target.value; setHash({ prio: state.prio }); render(); });
    const expP = document.getElementById('bpExpPacks');
    if (expP) expP.addEventListener('click', () => downloadTable('建设方案资料包清单',
      ['分组', '资料包', '数量', '说明'], (B.packs || []).map(p => [p.group, p.title, `${p.count} ${p.unit}`, p.desc])));
    const expPorts = document.getElementById('bpExpPorts');
    if (expPorts) expPorts.addEventListener('click', () => downloadTable('五位数端口分配清单',
      ['端口', '名称', '分组', '用途'], portRows().map(r => [r.port, r.name || r.key, r.group, r.note || ''])));
    const expSys = document.getElementById('bpExpSys');
    if (expSys) expSys.addEventListener('click', () => downloadTable('180 子系统端口与建设清单',
      ['端口', '编号', '子系统', '优先级', '业务域', '项目文件夹'],
      (B.systems || []).map(s => [s.port, s.id, s.name, s.priority, s.category_name, s.folder])));
  }

  function render() {
    root.innerHTML = state.view === 'packs' ? renderPacks() :
      state.view === 'ports' ? renderPorts() :
      state.view === 'systems' ? renderSystems() : renderOverview();
    bind();
  }
  render();
})();
