/* 契约工作台 · IF-0001..IF-0805 登记与 8 项必备条款核对（#contract=IF-0001） */
(function () {
  const D = O.data(), rows = D.contracts || [];
  const patterns = D.patterns || [];
  const tag = (t, c) => `<span class="tag ${c}">${O.esc(t)}</span>`;

  O.workbench({
    key: 'contracts', title: '契约工作台',
    desc: '805 条 IF-NNNN 接口契约登记：源/目标系统、8 项必备条款核对、字段级映射入口与版本变更通知。所有契约初始为 DRAFT，评审签字后才可激活。',
    rows, keyOf: r => r.id, linkParam: 'contract', exportBase: 'contracts-workbench',
    placeholder: '搜索 IF 编号 / 系统编号 / 系统名称…',
    searchText: r => [r.id, r.from, r.to, r.from_name, r.to_name, r.mode].join(' '),
    chips: () => [
      { label: '全部 ' + rows.length, value: '' },
      { label: '跨层契约', value: 'cross' },
      { label: '同层契约', value: 'same' },
      { label: '已解析来源', value: 'resolved' }
    ],
    chipMatch: (r, v) => v === 'cross' ? r.from_layer !== r.to_layer
      : v === 'same' ? r.from_layer === r.to_layer : v === 'resolved' ? r.mode === 'EVENT' : true,
    selects: [
      { id: 'from', label: '源系统', value: r => r.from },
      { id: 'to', label: '目标系统', value: r => r.to },
      { id: 'mode', label: '模式', value: r => r.mode }
    ],
    summary: () => [
      ['契约总数', rows.length],
      ['跨层契约', rows.filter(r => r.from_layer !== r.to_layer).length],
      ['必备条款口径', (D.checklist || []).length + ' 项'],
      ['当前状态', 'DRAFT（待评审签字）']
    ],
    rowTitle: r => `${r.id} · ${O.esc(r.from)} → ${O.esc(r.to)}`,
    rowSub: r => `${r.from_name} → ${r.to_name}（${r.from_layer} → ${r.to_layer}）`,
    rowTags: r => tag(r.mode, r.mode === 'EVENT' ? 'cyan' : 'gray') + ' ' + tag(r.status, 'gray'),
    mdHead: ['契约编号', '源系统', '目标系统', '源层', '目标层', '模式', '状态'],
    mdRow: r => [r.id, r.from + ' ' + r.from_name, r.to + ' ' + r.to_name, r.from_layer, r.to_layer, r.mode, r.status],
    detail(r) {
      const cl = (D.checklist || r.checklist || []);
      const related = patterns.filter(p => p.scenario.includes(r.from_name) || p.scenario.includes(r.to_name)).slice(0, 3);
      return O.kv([
        ['契约编号', `<span class="mono">${O.esc(r.id)}</span>`],
        ['源系统', `<a href="../index.html#sys=${encodeURIComponent(r.from)}">${O.esc(r.from)} ${O.esc(r.from_name)}</a>`],
        ['目标系统', `<a href="../index.html#sys=${encodeURIComponent(r.to)}">${O.esc(r.to)} ${O.esc(r.to_name)}</a>`],
        ['ISA-95 跨层', `${O.esc(r.from_layer)} → ${O.esc(r.to_layer)}`],
        ['集成模式', tag(r.mode, 'cyan')],
        ['契约版本', '<span class="mono">1.0.0</span>'],
        ['登记状态', tag(r.status, 'amber')],
        ['字段级映射', '<span class="muted">待评审后补充（Q-12）；先落地机制层契约</span>']
      ]) +
        `<div class="ops-section"><h4>8 项必备条款核对（评审签字表）</h4>
          <div class="ops-checklist">${cl.map(k => `<span>${O.esc(k)} · 待签</span>`).join('')}</div>
          <p class="small muted" style="margin:8px 0 0">依据 <code>03-接口契约总表.md</code>：未集齐 8 项条款签字不得将该契约置为 ACTIVE。</p></div>
        <div class="ops-section"><h4>API 与事件入口</h4>
          <p class="small muted">登记接口：<code>PUT /v1/contracts/${O.esc(r.id)}</code>（需 Idempotency-Key、X-Contract-Version、X-Contract-Id）。<br>
          调用方写入主数据时需由该对象唯一主责系统发起；跨系统数据流统一经集成底座。</p></div>
        <div class="ops-section"><h4>相关集成模式（参考）</h4>
          ${related.length ? related.map(p => `<p class="small"><b>${O.esc(p.id)} ${O.esc(p.name)}</b><br><span class="muted">${O.esc(p.scenario)}</span></p>`).join('') : '<p class="small muted">暂无直接匹配的模式样例，可参考 14 种标准模式。</p>'}</div>`;
    }
  });
})();
