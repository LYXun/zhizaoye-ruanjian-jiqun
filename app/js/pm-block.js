/* 首页「子系统建设总纲」模块：11 阶段流程、资料齐套概览、直达 180 套项目管理文件夹 */
(function () {
  const PM = window.MFG_PM;
  const host = document.getElementById('pmBlock');
  if (!PM || !host) return;
  const esc = window.S.esc;
  const stages = PM.stages || [], projects = PM.projects || [], st = PM.stats || {};
  const hp = window.S.hashParams();
  let cur = stages.find(x => x.code === hp.pmStage) || stages[1] || stages[0];

  function stageCard(s) {
    const badge = s.user_item === '补充（前置）' || s.user_item === '补充（闭环）' || s.user_item === '补充（全程）'
      ? '<span class="user add">补充</span>'
      : `<span class="user">你的第 ${s.user_item} 项</span>`;
    return `<div class="pm-stage ${cur.code === s.code ? 'on' : ''}" data-code="${s.code}" tabindex="0" role="button">
      ${badge}<div class="code">${esc(s.code)} · ${esc(s.gate)}</div>
      <div class="nm">${esc(s.name)}</div>
      <div class="meta">主责 ${esc(s.primary)}<br>${esc(s.cycle_rule)}</div></div>`;
  }

  function detail(s) {
    return `<div class="pm-detail" id="pmStageDetail">
      <h3>${esc(s.code)} · ${esc(s.name)} <span class="dim small" style="font-weight:400">｜ 门禁 ${esc(s.gate)} · 审批 ${esc(s.approve)} · 周期 ${esc(s.cycle_rule)}</span></h3>
      <p class="small muted" style="margin:0 0 8px">${esc(s.purpose)}</p>
      <div class="cols">
        <div><h4>必备交付物</h4><ul class="clean">${s.outputs.map(o => `<li><code>${esc(o)}</code></li>`).join('')}</ul></div>
        <div><h4>填写模板与输入</h4><ul class="clean">
          ${s.templates.map(t => `<li><code>${esc(t)}</code></li>`).join('')}
          ${s.inputs.slice(0, 3).map(t => `<li class="dim">输入：<code>${esc(t)}</code></li>`).join('')}
        </ul></div>
        <div><h4>准出检查（${s.checklist.length} 项）</h4><ul class="clean">${s.checklist.map(c => `<li>${esc(c)}</li>`).join('')}</ul></div>
      </div>
      <div style="margin-top:8px"><a class="btn sm" href="docs.html#doc=pm__stages__${esc(s.code)}-${encodeURIComponent(s.name)}">阅读 ${esc(s.code)} 作业指导书 →</a>
        <span class="small dim" style="margin-left:8px">项目文件夹：<code>pm/projects/&lt;ID&gt;-&lt;名称&gt;/${esc(s.folder)}/</code></span></div>
    </div>`;
  }

  function render() {
    host.innerHTML = `
      <div class="pm-head">
        <div><h2>子系统建设总纲 · 从立项到上线复盘的完整资料流程</h2>
          <p class="pm-sub">你提出的 8 项作为主干，补充立项范围、运维复盘与全程治理，共 11 阶段；每套子系统都有独立项目管理文件夹，可直接照此施工。</p></div>
        <span class="spacer"></span>
        <div class="pm-stats">
          <div class="stat"><b>${st.systems || 180}</b><span>套项目文件夹</span></div>
          <div class="stat"><b>${st.stage_dirs || 1980}</b><span>阶段目录</span></div>
          <div class="stat"><b>${st.files || 2160}</b><span>资料卡文件</span></div>
          <div class="stat"><b>${st.templates || 13}</b><span>填写模板</span></div>
          <div class="stat"><b>${st.checklist_items || 0}</b><span>门禁检查项</span></div>
        </div>
      </div>
      <div class="pm-flow">${stages.map(stageCard).join('')}</div>
      ${detail(cur)}
      <div class="pm-quick">
        <b class="small">选定子系统：</b>
        <select id="pmSysSel" aria-label="选择子系统">${projects.map(p =>
          `<option value="${esc(p.id)}" ${hp.sys === p.id ? 'selected' : ''}>${esc(p.id)} · ${esc(p.name)}（${esc(p.abbr)}）[${esc(p.priority)}]</option>`).join('')}</select>
        <button class="btn sm primary" id="pmGo">打开该子系统建设总纲 →</button>
        <button class="btn sm" id="pmMd">导出该系统总纲 Markdown</button>
        <a class="btn sm primary" href="blueprint.html">建设方案与资料包中心 →</a>
        <a class="btn sm" href="docs.html#doc=pm__README">总纲规范</a>
        <a class="btn sm" href="docs.html#doc=pm__projects___INDEX">180 套文件夹索引</a>
      </div>`;

    window.S.qsa('#pmBlock .pm-stage').forEach(el => {
      const act = () => { cur = stages.find(x => x.code === el.dataset.code); render(); };
      el.addEventListener('click', act);
      el.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(); } });
    });
    const go = () => {
      const id = document.getElementById('pmSysSel').value;
      location.href = 'ops/playbook.html#sys=' + encodeURIComponent(id);
    };
    document.getElementById('pmGo').addEventListener('click', go);
    document.getElementById('pmSysSel').addEventListener('change', e => {
      const id = e.target.value;
      history.replaceState(null, '', '#sys=' + encodeURIComponent(id) + '&pmStage=' + cur.code);
    });
    document.getElementById('pmMd').addEventListener('click', () => {
      const p = projects.find(x => x.id === document.getElementById('pmSysSel').value);
      if (!p) return;
      const lines = [`# ${p.id} ${p.name}（${p.abbr}）· 子系统建设总纲`, '',
        `> 导出自离线面板 · 项目文件夹 \`${p.folder}/\` · 阶段门禁 G0~G8`, '',
        '## 已知登记信息', `- 层级：${p.layer} ${p.layer_name} · 大类：${p.category} ${p.category_name}`,
        `- 优先级：${p.priority} · ${p.wave} · 归口：${p.owner}`,
        `- 部署形态：${p.deploy} · 参考周期：${p.weeks} · 预算量级：${p.budget}`,
        `- 上下游：${p.upstream.length} / ${p.downstream.length} · 接口 ${p.contracts} 条 · 对象 ${p.data_objects.length} 个 · KPI ${p.kpis.length} 个 · 标准 ${p.standards.length} 项`, '',
        '## 十一阶段资料与门禁', '| 阶段 | 名称 | 主责 | 门禁 | 周期基线 | 必备交付物 | 项目目录 |',
        '|---|---|---|---|---|---|---|'];
      stages.forEach(s => lines.push(`| ${s.code} | ${s.name} | ${s.primary} | ${s.gate} | ${s.cycle_rule} | ${s.outputs.join('、')} | ${p.folder}/${s.folder}/ |`));
      lines.push('', '## 门禁检查项清单');
      stages.forEach(s => { lines.push(`### ${s.code} ${s.name}（${s.gate}）`); s.checklist.forEach(c => lines.push(`- [ ] ${c}`)); });
      window.S.download(`PM-${p.id}-建设总纲.md`, lines.join('\n'), 'text/markdown;charset=utf-8');
      window.S.toast(`已导出 ${p.id} 建设总纲 Markdown`);
    });
  }
  render();
})();
