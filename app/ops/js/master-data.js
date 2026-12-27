/* 主数据字典 · 125 对象主责与字段口径（#object=工单） */
(function () {
  const D = O.data(), rows = D.objects || [];
  const tag = (t, c) => `<span class="tag ${c}">${O.esc(t)}</span>`;

  O.workbench({
    key: 'master-data', title: '主数据字典',
    desc: '125 个核心数据对象的唯一主责系统、字段定义与易错点。原则：一个数据对象只有一个主责系统，其余系统通过契约引用，严禁各自落库另造一套。',
    rows, keyOf: r => r.name, linkParam: 'object', exportBase: 'master-data-registry',
    placeholder: '搜索对象名 / 英文名 / 主责系统 / 字段…',
    searchText: r => [r.name, r.en, r.owner, r.owner_name, r.def, (r.fields || []).join(' ')].join(' '),
    chips: () => [
      { label: '全部 ' + rows.length, value: '' },
      { label: '主数据', value: '主数据' },
      { label: '事务/业务数据', value: '事务数据' },
      { label: '基础/参考数据', value: '参考数据' },
      { label: '含易错点提示', value: 'pitfall' }
    ],
    chipMatch: (r, v) => !v ? true : v === 'pitfall' ? !!r.pitfall : r.kind === v,
    selects: [
      { id: 'kind', label: '类型', value: r => r.kind },
      { id: 'owner', label: '主责系统', value: r => r.owner }
    ],
    summary: () => [
      ['数据对象', rows.length],
      ['唯一主责系统', new Set(rows.map(r => r.owner)).size],
      ['登记字段总数', rows.reduce((a, r) => a + (r.fields || []).length, 0)],
      ['命名规则', (D.naming_rules || []).length + ' 条']
    ],
    rowTitle: r => O.esc(r.name) + (r.en ? ` <span class="dim small">${O.esc(r.en)}</span>` : ''),
    rowSub: r => `主责 ${r.owner || '待定'} ${r.owner_name || ''} · ${r.kind || ''}`,
    rowTags: r => tag(r.kind || '未分类', 'cyan') + ' ' + tag(r.owner || '待定', 'amber'),
    mdHead: ['对象名', '英文名', '类型', '主责系统', '主责系统名称', '字段数'],
    mdRow: r => [r.name, r.en, r.kind, r.owner, r.owner_name, (r.fields || []).length],
    detail(r) {
      const fields = r.fields || [];
      return O.kv([
        ['对象名称', `<b>${O.esc(r.name)}</b>`],
        ['英文名', `<span class="mono">${O.esc(r.en || '—')}</span>`],
        ['对象类型', tag(r.kind || '—', 'cyan')],
        ['唯一主责系统', r.owner ? `<a href="../index.html#sys=${encodeURIComponent(r.owner)}">${O.esc(r.owner)} ${O.esc(r.owner_name)}</a>` : '待确认'],
        ['单位', O.esc(r.unit || '—')],
        ['写入约束', '<span class="muted">仅主责系统可写入；其他系统经 API/事件引用</span>']
      ]) +
        `<div class="ops-section"><h4>定义</h4><p class="small">${O.esc(r.def || '—')}</p></div>
        <div class="ops-section"><h4>字段清单（${fields.length}）</h4>
          ${O.table(['#', '字段名'], fields.map((f, i) => [i + 1, O.esc(f)]))}</div>
        <div class="ops-section"><h4>易错点与踩坑</h4><p class="small">${O.esc(r.pitfall || '暂无登记')}</p></div>
        <div class="ops-section"><h4>编码与版本生效策略</h4>
          <p class="small muted">${(D.naming_rules || []).map(x => '• ' + O.esc(x)).join('<br>')}<br>
          • 生效期版本：<code>effective_from</code> / <code>effective_to</code> / <code>is_current</code>，历史版本 append-only。<br>
          • 写入接口：<code>POST /v1/master-data/${encodeURIComponent(r.name)}</code>（需 X-Contract-Id 与 Idempotency-Key）。</p></div>`;
    }
  });
})();
