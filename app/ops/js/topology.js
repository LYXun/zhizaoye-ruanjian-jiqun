/* 服务拓扑与链路 · 3 张 C4 图 + 16 条业务链路 + 扇出（#chain=CH-06） */
(function () {
  const D = O.data(), rows = D.chains || [];
  const tag = (t, c) => `<span class="tag ${c}">${O.esc(t)}</span>`;

  O.workbench({
    key: 'topology', title: '服务拓扑与链路',
    desc: 'C4 架构视图（Context / Container / Component）与 16 条端到端业务链路；12 业务域模块化服务组，禁止按 180 系统拆成 180 个微服务（ADR-0009）。',
    rows, keyOf: r => r.id, linkParam: 'chain', exportBase: 'service-topology',
    placeholder: '搜索链路编号 / 名称 / 目标 / 主责…',
    searchText: r => [r.id, r.name, r.alias, r.goal, r.owner, (r.systems || []).join(' ')].join(' '),
    chips: () => [{ label: '全部 ' + rows.length, value: '' },
      { label: '含 KPI 绑定', value: 'kpi' }, { label: '系统数 ≥ 8', value: 'wide' }],
    chipMatch: (r, v) => v === 'kpi' ? (r.kpis || []).length > 0 : v === 'wide' ? (r.systems || []).length >= 8 : true,
    selects: [],
    summary: () => [
      ['业务链路', rows.length],
      ['C4 架构图', 3],
      ['业务域', (D.domains || []).length],
      ['扇出 Top1', (D.top_fanout || [])[0] ? D.top_fanout[0].system + ' (' + D.top_fanout[0].count + ')' : '—']
    ],
    rowTitle: r => `${r.id} · ${O.esc(r.name)}`,
    rowSub: r => `${O.esc(r.alias || '')} · 主责 ${O.esc(r.owner || '')}`,
    rowTags: r => tag((r.systems || []).length + ' 系统', 'cyan'),
    mdHead: ['链路编号', '链路名称', '别名', '主责', '关联系统数', 'KPI'],
    mdRow: r => [r.id, r.name, r.alias, r.owner, (r.systems || []).length, (r.kpis || []).join('、')],
    detail(r) {
      const C4 = [
        ['Context', 'skeleton/architecture/c4-context.mmd', '集群边界、外部角色与上下游系统'],
        ['Container', 'skeleton/architecture/c4-container.mmd', '网关、身份、集成底座、12 域服务组与存储'],
        ['Component', 'skeleton/architecture/c4-component.mmd', '共享包与核心服务内部组件']
      ];
      return O.kv([
        ['链路编号', `<span class="mono">${O.esc(r.id)}</span>`],
        ['链路名称', `<b>${O.esc(r.name)}</b>`],
        ['大白话别名', O.esc(r.alias || '—')],
        ['业务主责', O.esc(r.owner || '—')],
        ['关联系统数', (r.systems || []).length],
        ['绑定 KPI', (r.kpis || []).map(x => O.esc(x)).join('、') || '—']
      ]) +
        `<div class="ops-section"><h4>链路目标</h4><p class="small">${O.esc(r.goal || '—')}</p></div>
        <div class="ops-section"><h4>参与系统</h4><div class="chips">${(r.systems || []).map(s =>
          `<a class="chip" href="../index.html#sys=${encodeURIComponent(s)}">${O.esc(s)}</a>`).join('')}</div></div>
        <div class="ops-section"><h4>架构视图（Mermaid 源文件）</h4>
          ${O.table(['视图', '路径', '说明'], C4.map(c => [O.esc(c[0]), `<span class="mono">${O.esc(c[1])}</span>`, O.esc(c[2])]))}
          <p class="small muted" style="margin:8px 0 0">离线页面不加载外部 Mermaid CDN；可在支持 Mermaid 的本地编辑器打开上述 .mmd 文件渲染。</p></div>
        <div class="ops-section"><h4>依赖扇出 Top 20（登记）</h4>
          ${O.table(['#', '系统', '出向契约'], (D.top_fanout || []).slice(0, 8).map((x, i) => [i + 1,
            `<a href="../index.html#sys=${encodeURIComponent(x.system)}">${O.esc(x.system)}</a>`, x.count]))}</div>`;
    }
  });
})();
