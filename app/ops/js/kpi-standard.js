/* 指标与合规 · 79 KPI 口径 + 67 标准适用登记（#kpi=OEE / #std=ISO+9001） */
(function () {
  const D = O.data();
  const rows = (D.kpis || []).map(k => ({ ...k, _kind: 'KPI', _key: k.name }))
    .concat((D.standards || []).map(s => ({ ...s, _kind: '标准', _key: s.code })));
  const tag = (t, c) => `<span class="tag ${c}">${O.esc(t)}</span>`;

  O.workbench({
    key: 'kpi-standard', title: '指标与合规',
    desc: '79 个 KPI 的统一公式、口径与算错的坑；67 项标准合规的适用说明与关联系统。指标口径由业务负责人签字后冻结，禁止各系统另算一套。',
    rows, keyOf: r => r._key, linkParam: 'kpi', exportBase: 'kpi-standard-baseline',
    placeholder: '搜索 KPI / 标准编号 / 公式 / 说明…',
    searchText: r => [r._key, r.name, r.code, r.en, r.formula, r.caliber, r.what, r.why, r.cat, r.org].join(' '),
    chips: () => [
      { label: '全部 ' + rows.length, value: '' },
      { label: 'KPI 指标 ' + (D.kpis || []).length, value: 'KPI' },
      { label: '标准合规 ' + (D.standards || []).length, value: '标准' }
    ],
    chipMatch: (r, v) => !v || r._kind === v,
    selects: [
      { id: 'cat', label: '分类/层级', value: r => r.cat || r.level },
      { id: 'org', label: '标准组织', value: r => r.org }
    ],
    summary: () => [
      ['KPI 口径', (D.kpis || []).length], ['标准合规', (D.standards || []).length],
      ['含算错提示', (D.kpis || []).filter(k => k.pitfall).length], ['登记总量', rows.length]
    ],
    rowTitle: r => O.esc(r._key) + (r.name && r._kind === '标准' ? ` ${O.esc(r.name)}` : ''),
    rowSub: r => r._kind === 'KPI' ? `${O.esc(r.cat || '')} · ${O.esc(r.formula || '').slice(0, 70)}`
      : `${O.esc(r.name || '')} · ${O.esc(r.org || '')} / ${O.esc(r.region || '')}`,
    rowTags: r => tag(r._kind, r._kind === 'KPI' ? 'amber' : 'cyan'),
    mdHead: ['类别', '标识', '名称/公式', '口径/说明', '踩坑/适用性'],
    mdRow: r => r._kind === 'KPI'
      ? ['KPI', r._key, r.formula, r.caliber, r.pitfall]
      : ['标准', r._key, r.name, r.what, r.why],
    detail(r) {
      if (r._kind === 'KPI') {
        return O.kv([
          ['指标名称', `<b>${O.esc(r.name)}</b>`], ['英文名', `<span class="mono">${O.esc(r.en || '—')}</span>`],
          ['类别', tag(r.cat || '—', 'cyan')], ['单位', O.esc(r.unit || '—')],
          ['改善方向', r.direction === 'up' ? '越高越好' : r.direction === 'down' ? '越低越好' : O.esc(r.direction || '—')],
          ['关联系统数', (r.systems || []).length]
        ]) +
          `<div class="ops-section"><h4>统一公式</h4><p class="small mono">${O.esc(r.formula || '—')}</p></div>
           <div class="ops-section"><h4>口径定义</h4><p class="small">${O.esc(r.caliber || '—')}</p></div>
           <div class="ops-section"><h4>算错的坑</h4><p class="small">${O.esc(r.pitfall || '—')}</p></div>
           <div class="ops-section"><h4>关联系统</h4><div class="chips">${(r.systems || []).map(s =>
             `<a class="chip" href="../index.html#sys=${encodeURIComponent(s)}">${O.esc(s)}</a>`).join('')}</div></div>`;
      }
      return O.kv([
        ['标准编号', `<b>${O.esc(r.code)}</b>`], ['标准名称', O.esc(r.name || '—')],
        ['发布组织', O.esc(r.org || '—')], ['适用地区', O.esc(r.region || '—')],
        ['层级', tag(r.level || '—', 'amber')], ['关联系统数', (r.systems || []).length]
      ]) +
        `<div class="ops-section"><h4>标准讲什么</h4><p class="small">${O.esc(r.what || '—')}</p></div>
         <div class="ops-section"><h4>为什么和你有关</h4><p class="small">${O.esc(r.why || '—')}</p></div>
         <div class="ops-section"><h4>适用系统</h4><div class="chips">${(r.systems || []).slice(0, 30).map(s =>
           `<a class="chip" href="../index.html#sys=${encodeURIComponent(s)}">${O.esc(s)}</a>`).join('')}</div></div>`;
    }
  });
})();
