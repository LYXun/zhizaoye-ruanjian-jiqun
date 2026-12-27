/* 运行总览 · 12 域 / P0 / 契约激活率 / Wave 进度（#env=dev） */
(function () {
  const D = O.data();
  const hp = O.hashParams();
  const env = ['dev', 'test', 'staging', 'prod'].includes(hp.env) ? hp.env : 'dev';
  O.nav('overview');
  const domains = D.domains || [], contracts = D.contracts || [];
  const active = contracts.filter(c => c.status === 'ACTIVE').length;
  const sys = D.systems || [];
  const p0 = D.p0_ids || [];
  const tag = (t, c) => `<span class="tag ${c}">${O.esc(t)}</span>`;

  const domainRows = domains.map(d => [
    `<a href="../index.html">${O.esc(d.code)} ${O.esc(d.name)}</a>`,
    d.total, d.p0,
    Object.entries(d.status || {}).map(([k, v]) => `${O.esc(k)} ${v}`).join(' / ') || '—'
  ]);
  const topRows = (D.top_fanout || []).map((x, i) => [
    i + 1, `<a href="../index.html#sys=${encodeURIComponent(x.system)}">${O.esc(x.system)}</a>`, x.count
  ]);
  const waveRows = (D.release_waves || []).map(w => [
    'Wave ' + w.wave, O.esc(w.name), O.esc(w.tasks), O.esc(w.gate), tag(w.status, w.wave === '0' ? 'amber' : 'gray')
  ]);
  const p0Tags = p0.map(id => {
    const s = sys.find(x => x.id === id);
    return `<a class="chip" href="../index.html#sys=${encodeURIComponent(id)}">${O.esc(id)} ${O.esc(s ? s.name : '')}</a>`;
  }).join('');

  document.getElementById('opsapp').innerHTML = `
    <div class="hero"><h1>运行总览 <em>Control Plane</em></h1>
      <p>集群工程骨架 Wave 0 运行态视图：按 12 业务域展示系统登记、P0 范围、契约基线、门禁与 Wave 进度。当前展示参考环境与离线快照，不代表实时生产指标。</p>
      <div class="ops-note">${O.esc(D.meta && D.meta.notice || '')} · 环境：<b class="mono">${O.esc(env)}</b>（配置层 <code>config/${O.esc(env)}.yaml</code>）</div>
      <div class="hero stats">
        <div class="stat"><b>${sys.length}</b><span>登记系统</span></div>
        <div class="stat"><b>${p0.length}</b><span>P0 必建</span></div>
        <div class="stat"><b>${contracts.length}</b><span>IF 契约登记</span></div>
        <div class="stat"><b>${active}</b><span>已激活契约</span></div>
        <div class="stat"><b>${(D.objects || []).length}</b><span>主数据对象</span></div>
        <div class="stat"><b>${(D.kpis || []).length} / ${(D.standards || []).length}</b><span>KPI / 标准</span></div>
        <div class="stat"><b>0</b><span>采集告警（离线）</span></div>
      </div>
      <div class="ops-bar"><span class="muted small">切换环境深链：</span>
        ${['dev', 'test', 'staging', 'prod'].map(e => `<a class="chip ${e === env ? 'on' : ''}" href="#env=${e}">${e}</a>`).join('')}
        <span class="spacer"></span><button class="btn sm" id="ovExp">导出总览快照 JSON</button></div>
    </div>
    <div class="panel"><h2 class="sec">12 业务域登记健康度</h2>
      <p class="small muted">健康度为登记态分布（系统数 / P0 数 / 项目状态分布）；真实服务健康与告警需在线环境接入 API 后展示。</p>
      ${O.table(['业务域', '系统数', 'P0', '项目状态分布'], domainRows)}</div>
    <div class="grid g2" style="margin-top:14px">
      <div class="panel"><h2 class="sec">Wave 进度与门禁</h2>${O.table(['Wave', '名称', '任务包', '门禁', '状态'], waveRows)}
        <p class="small muted" style="margin:10px 0 0">门禁定义见 <a href="releases.html">发布与回退</a> 与 <code>ci/checks.yaml</code>。</p></div>
      <div class="panel"><h2 class="sec">依赖扇出 Top 20</h2>${O.table(['#', '系统', '出向契约数'], topRows)}</div>
    </div>
    <div class="panel" style="margin-top:14px"><h2 class="sec">P0 必建系统清单（${p0.length}）</h2>
      <div class="chips">${p0Tags}</div></div>`;

  document.getElementById('ovExp').addEventListener('click', () => {
    O.download('ops-overview-' + env + '.json', JSON.stringify({
      env, meta: D.meta, domains, p0, contract_total: contracts.length,
      contract_active: active, waves: D.release_waves, top_fanout: D.top_fanout
    }, null, 2), 'application/json');
    O.toast('已导出总览快照');
  });
})();
