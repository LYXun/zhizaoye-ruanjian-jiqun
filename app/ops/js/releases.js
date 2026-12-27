/* 发布与回退 · G0~G8 门禁 / Wave 进度 / 回退预案（#wave=0） */
(function () {
  const D = O.data(), waves = D.release_waves || [], gates = D.gates || [];
  const tag = (t, c) => `<span class="tag ${c}">${O.esc(t)}</span>`;

  O.workbench({
    key: 'releases', title: '发布与回退',
    desc: 'Wave 0~3 实施节奏、G0~G8 阻断式质量门禁与回退预案。门禁唯一定义在 ci/checks.yaml；任一 blocking=true 项失败即阻断合并与发布。',
    rows: waves, keyOf: r => r.wave, linkParam: 'wave', exportBase: 'releases-and-gates',
    placeholder: '搜索 Wave / 任务包 / 门禁…',
    searchText: r => [r.wave, r.name, r.tasks, r.gate, r.status].join(' '),
    chips: () => [], selects: [],
    summary: () => [
      ['Wave 阶段', waves.length], ['阻断门禁', gates.length],
      ['流水线引擎', 'GitHub Actions / GitLab CI'], ['当前巡检', 'ERROR 0 · PASS 16']
    ],
    rowTitle: r => `Wave ${r.wave} · ${O.esc(r.name)}`,
    rowSub: r => `${r.tasks} · 放行门禁 ${r.gate}`,
    rowTags: r => tag(r.status, r.wave === '0' ? 'amber' : 'gray'),
    mdHead: ['Wave', '名称', '任务包', '门禁', '状态'],
    mdRow: r => ['Wave ' + r.wave, r.name, r.tasks, r.gate, r.status],
    detail(r) {
      const gateIds = (r.gate || '').split('~');
      const lo = parseInt(gateIds[0].replace(/\D/g, ''), 10) || 0;
      const hi = parseInt((gateIds[1] || gateIds[0]).replace(/\D/g, ''), 10) || lo;
      const applicable = gates.filter(g => {
        const n = parseInt(g.id.replace(/\D/g, ''), 10);
        return n >= lo && n <= hi;
      });
      return O.kv([
        ['阶段', `<b>Wave ${O.esc(r.wave)} · ${O.esc(r.name)}</b>`],
        ['任务包', `<span class="mono">${O.esc(r.tasks)}</span>`],
        ['放行门禁', O.esc(r.gate)], ['状态', tag(r.status, 'amber')]
      ]) +
        `<div class="ops-section"><h4>适用门禁检查项（${applicable.length}）</h4>
          ${applicable.map(g => `<p class="small"><b>${O.esc(g.id)} ${O.esc(g.name)}</b>${g.blocking ? tag('BLOCKING', 'red') : ''}
            <br><span class="muted">${(g.checks || []).map(c => '• ' + O.esc(c)).join('<br>')}</span></p>`).join('')}</div>
        <div class="ops-section"><h4>回退预案（ADR-0004 / 17 节）</h4>
          <p class="small muted">1. 发布前打不可变镜像标签与数据库迁移版本；<br>
          2. 回滚顺序：流量切回上一版本 → 应用回退 → 数据库向下迁移（仅允许兼容变更）→ 事件重放与对账；<br>
          3. 触发条件：ERROR &gt; 0、核心契约负向用例失败、越权用例通过率 &lt; 100%、SLO 连续违约；<br>
          4. 审计留痕：发布/回退均写入 <code>sec.sec_audit_event</code>；<br>
          5. 故障处置模板：<code>skeleton/templates/runbooks/incident.md</code>。</p></div>`;
    }
  });
})();
