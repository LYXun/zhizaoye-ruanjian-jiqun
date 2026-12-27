/* 事件与对账 · 11 类 CloudEvents + Outbox/Inbox/死信/对账机制（#event=...） */
(function () {
  const D = O.data(), rows = D.events || [];
  const delivery = D.event_delivery || {};
  const tag = (t, c) => `<span class="tag ${c}">${O.esc(t)}</span>`;

  O.workbench({
    key: 'integration', title: '事件与对账',
    desc: '11 类核心 CloudEvents 1.0 事件目录、幂等键与投递策略；运行态通过 Outbox/Inbox、死信补偿与日终对账保证跨系统数据一致。',
    rows, keyOf: r => r.type, linkParam: 'event', exportBase: 'events-and-reconciliation',
    placeholder: '搜索事件类型 / 发布者 / 订阅者 / 路由键…',
    searchText: r => [r.type, r.domain, r.publisher, (r.subscribers || []).join(' '), r.routing_key].join(' '),
    chips: () => [{ label: '全部 ' + rows.length, value: '' }].concat(
      Array.from(new Set(rows.map(r => r.domain))).sort().map(d => ({ label: d + ' 域', value: d }))),
    chipMatch: (r, v) => !v || r.domain === v,
    selects: [{ id: 'publisher', label: '发布者', value: r => r.publisher }],
    summary: () => [
      ['核心事件类型', rows.length], ['业务域', new Set(rows.map(r => r.domain)).size],
      ['事件格式', 'CloudEvents 1.0'], ['对账机制', 'Outbox/Inbox + 死信']
    ],
    rowTitle: r => `<span class="mono">${O.hl(r.type, '')}</span>`,
    rowSub: r => `${r.publisher} → ${(r.subscribers || []).join(', ')}`,
    rowTags: r => tag(r.domain, 'cyan'),
    mdHead: ['事件类型', '业务域', '发布者', '订阅者', '路由键', '幂等键'],
    mdRow: r => [r.type, r.domain, r.publisher, (r.subscribers || []).join(','), r.routing_key, r.idempotency_key],
    detail(r) {
      const sch = r.data_schema || {};
      const req = sch.required || [];
      const props = sch.properties || {};
      return O.kv([
        ['事件类型', `<span class="mono">${O.esc(r.type)}</span>`],
        ['业务域', tag(r.domain, 'cyan')],
        ['发布者', O.esc(r.publisher)],
        ['订阅者', (r.subscribers || []).map(x => O.esc(x)).join('、')],
        ['路由键', `<span class="mono">${O.esc(r.routing_key || '—')}</span>`],
        ['幂等键口径', `<span class="mono">${O.esc(r.idempotency_key || '—')}</span>`]
      ]) +
        `<div class="ops-section"><h4>事件载荷必填字段（${req.length}）</h4>
          ${O.table(['字段', '类型', '说明'], req.map(f => [O.esc(f), O.esc((props[f] && props[f].type) || '—'),
            O.esc((props[f] && (props[f].description || props[f].format)) || '—')]))}</div>
        <div class="ops-section"><h4>投递与一致性机制（ADR-0007）</h4>
          <p class="small muted">1. 事务性 Outbox：业务写入与消息落库同事务；<br>
          2. Inbox 幂等：<code>(contract_id, idempotency_key)</code> 唯一，重复投递返回 REPLAY；<br>
          3. 失败重试：退避 <code>1/5/30/300/1800s</code>，超过 <code>max_retries</code> 入死信队列并触发补偿；<br>
          4. 日终对账：按契约窗口比对源/目标计数，差异记录归因并人工修复；<br>
          5. 入口：<code>POST /v1/events</code>（需 Idempotency-Key 与 X-Contract-Id）。</p></div>
        <div class="ops-section"><h4>投递基线登记</h4>
          <p class="small mono">${O.esc(JSON.stringify(delivery, null, 2).slice(0, 600))}</p></div>`;
    }
  });
})();
