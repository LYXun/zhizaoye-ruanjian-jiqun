/* 子系统建设总纲工作台：每建一个子系统所需资料（11 阶段）/ 项目管理文件夹 / 门禁与周期 */
(function () {
  const PM = window.MFG_PM || {};
  const stages = PM.stages || [], projects = PM.projects || [], st = PM.stats || {};
  const hp = O.hashParams();
  const tag = (t, c) => `<span class="tag ${c || ''}">${O.esc(t)}</span>`;

  function exportPack(p) {
    const lines = [
      `# PM-${p.id} · ${p.name}（${p.abbr}）子系统建设总纲`, '',
      `> 项目文件夹：\`${p.folder}/\` · 阶段 ${stages.length} 个 · 门禁 G0~G8 · 参考基线`, '',
      '## 1. 已知登记信息',
      `- 系统标识：${p.id} · ${p.name}（${p.abbr}）`,
      `- 层级 / 大类：${p.layer} ${p.layer_name} / ${p.category} ${p.category_name}`,
      `- 优先级 / Wave：${p.priority} / ${p.wave}`,
      `- 归口部门：${p.owner} · 部署形态：${p.deploy}`,
      `- 参考周期：${p.weeks} · 预算量级：${p.budget}`,
      `- 规模：上游 ${p.upstream.length} / 下游 ${p.downstream.length} · 接口 ${p.contracts} 条 · 主数据对象 ${p.data_objects.length} 个 · KPI ${p.kpis.length} 个 · 标准 ${p.standards.length} 项`,
      `- 业务知识档案：\`systems/${p.id}/README.md\``, '',
      '## 2. 十一阶段资料清单（你的 8 项 + 3 项补充）',
      '| 阶段 | 名称 | 来源 | 主责 | 审批 | 门禁 | 周期基线 | 必备交付物 | 资料目录 |',
      '|---|---|---|---|---|---|---|---|---|'
    ];
    stages.forEach(s => lines.push(`| ${s.code} | ${s.name} | ${s.user_item} | ${s.primary} | ${s.approve} | ${s.gate} | ${s.cycle_rule} | ${s.outputs.join('、')} | ${p.folder}/${s.folder}/ |`));
    lines.push('', '## 3. 阶段检查表与门禁准出条件');
    stages.forEach(s => {
      lines.push(`### ${s.code} ${s.name}（${s.gate}）`);
      lines.push(`- 主责：${s.primary} · 审批：${s.approve} · 作业指导书：\`pm/stages/${s.code}-${s.name}.md\``);
      lines.push(`- 必备模板：${(s.templates || []).join('、') || '见作业指导书'}`);
      s.checklist.forEach(c => lines.push(`- [ ] ${c}`));
    });
    lines.push('', '## 4. 填写规则', '- 真实选型、服务器规格、插件清单、责任人与签字日期填写在各阶段资料卡「④ 决策与签字区」与 `pm/templates/` 正式文档中。',
      '- 未签字项保持 `<待填>` 占位；任一门禁阻断项未关闭不得进入下一阶段。',
      '- 同步规范：`pm/00-建设总纲与执行规范.md`、`pm/03-角色责任与权限分工.md`、`pm/04-任务分配与验收周期基线.md`、`pm/05-部署实施验收与复盘规范.md`、`pm/06-风险变更与问题台账.md`。');
    O.download(`PM-${p.id}-建设总纲.md`, lines.join('\n'), 'text/markdown;charset=utf-8');
    O.toast(`已导出 ${p.id} 建设总纲 Markdown`);
  }

  O.workbench({
    key: 'playbook', title: '子系统建设总纲 · 项目管理文件夹',
    desc: '建设每一个子系统前必须备齐的 11 阶段资料（项目框架、数据库、服务器、插件、责任分工、任务分配、验收周期、部署实施验收 + 立项/复盘/治理）；与 pm/projects/ 180 套文件夹一一对应。',
    rows: projects, keyOf: r => r.id, linkParam: 'sys', exportBase: 'pm-playbook',
    placeholder: '搜索系统编号 / 名称 / 缩写 / 部门 / 阶段…',
    searchText: r => [r.id, r.name, r.abbr, r.category_name, r.layer, r.owner, r.wave, r.folder,
      stages.map(s => s.name + s.outputs.join('')).join(' ')].join(' '),
    chips: () => [
      { value: 'P0', label: 'P0 必建（21）' },
      { value: 'HAS_IF', label: '接口 ≥ 10 条' },
      { value: 'HAS_OBJ', label: '自备主数据对象' }
    ],
    chipMatch: (r, c) => c === 'P0' ? r.priority === 'P0'
      : c === 'HAS_IF' ? r.contracts >= 10 : r.owned_objects > 0,
    selects: [
      { id: 'prio', label: '优先级', value: r => r.priority },
      { id: 'wave', label: 'Wave', value: r => r.wave },
      { id: 'cat', label: '大类', value: r => r.category_name }
    ],
    summary: () => [
      ['子系统项目文件夹', st.systems || projects.length],
      ['阶段目录', st.stage_dirs || 1980],
      ['自动生成资料卡', st.files || 2160],
      ['填写模板', st.templates || 13],
      ['门禁检查项', st.checklist_items || 0]
    ],
    rowTitle: r => `${O.esc(r.id)} ${O.esc(r.name)}（${O.esc(r.abbr)}）`,
    rowSub: r => `${O.esc(r.category_name)} · ${O.esc(r.owner)} · 接口 ${r.contracts} · ${O.esc(r.wave)}`,
    rowTags: r => tag(r.priority, r.priority === 'P0' ? 'red' : r.priority === 'P1' ? 'amber' : 'gray') +
      (r.owned_objects > 0 ? tag(`主责对象 ${r.owned_objects}`, 'cyan') : ''),
    mdHead: ['系统', '名称', '优先级', 'Wave', '归口部门', '参考周期', '接口', '项目文件夹'],
    mdRow: r => [r.id, r.name, r.priority, r.wave, r.owner, r.weeks, r.contracts, r.folder],
    detail(r) {
      const activeStage = hp.stage && stages.find(s => s.code === hp.stage);
      const rowsHtml = stages.map(s => {
        const on = activeStage && activeStage.code === s.code;
        return `<tr ${on ? 'style="background:rgba(245,158,11,.10)"' : ''}>
          <td><b>${O.esc(s.code)}</b></td>
          <td>${O.esc(s.name)} <span class="small dim">(${s.user_item.indexOf('补充') === 0 ? '补充' : '你的第 ' + O.esc(s.user_item) + ' 项'})</span></td>
          <td>${O.esc(s.primary)}</td>
          <td>${tag(s.gate, 'amber')}</td>
          <td class="small muted">${O.esc(s.cycle_rule)}</td>
          <td class="small">${s.outputs.map(o => O.esc(o)).join('、')}</td>
          <td class="small mono">${O.esc(s.folder)}/</td></tr>`;
      }).join('');
      const checks = stages.map(s => `<details ${activeStage && activeStage.code === s.code ? 'open' : ''}>
        <summary><b>${O.esc(s.code)} ${O.esc(s.name)}</b> · ${O.esc(s.gate)} · ${s.checklist.length} 项 · ${O.esc(s.primary)}</summary>
        <ul class="clean small">${s.checklist.map(c => `<li>${O.esc(c)}</li>`).join('')}
          <li class="dim">模板：${(s.templates || []).map(t => '<code>' + O.esc(t) + '</code>').join('、') || '见指导书'}</li></ul></details>`).join('');
      return O.kv([
        ['项目文件夹', `<code>${O.esc(r.folder)}/</code>（11 阶段目录 + 11 份阶段资料卡 + 1 份项目 README）`],
        ['已知登记信息', `${O.esc(r.layer)} ${O.esc(r.layer_name)} · ${O.esc(r.category_name)} · ${O.esc(r.deploy)} · ${O.esc(r.weeks)}`],
        ['建设优先级', tag(r.priority, r.priority === 'P0' ? 'red' : 'amber') + ' ' + O.esc(r.wave) + ' · ' + O.esc(r.owner)],
        ['依赖与数据规模', `上游 ${r.upstream.length} / 下游 ${r.downstream.length} · 接口 ${r.contracts} 条 · 自备主数据 ${r.owned_objects} 个 · 链路步骤 ${r.chain_steps}`],
        ['KPI / 标准', `${(r.kpis || []).map(k => O.esc(k)).join('、') || '—'} ／ ${(r.standards || []).map(k => O.esc(k)).join('、') || '—'}`],
        ['门禁体系', 'G0~G8（与 <code>ci/checks.yaml</code> 同源）；任一阻断项未关闭不放行']
      ]) +
        `<div style="display:flex;gap:6px;flex-wrap:wrap;margin:10px 0">
          <button class="btn sm primary" id="pmExpMd">导出该系统总纲 Markdown</button>
          <a class="btn sm" href="../docs.html#doc=pm__00-建设总纲与执行规范">总纲规范</a>
          <a class="btn sm" href="../docs.html#doc=pm__03-角色责任与权限分工">RACI 分工</a>
          <a class="btn sm" href="../docs.html#doc=pm__04-任务分配与验收周期基线">周期基线</a>
          <a class="btn sm" href="../index.html#sys=${encodeURIComponent(r.id)}">系统全景详情</a>
        </div>
        <div class="ops-section"><h4>十一阶段资料与项目管理文件夹映射</h4>
          <div class="ops-scroll"><table class="ops-table"><thead><tr>
            <th>阶段</th><th>名称与来源</th><th>主责</th><th>门禁</th><th>周期基线</th><th>必备交付物</th><th>阶段目录</th>
          </tr></thead><tbody>${rowsHtml}</tbody></table></div></div>
        <div class="ops-section"><h4>门禁准出检查表（${stages.reduce((n, s) => n + s.checklist.length, 0)} 项）</h4>${checks}</div>
        <div class="ops-section"><h4>填写与执行规则</h4>
          <p class="small muted">1. 自动派生内容（已知登记信息、必备资料、检查表）由 <code>scripts/build_pm_pack.py</code> 生成，请勿手改；<br>
          2. 真实选型/资源/责任人/签字填写在各阶段资料卡「④ 决策与签字区」与 <code>pm/templates/</code> 正式文档，重建时保留该区；<br>
          3. 模板中 <code>&lt;...&gt;</code> 占位即视为未签，不得勾选门禁通过；<br>
          4. 事项编号建议 <code>PM-${O.esc(r.id)}-S00</code> ~ <code>PM-${O.esc(r.id)}-S10</code>，关联本文件夹与门禁结论。</p></div>`;
      const btn = document.getElementById('pmExpMd');
      if (btn) btn.addEventListener('click', () => exportPack(r));
    }
  });
})();
