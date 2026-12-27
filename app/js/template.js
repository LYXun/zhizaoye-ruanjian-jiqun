/* M3-01 示范版本验收中心：示范应用 / 模板定位 / 11 阶段门禁 / API 与工程 / 验收与复制 */
(function () {
  const T = window.MFG_TEMPLATE || {};
  const S = window.S;
  const esc = S.esc;
  const hp = S.hashParams();
  const views = [['demo', '示范应用'], ['overview', '模板定位'], ['stages', '十一阶段与门禁'],
                 ['api', '接口与工程'], ['accept', '验收与复制']];
  const state = { view: views.some(v => v[0] === hp.view) ? hp.view : 'demo' };
  S.nav('template');
  const root = document.getElementById('tpApp');
  const sys = T.system || {};
  const ver = T.verification || {};
  const st = T.stats || {};
  const demo = T.demo || {};
  const demoUrl = demo.url || 'http://127.0.0.1:22079/';

  function setHash(patch) {
    const h = Object.assign({}, S.hashParams(), patch);
    history.replaceState(null, '', '#' + Object.entries(h).map(([k, v]) => k + '=' + encodeURIComponent(v)).join('&'));
  }

  function hero() {
    const approved = !!T.approved_for_batch;
    const total = (ver.passed || 0) + (ver.failed || 0);
    return `<section class="bp-hero">
      <div class="bp-eyebrow">DEMO SUBSYSTEM · ${esc(sys.id)} · PORT ${esc(sys.port)} · v${esc(T.version)}</div>
      <h1>先把一个子系统，做成<em>示范版本</em><br>再建设全部 180 个子系统</h1>
      <p class="bp-lead">以 ${esc(sys.name)}（${esc(sys.abbr)}）为首个实建示范：可操作 Web 应用、SQLite 持久化、工序级报工、质检联动异常与跨工单批次谱系，全链路走通「总纲资料 → 工程 → 数据 → 接口 → 界面 → 测试 → 部署 → 验收」。示范验收同意前，不启动其余 179 个子系统。</p>
      <div class="bp-metrics">
        <div class="bp-metric"><b>${esc(sys.port)}</b><span>专属五位数端口</span></div>
        <div class="bp-metric"><b>${esc(st.endpoints || 0)}</b><span>可运行 API</span></div>
        <div class="bp-metric"><b>${esc(ver.passed || 0)}/${esc(total)}</b><span>示范验收通过</span></div>
        <div class="bp-metric"><b>${esc(st.stages || 11)}</b><span>建设阶段 / 门禁</span></div>
        <div class="bp-metric"><b>${esc(st.manual_signoffs || 4)}</b><span>待人工签字项</span></div>
      </div>
    </section>
    <div class="tp-banner">
      <div><h3>${approved ? '示范已获验收同意 · 可启动全量建设' : '示范版本已完成 · 等待用户验收同意'}</h3>
        <p>${approved
          ? '按 pm/00-建设总纲与执行规范.md 的 G0→G1→G2→G3→G6→G7→G8 顺序门禁推进其余 179 个子系统。'
          : '当前仅完成 M3-01 一个子系统的示范实建与自动化自检；企业真实预算、排期、组织与签字保持 &lt;待填&gt;，等待你验收确认。'}</p></div>
      <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
        <span class="tp-status ${approved ? 'ok' : ''}">${approved ? '已同意批量建设' : '待验收签字'}</span>
        <a class="btn sm primary" href="${esc(demoUrl)}" target="_blank">打开示范应用 ↗</a>
        <a class="btn sm" href="../pm/projects/M3-01-制造执行系统/模板验收清单.md">验收清单</a>
        <button type="button" class="btn sm" id="tpExport">导出验收摘要</button>
      </div>
    </div>
    <div class="bp-seg" id="tpSeg">${views.map(([k, label]) =>
      `<button type="button" data-view="${k}" class="${state.view === k ? 'on' : ''}">${esc(label)}</button>`).join('')}</div>`;
  }

  function renderDemo() {
    return hero() +
      `<h2 class="bp-section-title">可操作示范应用</h2>
       <p class="bp-section-sub">独立运行于五位数端口 ${esc(sys.port)}，与前台验收中心分开部署；页面所有读写均调用真实 API，并在底部实时展示契约头、幂等键与 trace_id。</p>
       <div class="tp-two">
         <div class="tp-rule"><h3>运行入口</h3><ul>
           <li><a href="${esc(demoUrl)}" target="_blank"><b>${esc(demoUrl)}</b> ↗</a>（总览 / 工单 / 报工质检 / 批次追溯 / 异常审计）</li>
           <li><a href="${esc(demoUrl)}docs" target="_blank">OpenAPI 文档</a> · <a href="http://127.0.0.1:20010/api/m3-01/docs" target="_blank">同源站点挂载</a></li>
           <li>示范种子：<code class="tp-code">${esc(demo.seed_source || '')}</code></li>
           <li>演示库：<code class="tp-code">${esc(demo.storage || '')}</code>（WAL，重启不丢；一键复位恢复种子）</li>
         </ul></div>
         <div class="tp-rule"><h3>运行态边界</h3><ul>
           <li>演示运行态：${esc(demo.runtime || 'SQLite 合成种子')}</li>
           <li>生产目标：PostgreSQL 16 + TimescaleDB（<code>db/ddl.sql</code> / ADR-0002）</li>
           <li>演示令牌：仅本机 dev/test 签发 DEV 占位令牌；prod 禁用</li>
           <li>全量合成数据，不涉及真实企业人员、合同与内网地址</li>
         </ul></div>
       </div>
       <h2 class="bp-section-title" style="margin-top:38px">四步演示剧本</h2>
       <p class="bp-section-sub">在示范应用右上角点「演示剧本」可一键执行，每一步都走真实 API 并写入 append-only 审计。</p>
       <div class="bp-grid">${(demo.scenario || []).map(s =>
         `<div class="bp-card"><span class="bp-tag">STEP 0${esc(s.step)}</span><h3>${esc(s.title)}</h3><p>${esc(s.desc)}</p>
          <p style="margin:10px 0 0"><code class="tp-code">${esc(s.api)}</code></p></div>`).join('')}</div>
       <h2 class="bp-section-title" style="margin-top:38px">示范能力亮点</h2>
       <div class="tp-rule"><ul>${(demo.highlights || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>`;
  }

  function renderOverview() {
    const arch = T.architecture || {};
    return hero() +
      `<h2 class="bp-section-title">为什么选 ${esc(sys.id)} 做首个示范</h2>
       <p class="bp-section-sub">${esc(sys.priority)} / ${esc(sys.wave)} / ${esc(sys.isa95)} · 在 180 个子系统中业务密度与工程约束覆盖面最具代表性。</p>
       <div class="bp-grid">${(T.selection_reasons || []).map((r, i) =>
         `<div class="bp-card"><span class="bp-tag">理由 0${i + 1}</span><h3>${i === 0 ? '核心业务代表性' : i === 1 ? '全栈约束可验证' : i === 2 ? '集成场景最完整' : '端口与资料齐套'}</h3><p>${esc(r)}</p></div>`).join('')}</div>
       <h2 class="bp-section-title" style="margin-top:38px">工程与治理基线</h2>
       <p class="bp-section-sub">与 ADR-0001~0009、ci/checks.yaml、pm/00 总纲同源，不留第二套口径。</p>
       <div class="tp-two">
         <div class="tp-rule"><h3>技术栈与服务粒度</h3><ul>
           <li>参考栈：${esc(arch.reference_stack || '')}</li>
           <li>粒度边界：${esc(arch.granularity || '')}</li>
           <li>可观测性：${esc(arch.observability || '')}</li>
         </ul></div>
         <div class="tp-rule"><h3>横切强制约束</h3><ul>
           <li>鉴权默认：${esc(arch.auth_default || '')}</li>
           <li>幂等：${esc(arch.idempotency || '')}</li>
           <li>并发：${esc(arch.concurrency || '')}</li>
           <li>审计：${esc(arch.audit || '')}</li>
         </ul></div>
       </div>
       <h2 class="bp-section-title" style="margin-top:38px">上下游与链路</h2>
       <div class="tp-two">
         <div class="bp-rule"><h3>上游 ${(sys.upstream || []).length} 个 / 下游 ${(sys.downstream || []).length} 个</h3><ul>
           <li>上游：<code class="tp-code">${esc((sys.upstream || []).join(' · '))}</code></li>
           <li>下游：<code class="tp-code">${esc((sys.downstream || []).join(' · '))}</code></li>
           <li>业务链路：${esc((sys.chains || []).join(' / '))}</li>
         </ul></div>
         <div class="tp-rule"><h3>直达资料与运行入口</h3><ul>
           <li><a href="${esc(demoUrl)}" target="_blank">示范应用 ↗</a> · <a href="../subsystems/M3-01/README.md">示范工程 README</a></li>
           <li><a href="../subsystems/M3-01/template.yaml">template.yaml（单一事实源）</a></li>
           <li><a href="../subsystems/M3-01/docs/模板验收标准与复制规范.md">验收标准与复制规范</a></li>
           <li><a href="../pm/projects/M3-01-制造执行系统/README.md">项目管理文件夹（11 阶段）</a></li>
           <li><a href="${esc(demoUrl)}docs" target="_blank">独立服务 OpenAPI</a> · <a href="${esc(demoUrl)}v1/template/meta" target="_blank">运行态元数据</a></li>
         </ul></div>
       </div>`;
  }

  function renderStages() {
    return hero() +
      `<h2 class="bp-section-title">十一阶段实建对照</h2>
       <p class="bp-section-sub">蓝色为示范版本已实建部分，橙色为企业真实决策仍需人工签字部分；未签不得放行下一门禁。</p>
       <div class="bp-table-wrap"><table class="bp-table"><thead><tr>
         <th style="width:76px">阶段</th><th style="width:190px">名称</th><th style="width:90px">门禁</th>
         <th style="width:110px">主责</th><th>示范已实建</th><th>待人工确认</th>
       </tr></thead><tbody>${(T.stages || []).map(s => `<tr>
         <td><span class="port">${esc(s.code)}</span></td>
         <td><span class="nm">${esc(s.name)}</span></td>
         <td><span class="bp-pill p1">${esc(s.gate)}</span></td>
         <td class="sid">${esc(s.primary)}</td>
         <td>${esc(s.built)}</td>
         <td><span class="tp-check wait">待签</span> ${esc(s.manual)}</td>
       </tr>`).join('')}</tbody></table></div>
       <p class="bp-note">顺序门禁：G0 → G1 → G2 → G3 → G6 → G7 → G8；S04/S05/S06/S10 可与 S02/S03 并行。项目管理文件夹：<a href="../pm/projects/M3-01-制造执行系统/README.md">pm/projects/M3-01-制造执行系统/</a></p>`;
  }

  function renderApi() {
    return hero() +
      `<h2 class="bp-section-title">可运行接口（${(T.api_endpoints || []).length} 项）</h2>
       <p class="bp-section-sub">独立实例端口 ${esc(sys.port)}，同源站点挂载 ${esc(sys.site_mount || '/api/m3-01')}；写接口强制鉴权 + IF-NNNN 契约头 + Idempotency-Key。</p>
       <div class="bp-table-wrap"><table class="bp-table"><thead><tr>
         <th style="width:80px">方法</th><th style="width:300px">路径</th><th>说明</th><th style="width:100px">鉴权</th>
       </tr></thead><tbody>${(T.api_endpoints || []).map(a => `<tr>
         <td><span class="tp-method">${esc(a.method)}</span></td>
         <td><code class="tp-code">${esc(a.path)}</code></td>
         <td>${esc(a.desc)}</td>
         <td>${a.auth ? '<span class="tp-check wait">DENY 默认</span>' : '<span class="tp-check">开放/探针</span>'}</td>
       </tr>`).join('')}</tbody></table></div>
       <h2 class="bp-section-title" style="margin-top:38px">工程分层与复制边界</h2>
       <div class="tp-two">
         <div class="tp-rule"><h3>骨架层（复制时保留）</h3><ul>
           <li><code>app/main.py</code>：默认 DENY / 幂等 / 契约头 / 乐观锁 / envelope / 审计 / 探针</li>
           <li><code>deploy/start.py</code>：${esc(sys.port)} 五位数端口独立启动器</li>
           <li><code>config/</code>：base + dev/test/staging/prod 四环境，零明文凭据</li>
         </ul></div>
         <div class="tp-rule"><h3>业务与示范层（复制时替换）</h3><ul>
           <li><code>app/domain.py + app/m3_01_storage.py</code>：工单/工序/报工/质检/异常/追溯/指标与 SQLite 演示仓储</li>
           <li><code>db/demo_seed.yaml</code>：3 产线 / 8 工单 / 5 批次合成场景</li>
           <li><code>web/</code>：Apple 简约示范前端（调用真实 API）</li>
           <li><code>tests/test_template.py</code>：示范验收测试（已纳入 scripts/run_tests.py）</li>
         </ul></div>
       </div>`;
  }

  function renderAccept() {
    const items = ver.items || [];
    const checks = T.acceptance_checks || {};
    const autoList = items.length ? items : (checks.automated || []).map(x => ({ name: x, status: 'pending' }));
    return hero() +
      `<h2 class="bp-section-title">自动化验收自检</h2>
       <p class="bp-section-sub">检测时间：${esc(ver.checked_at || '<待执行>')} · 通过 ${esc(ver.passed || 0)} / 失败 ${esc(ver.failed || 0)} · 结果源 <code class="tp-code">subsystems/M3-01/docs/模板验收结果.json</code></p>
       <div class="tp-rule" style="margin-bottom:30px"><ul class="tp-list" style="padding-left:0">${autoList.map(x => {
         const ok = x.status === 'pass';
         const badge = ok ? '<span class="tp-check">通过</span>' :
           x.status === 'fail' ? '<span class="tp-check fail">失败</span>' : '<span class="tp-check wait">待执行</span>';
         return `<li style="padding-left:0;display:flex;gap:10px;align-items:baseline">${badge}<span>${esc(x.name || x)}${x.detail ? ' · ' + esc(x.detail) : ''}</span></li>`;
       }).join('')}</ul></div>
       <h2 class="bp-section-title">人工签字待办（不得代签）</h2>
       <p class="bp-section-sub">企业真实组织、预算、排期、资源规格与主数据签字保持 &lt;待填&gt;；写入 <a href="../pm/projects/M3-01-制造执行系统/模板验收清单.md">模板验收清单.md 第 ④ 区</a>（重建时保护）。</p>
       <div class="tp-rule" style="margin-bottom:30px"><ul class="tp-list">${(checks.manual_signoff || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>
       <h2 class="bp-section-title">复制到其余 179 个子系统的规则</h2>
       <p class="bp-section-sub">把 M3-01 示范版本作为唯一基线：只改事实源与业务域层，不复制端口与业务数据。</p>
       <div class="tp-two">
         <div class="tp-rule"><h3>必须替换</h3><ul>${(T.copy_rules?.replace || []).map(x => `<li><code>${esc(x)}</code></li>`).join('')}</ul></div>
         <div class="tp-rule"><h3>必须保持</h3><ul>${(T.copy_rules?.keep || []).map(x => `<li><code>${esc(x)}</code></li>`).join('')}</ul></div>
         <div class="tp-rule"><h3>按单一事实源适配</h3><ul>${(T.copy_rules?.adapt || []).map(x => `<li><code>${esc(x)}</code></li>`).join('')}</ul></div>
         <div class="tp-rule"><h3>禁止事项</h3><ul>${(T.copy_rules?.forbid || []).map(x => `<li><code>${esc(x)}</code></li>`).join('')}</ul></div>
       </div>`;
  }

  function exportSummary() {
    const lines = [
      '# M3-01 示范版本验收摘要', '',
      `- 版本：${T.version} · 状态：${T.status} · 允许批量建设：${T.approved_for_batch}`,
      `- 系统：${sys.id} ${sys.name}（${sys.abbr}）· 端口 ${sys.port} · 契约 ${sys.contract_id}`,
      `- 示范应用：${demoUrl} · 种子 ${demo.version || ''}`,
      `- 自动化验收：通过 ${ver.passed || 0} / 失败 ${ver.failed || 0} · 检测时间 ${ver.checked_at || '<待执行>'}`,
      '', '## 自动化项', '',
      ...(ver.items || []).map(x => `- [${x.status === 'pass' ? 'x' : ' '}] ${x.name}${x.detail ? '：' + x.detail : ''}`),
      '', '## 人工签字', '',
      ...(T.acceptance_checks?.manual_signoff || []).map(x => `- [ ] ${x}`),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'M3-01-示范版本验收摘要.md';
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    S.toast('已导出示范版本验收摘要 Markdown');
  }

  function render() {
    const fn = { demo: renderDemo, overview: renderOverview, stages: renderStages,
                 api: renderApi, accept: renderAccept }[state.view];
    root.innerHTML = fn();
    S.qsa('#tpSeg button').forEach(btn => btn.addEventListener('click', () => {
      state.view = btn.dataset.view; setHash({ view: state.view }); render();
    }));
    const exp = document.getElementById('tpExport');
    if (exp) exp.addEventListener('click', exportSummary);
  }
  render();
})();
