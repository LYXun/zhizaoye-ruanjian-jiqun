/* 权限与审计 · 8 类角色矩阵 / 7 类审计目录 / append-only 红线（#category=MASTER_DATA） */
(function () {
  const D = O.data(), rows = D.roles || [], cats = D.audit_categories || [];
  const hp = O.hashParams();
  const tag = (t, c) => `<span class="tag ${c}">${O.esc(t)}</span>`;

  O.workbench({
    key: 'audit', title: '权限与审计',
    desc: 'RBAC/ABAC 默认 DENY 的角色矩阵、数据域策略与审计目录。审计表 append-only（生产角色仅 INSERT/SELECT），所有导出与越权尝试均留痕。',
    rows, keyOf: r => r.code, linkParam: 'role', exportBase: 'roles-and-audit',
    placeholder: '搜索角色 / 权限 / 职责范围…',
    searchText: r => [r.code, r.name, r.scope, (r.rights || []).join(' ')].join(' '),
    chips: () => [{ label: '全部角色 ' + rows.length, value: '' }]
      .concat(cats.map(c => ({ label: '审计目录 · ' + c, value: c }))),
    chipMatch: (r, v) => !cats.includes(v) || true,
    selects: [],
    summary: () => [
      ['登记角色', rows.length], ['审计目录', cats.length],
      ['默认策略', 'DENY'], ['审计写入', 'append-only']
    ],
    rowTitle: r => `${O.esc(r.code)} · ${O.esc(r.name)}`,
    rowSub: r => O.esc(r.scope),
    rowTags: r => (r.rights || []).slice(0, 2).map(x => tag(x, 'cyan')).join(' '),
    mdHead: ['角色代码', '角色名称', '职责范围', '权限集'],
    mdRow: r => [r.code, r.name, r.scope, (r.rights || []).join('、')],
    detail(r) {
      const cat = hp.category;
      return O.kv([
        ['角色代码', `<b class="mono">${O.esc(r.code)}</b>`],
        ['角色名称', O.esc(r.name)],
        ['职责范围', O.esc(r.scope)],
        ['权限集', (r.rights || []).map(x => tag(x, 'amber')).join(' ')],
        ['授权模型', 'RBAC + ABAC（默认 DENY）'],
        ['身份来源', 'OIDC/JWT RS256 + 服务 mTLS（ADR-0006）']
      ]) +
        `<div class="ops-section"><h4>审计事件目录（按类别检索）</h4>
          <div class="chips">${cats.map(c =>
            `<span class="chip ${c === cat ? 'on' : ''}" data-cat="${O.esc(c)}">${O.esc(c)}</span>`).join('')}</div>
          <p class="small muted" style="margin:8px 0 0">${cat ? '当前深链类别：<b class="mono">' + O.esc(cat) + '</b>。' : ''}
            离线快照不含真实审计事件；接入在线 API 后可通过 <code>GET /v1/audit/events?category=&lt;类别&gt;</code> 检索，
            并通过 <code>GET /v1/audit/export</code> 导出 JSONL 证据。</p></div>
        <div class="ops-section"><h4>安全红线</h4>
          <p class="small muted">• 禁止共享数据库账号、禁止跨主责直接写表；<br>
          • 所有敏感字段在日志与导出中脱敏（<code>mfg_common.logging</code>）；<br>
          • 审计表禁止 UPDATE / DELETE，应用仅授予 INSERT / SELECT；<br>
          • 越权用例必须 100% 拒绝（G5 门禁）。</p></div>`;
    }
  });
  // 审计类别 chip 点击同步深链（不破坏工作台筛选）
  document.addEventListener('click', e => {
    const el = e.target.closest('#opsdetail .chip[data-cat]');
    if (!el) return;
    const h = Object.assign({}, O.hashParams());
    h.category = el.dataset.cat;
    history.replaceState(null, '', '#' + Object.entries(h).map(([k, v]) => k + '=' + encodeURIComponent(v)).join('&'));
    O.qsa('#opsdetail .chip[data-cat]').forEach(x => x.classList.toggle('on', x === el));
    O.toast('已切换审计类别深链：' + el.dataset.cat);
  });
})();
