/* v2.0 建设控制台：12 域服务组 / 58 张数据表 / 180 子系统建设状态（离线可用） */
(function () {
  const D = window.MFG_V2 || {};
  const domains = D.domains || [];
  const tables = domains.flatMap(d => d.tables.map(t => Object.assign({ domain_code: d.code, domain_name: d.name, api: d.api }, t)));
  const systems = domains.flatMap(d => d.systems.map(s => Object.assign({ domain_code: d.code, domain_name: d.name, api: d.api }, s)));
  const hp = O.hashParams();
  const state = { view: hp.view || 'domains', domain: hp.domain || '', q: '', priority: '' };

  O.nav('v2');
  const root = document.getElementById('opsapp');
  const esc = O.esc;

  function go(view, extra) {
    state.view = view;
    Object.assign(state, extra || {});
    const h = Object.assign({}, O.hashParams(), { view: state.view });
    if (state.domain) h.domain = state.domain; else delete h.domain;
    history.replaceState(null, '', '#' + Object.entries(h).map(([k, v]) => k + '=' + encodeURIComponent(v)).join('&'));
    render();
  }

  function header() {
    return `<div class="hero"><h1>v2.0 建设控制台 · 项目框架 / 数据结构 / 子系统</h1>
      <p>按 ADR-0009 以 12 个业务域模块化服务组承载 180 个系统；数据模型与域服务同源派生，180 套项目文件夹按 S00~S10 总纲执行。</p>
      <div class="ops-note">单一事实源：<code>db/data_model.yaml</code> + <code>data/systems.yaml</code> · 生成物禁止手改 · 真实组织/预算/签字保持 <code>&lt;待填&gt;</code></div>
      <div class="hero stats">
        <div class="stat"><b>${domains.length}</b><span>业务域服务组</span></div>
        <div class="stat"><b>${D.total_table_count || tables.length + 19}</b><span>数据表（含核心 19）</span></div>
        <div class="stat"><b>${tables.length}</b><span>域业务表 / 资源</span></div>
        <div class="stat"><b>${D.system_count || systems.length}</b><span>子系统建设资料包</span></div>
        <div class="stat"><b>${D.p0_count || 21}</b><span>P0 核心系统</span></div>
        <div class="stat"><b>16</b><span>同源 API 服务</span></div>
      </div></div>
      <div class="toolbar" id="v2tabs">
        ${[['domains', '12 域服务组'], ['schema', '58 张数据表'], ['systems', '180 子系统'], ['ports', '端口与门禁']]
          .map(([k, label]) => `<span class="chip ${state.view === k ? 'on' : ''}" data-view="${k}">${label}</span>`).join('')}
      </div>`;
  }

  function renderDomains() {
    const cards = domains.map(d => `<div class="ops-domain" data-domain="${esc(d.code)}" style="cursor:pointer;${state.domain === d.code ? 'border-color:var(--amber);background:rgba(245,158,11,.08)' : ''}">
      <div class="n">${esc(d.code)} · ${esc(d.name)}</div>
      <div class="m">端口 ${d.port} · ${d.system_count} 系统（P0 ${d.p0.length}）· ${d.tables.length} 表</div>
      <div class="m">${esc(d.api)}</div></div>`).join('');
    const sel = domains.find(d => d.code === state.domain) || domains[0];
    const detail = sel ? `<div class="panel">
      <h3 class="ops-detail-title">${esc(sel.code)} · ${esc(sel.name)}</h3>
      <p class="ops-detail-sub">主责 ${esc(sel.owner_role)} · 本地端口 ${sel.port} · API ${esc(sel.api)}</p>
      <div class="ops-bar" style="margin-top:0">
        <a class="btn sm" href="${sel.api}/docs" target="_blank">OpenAPI 文档</a>
        <a class="btn sm" href="${sel.api}/v1/meta" target="_blank">域元数据 JSON</a>
        <a class="btn sm" href="/pm/projects/" target="_blank">项目文件夹总览</a>
        <a class="btn sm" href="playbook.html#sys=${esc(sel.p0[0] || sel.systems[0].id)}">建设总纲工作台</a>
      </div>
      <h4 class="ops-section">覆盖系统（${sel.systems.length}）</h4>
      <div class="ops-checklist">${sel.systems.map(s =>
        `<span class="${s.priority === 'P0' ? 'done' : ''}">${esc(s.id)} ${esc(s.name)}${s.priority === 'P0' ? ' · P0' : ''}</span>`).join('')}</div>
      <h4 class="ops-section">域业务表（${sel.tables.length}）</h4>
      ${O.table(['表', '业务键', '状态机', '字段数'], sel.tables.map(t => [
        `<code>${esc(t.table)}</code>`, `<code>${esc(t.key)}</code>`,
        esc((t.states || []).join(' → ') || '—'), t.columns.length + 7
      ]))}
    </div>` : '<div class="empty">无域数据</div>';
    return `<div class="ops-split"><div><div class="ops-domains">${cards}</div>
      <div class="ops-note" style="margin-top:12px">点击任一业务域查看覆盖系统、业务表与可运行 API 入口；全部 12 域服务已由本地网站同源挂载。</div></div>${detail}</div>`;
  }

  function renderSchema() {
    const q = state.q.toLowerCase();
    const rows = tables.filter(t => {
      if (state.domain && t.domain_code !== state.domain) return false;
      if (!q) return true;
      return (t.table + ' ' + t.comment + ' ' + t.key + ' ' + t.columns.map(c => c.name).join(' ')).toLowerCase().includes(q);
    });
    const sel = rows.find(t => t.table === state.selTable) || rows[0];
    const colRows = sel ? sel.columns.map(c => [
      `<code>${esc(c.name)}</code>${c.name === sel.key ? ' <span class="tag">KEY</span>' : ''}`,
      `<code>${esc(c.type)}</code>`, c.nullable ? '否' : '是', esc(c.note)
    ]) : [];
    return `<div class="ops-bar">
      <input type="search" id="v2q" value="${esc(state.q)}" placeholder="搜索表名 / 字段 / 说明…">
      <select id="v2dom"><option value="">全部业务域</option>${domains.map(d =>
        `<option value="${esc(d.code)}" ${state.domain === d.code ? 'selected' : ''}>${esc(d.code)} ${esc(d.name)}</option>`).join('')}</select>
      <span class="spacer"></span><span class="small dim">命中 ${rows.length} / ${tables.length} 张域表（核心 19 表见 docs/数据模型与表结构清单.md）</span>
      <button class="btn sm" id="v2Exp">导出 Markdown</button></div>
      <div class="ops-split"><div class="panel tight"><div class="ops-list">
        ${rows.map(t => `<div class="ops-row ${sel && sel.table === t.table ? 'on' : ''}" data-table="${esc(t.table)}">
          <div><div class="t">${esc(t.table)}</div><div class="s">${esc(t.comment)}</div></div>
          <div class="right"><span class="small dim">${esc(t.domain_code)}</span></div></div>`).join('') || '<div class="empty">无命中表</div>'}
      </div></div><div class="panel ops-sticky">
        ${sel ? `<h3 class="ops-detail-title"><code>${esc(sel.table)}</code></h3>
          <p class="ops-detail-sub">${esc(sel.comment)} · ${esc(sel.domain_code)} ${esc(sel.domain_name)}</p>
          ${O.kv([['业务键', `<code>${esc(sel.key)}</code>`], ['索引', esc((sel.indexes || []).join(', ') || '—')],
                  ['状态机', esc((sel.states || []).join(' → ') || '—')], ['审计列', esc((sel.common_columns || []).join('、'))]])}
          <h4 class="ops-section">业务字段（${sel.columns.length}）</h4>
          ${O.table(['字段', '类型', '必填', '说明'], colRows)}
          <div class="ops-note">DDL 由 <code>db/data_model.yaml</code> 派生至 <code>db/schema.sql</code> 与 <code>db/migrations/versions/0002_domain_tables.py</code>。</div>`
          : '<div class="empty">请选择数据表</div>'}
      </div></div>`;
  }

  function renderSystems() {
    const q = state.q.toLowerCase();
    const rows = systems.filter(s => {
      if (state.domain && s.domain_code !== state.domain) return false;
      if (state.priority && s.priority !== state.priority) return false;
      return !q || (s.id + ' ' + s.name + ' ' + (s.abbr || '')).toLowerCase().includes(q);
    });
    return `<div class="ops-bar">
      <input type="search" id="v2q" value="${esc(state.q)}" placeholder="搜索系统编号 / 名称 / 缩写…">
      <select id="v2dom"><option value="">全部业务域</option>${domains.map(d =>
        `<option value="${esc(d.code)}" ${state.domain === d.code ? 'selected' : ''}>${esc(d.code)} ${esc(d.name)}</option>`).join('')}</select>
      <select id="v2prio"><option value="">全部优先级</option>${['P0', 'P1', 'P2'].map(p =>
        `<option value="${p}" ${state.priority === p ? 'selected' : ''}>${p}</option>`).join('')}</select>
      <span class="spacer"></span><span class="small dim">命中 ${rows.length} / ${systems.length}</span></div>
      <div class="panel"><div class="ops-domains" style="grid-template-columns:repeat(auto-fill,minmax(255px,1fr))">
        ${rows.map(s => `<div class="ops-domain">
          <div class="n">${esc(s.id)} · ${esc(s.name)} <span class="small ${s.priority === 'P0' ? 'tag' : 'dim'}">${esc(s.priority)}</span></div>
          <div class="m">${esc(s.domain_code)} ${esc(s.domain_name)} · ${esc(s.abbr || '')}</div>
          <div class="m"><a href="playbook.html#sys=${encodeURIComponent(s.id)}">S00~S10 建设总纲</a> ·
            <a href="/pm/projects/index.yaml">项目文件夹清单</a> · <a href="${esc(s.api)}/docs">域 API</a></div>
        </div>`).join('') || '<div class="empty">无命中系统</div>'}
      </div></div>`;
  }

  function renderPorts() {
    const reg = D.port_registry || {};
    const order = ['gateway', 'identity', 'integration', 'local_site', 'mes',
      ...domains.map(d => 'domain_' + d.schema), 'loki', 'tempo', 'prometheus', 'grafana',
      'postgresql', 'redis', 'rabbitmq', 'mqtt', 'object_storage'];
    return `<div class="ops-split"><div class="panel"><h3 class="ops-detail-title">端口登记（单一事实源）</h3>
      <p class="ops-detail-sub">skeleton/config/base.yaml → config/base.yaml · local_site.port_registry</p>
      ${O.table(['用途', '端口', '说明'], order.filter(k => reg[k]).map(k => {
        const dom = domains.find(d => 'domain_' + d.schema === k);
        const note = dom ? `${dom.code} ${dom.name} · ${dom.api}` :
          ({ local_site: '本地网站控制面', gateway: '网关参考服务', identity: '身份审计参考服务',
             integration: '集成底座参考服务', mes: 'M3-01 MES 独立实例', loki: '日志', tempo: '链路', prometheus: '指标' }[k] || '—');
        return [`<code>${esc(k)}</code>`, `<b>${reg[k]}</b>`, esc(note)];
      }))}
      <div class="ops-note">全集群统一五位数端口：180 子系统一对一分配 ${reg.subsystem_local_from || 22001}–${reg.subsystem_local_to || 22180}（预留 ${reg.subsystem_reserved_from || 22181}–${reg.subsystem_reserved_to || 22999}）；全表见 <a href="/docs/五位数端口分配总表.md">docs/五位数端口分配总表.md</a> 与 <a href="/app/blueprint.html#view=ports">建设方案前台端口总表</a>。</div>
    </div><div class="panel"><h3 class="ops-detail-title">v2.1 工程门禁与验收</h3>
      <p class="ops-detail-sub">全量 build_all.py + audit_ledger.py + 自动化测试 + HTTP 冒烟</p>
      ${O.kv([
        ['项目框架', '12 域模块化服务组 + 4 核心服务，16 个同源 FastAPI 服务'],
        ['数据结构', '核心 19 表 + 域 39 表 = 58 表；Alembic 0001 / 0002 迁移链'],
        ['子系统资料', '180 套项目文件夹 × 11 阶段 × 资料卡与交付物'],
        ['横切能力', '默认 DENY · IF-NNNN 契约头 · 幂等键 · 乐观锁 · append-only 审计'],
        ['本地入口', '<a href="/site">/site 站点导航</a> · <a href="/site/health">/site/health</a> · <a href="/site/manifest.json">/site/manifest.json</a>'],
        ['真实决策', '企业组织、预算、排期、OT 合规与主数据签字仍为 <待填>，需负责人确认']
      ])}
      <div class="ops-note">域服务业务 API 调用：先从 <a href="/site/dev-token">/site/dev-token</a> 取本机 DEV 令牌，再带 Authorization / Idempotency-Key / X-Contract-Id 请求。</div>
    </div></div>`;
  }

  function render() {
    root.innerHTML = header() +
      (state.view === 'schema' ? renderSchema() :
       state.view === 'systems' ? renderSystems() :
       state.view === 'ports' ? renderPorts() : renderDomains());
    O.qsa('#v2tabs .chip').forEach(ch => ch.addEventListener('click', () => go(ch.dataset.view, { domain: '', q: '' })));
    if (state.view === 'domains') {
      O.qsa('[data-domain]').forEach(el => el.addEventListener('click', () => go('domains', { domain: el.dataset.domain })));
    }
    if (state.view === 'schema') {
      O.qsa('[data-table]').forEach(el => el.addEventListener('click', () => {
        state.selTable = el.dataset.table; render();
      }));
    }
    const q = document.getElementById('v2q');
    if (q) q.addEventListener('input', e => { state.q = e.target.value.trim(); render();
      const n = document.getElementById('v2q'); if (n) { n.focus(); n.setSelectionRange(n.value.length, n.value.length); } });
    const dom = document.getElementById('v2dom');
    if (dom) dom.addEventListener('change', e => { state.domain = e.target.value; render(); });
    const prio = document.getElementById('v2prio');
    if (prio) prio.addEventListener('change', e => { state.priority = e.target.value; render(); });
    const exp = document.getElementById('v2Exp');
    if (exp) exp.addEventListener('click', () => {
      const rows = state.view === 'schema' ? tables : systems;
      const lines = ['# v2.0 建设清单导出', '', `> 导出时间 ${new Date().toISOString().slice(0, 10)} · 共 ${rows.length} 条`, '',
        '| 标识 | 名称 | 业务域 | 说明 |', '|---|---|---|---|'];
      rows.forEach(r => lines.push(`| ${r.table || r.id} | ${r.key || r.name} | ${r.domain_code} ${r.domain_name} | ${r.comment || r.priority} |`));
      O.download('v2-construction-list.md', lines.join('\n'), 'text/markdown');
      O.toast('已导出 Markdown');
    });
  }
  render();
})();
