/* 交互实验室：OEE / 工单状态机 / 批次追溯 / BOM-MRP / 安全库存 */
(function () {
  S.nav('lab');
  const panes = ['oee', 'fsm', 'trace', 'mrp', 'ss'];
  let cur = 'oee';
  S.qsa('#labtabs .btn').forEach(b => b.addEventListener('click', () => {
    cur = b.dataset.l;
    S.qsa('#labtabs .btn').forEach(x => x.classList.toggle('on', x === b));
    panes.forEach(p => document.getElementById('lab-' + p).style.display = p === cur ? '' : 'none');
  }));
  const $ = id => document.getElementById(id);
  const num = (id, def) => { const v = parseFloat($(id).value); return isFinite(v) ? v : def; };
  const pct1 = x => (x * 100).toFixed(1) + '%';

  /* ================= OEE ================= */
  function calcOEE() {
    const plan = Math.max(1, num('oeePlan', 480)), pStop = Math.max(0, num('oeePlannedStop', 30)), down = Math.max(0, num('oeeDown', 40));
    const cycle = Math.max(0.01, num('oeeCycle', 30)), total = Math.max(0, num('oeeTotal', 0)), good = Math.min(total, Math.max(0, num('oeeGood', 0)));
    const planned = Math.max(1, plan - pStop);        // 计划运行时间
    const run = Math.max(0, planned - down);          // 实际运行时间（分钟）
    const A = Math.min(1, run / planned);
    const P = run > 0 ? Math.min(1.5, (cycle * total) / (run * 60)) : 0;
    const Q = total > 0 ? good / total : 0;
    const O = A * P * Q;
    $('oeeA').textContent = pct1(A); $('oeeP').textContent = pct1(P > 1 ? 1 : P); $('oeeQ').textContent = pct1(Q);
    $('oeeO').textContent = pct1(O); $('oeeResult').textContent = 'OEE ' + pct1(O);
    $('oeeBar').style.width = Math.min(100, O * 100) + '%';
    $('oeeFormula').innerHTML = `A = 实际运行 ${run} 分 / 计划运行 ${planned} 分<br>P = 理论节拍 ${cycle}s × ${total} 件 ÷ 运行时间 ${Math.round(run * 60)}s` + (P > 1 ? ' <span style="color:#f87171">（>100% 说明节拍标准定慢了或产量报错了，先查数据）</span>' : '') + `<br>Q = ${good} ÷ ${total}`;
    let diag;
    if (O >= 0.85) diag = '🏆 世界级水平（≥85%）。继续保持，下一步可以看换型时间（SMED）和预测性维护能否把非计划停机再压一半。';
    else if (O >= 0.65) diag = '👍 中上水平（65%~85%）。三个因子里最矮的那个就是改进抓手（看下面提示）。';
    else diag = '🚨 有明显浪费（<65%）。先别上 AI，先把「非计划停机、换型慢、来料不良」这三件事用基础管理+数据采集解决。';
    const weak = [];
    if (A < 0.85) weak.push(`时间稼动率 ${pct1(A)} 偏低 → 非计划停机 ${down} 分钟是最大头，查故障记录、换型时间、等料等待（MES 报工 + MDC 采集能直接定位）`);
    if (P < 0.90) weak.push(`性能稼动率 ${pct1(P)} 偏低 → 小停机、降速、空转多，查「理论节拍是否合理」与设备实时跑速（SCADA/MDC）`);
    if (Q < 0.98) weak.push(`良品率 ${pct1(Q)} 偏低 → 不良 ${total - good} 件，用 SPC + QMS 看是哪道工序、哪台设备、哪批料造成`);
    if (!weak.length) weak.push('三项都在高位，可以把注意力放在「换型时间」与「点检保养是否影响计划运行时间」上。');
    $('oeeDiag').innerHTML = `<b>${diag}</b><br>${weak.map(w => '· ' + w).join('<br>')}`;
  }
  ['oeePlan', 'oeePlannedStop', 'oeeDown', 'oeeCycle', 'oeeTotal', 'oeeGood'].forEach(id => $(id).addEventListener('input', calcOEE));
  calcOEE();

  /* ================= 工单状态机 ================= */
  const STATES = ['开立', '下达', '开工', '挂起', '完工', '关闭'];
  const TRANS = {
    '开立': [{ to: '下达', label: '↓ 下达派工', desc: '计划员确认工艺路线、BOM、数量、交期，把工单下发到车间/产线；对应 ERP 生产订单下达给 MES。' },
             { to: '取消', label: '× 取消', desc: '需求取消或计划重排，工单作废（已下达的不建议直接取消，要回退到 ERP 冲销）。' }],
    '下达': [{ to: '开工', label: '▶ 首件开工', desc: '产线组长按工序开工、领料、做首件检验；只有首件合格才能批量生产。' },
             { to: '取消', label: '× 取消', desc: '在未投料前允许取消，已领料需退料回库并冲减库存占用。' }],
    '开工': [{ to: '挂起', label: '⏸ 挂起（等料/设备故障/质量问题）', desc: '停机等料、设备故障或发现质量异常——注意：挂起期间工时是否计入、设备停机是否记 OEE 停机，要事先约定。' },
             { to: '完工', label: '✔ 完工报工', desc: '报工：产出数量、合格数、报废数、工时、消耗料批次。关键：必须带批次/序列号，成本与追溯才对得上。' }],
    '挂起': [{ to: '开工', label: '↩ 恢复开工', desc: '问题关闭后恢复生产；质量异常要先走 QMS 不合格品处置/8D 闭环。' },
             { to: '完工', label: '✔ 实际已完工补报', desc: '少量生产时也可能挂起后确认完工（要说明挂起原因，方便后续复盘）。' }],
    '完工': [{ to: '关闭', label: '🔒 关闭并结账', desc: '报工数量与 ERP 回传数量对平、差异（报废/超产/欠产）已确认后关闭，之后不允许再改数量——月结前必须做完。' }]
  };
  let fsmState = '开立', fsmLog = [];
  function renderFsm() {
    $('fsmStates').innerHTML = STATES.map(s => `<span class="${s === fsmState ? 'cur' : ''}">${s}</span>`).join('');
    const t = TRANS[fsmState] || [];
    $('fsmBtns').innerHTML = t.length ? t.map((x, i) => `<button class="btn ${x.to === '取消' ? 'sm' : 'primary'}" data-i="${i}">${x.label}</button>`).join('') : '<span class="dim small">已关闭：终态，不可再流转</span>';
    S.qsa('#fsmBtns button').forEach(b => b.addEventListener('click', () => {
      const tr = t[+b.dataset.i]; fsmLog.unshift(`[${fsmState} → ${tr.to}] ${tr.desc}`); fsmState = tr.to; renderFsm();
    }));
    $('fsmHint').textContent = '当前状态：' + fsmState + (t.length ? ' · 可以：' + t.map(x => x.to).join(' / ') : ' · 终态');
    $('fsmLog').innerHTML = fsmLog.map(l => `<div>${S.esc(l)}</div>`).join('') || '<span class="dim">操作日志会显示在这里…</span>';
  }
  $('fsmReset').addEventListener('click', () => { fsmState = '开立'; fsmLog = []; renderFsm(); });
  renderFsm();

  /* ================= 批次追溯 ================= */
  // 图结构：节点 + 有向边（原料/工序 → 产出），所有数据为教学虚构
  const TN = {
    'RM-2401': { type: '原材料批次', name: '冷轧钢卷 卷号 C24-1108', detail: '供应商：宝新钢业 · 炉号 H2408-07 · 入厂检验 COA 合格（C 0.08%，抗拉 385MPa）· 入库 2026-11-02 · 数量 12 吨', up: [], down: ['WIP-101'] },
    'RM-2402': { type: '原材料批次', name: '冷轧钢卷 卷号 C24-1125', detail: '供应商：宝新钢业 · 炉号 H2409-12 · 入厂检验合格 · 入库 2026-11-09 · 数量 10 吨', up: [], down: ['WIP-101'] },
    'RM-2403': { type: '原材料批次', name: '工程塑料粒料 PA66 批号 PL-1130', detail: '供应商：金发科技 · 批号 PL-1130 · 检验：熔融指数 27.8 g/10min（标准 25~30）· 入库 2026-11-12', up: [], down: ['WIP-201'] },
    'RM-2404': { type: '原材料批次', name: '永磁体批号 MG-1205', detail: '供应商：磁王新材 · 磁通量检验 CpK 1.42 · 入库 2026-11-15', up: [], down: ['WIP-301'] },
    'WIP-101': { type: '工序产出（在制/半成品）', name: '定子铁芯 批号 ST-2011', detail: '工序 OP10 冲压 · 设备 PRESS-01 · 工艺参数：冲压速度 45 次/分、模具 MD-2207 · 作业员 张伟 · 产出 1,200 件 · 首件检验合格 · 过程巡检 2 次合格', up: ['RM-2401', 'RM-2402'], down: ['WIP-301'] },
    'WIP-201': { type: '工序产出（在制/半成品）', name: '端盖 批号 CV-2022', detail: '工序 OP20 注塑 · 设备 IMM-02 · 模温 75℃、保压 45s · 作业员 李敏 · 产出 1,300 件 · 检验合格', up: ['RM-2403'], down: ['SN-0001', 'SN-0002', 'SN-0003'] },
    'WIP-301': { type: '工序产出（在制/半成品）', name: '定子组件 批号 SA-2033', detail: '工序 OP30 绕线+充磁 · 设备 WIND-01 · 绕组匝数 48、充磁电流 12A · 作业员 王强 · 产出 1,180 件', up: ['WIP-101', 'RM-2404'], down: ['SN-0001', 'SN-0002', 'SN-0003'] },
    'SN-0001': { type: '成品序列号', name: '电机总成 E100 · S/N SN-0001', detail: 'OP40 总装 · 线体 LINE-2 · 测试：绝缘耐压 OK、空载电流 1.82A · 作业员 赵磊 · 2026-11-22 · 发货客户：华东客户 A（2026-11-25）', up: ['WIP-301', 'WIP-201'], down: [] },
    'SN-0002': { type: '成品序列号', name: '电机总成 E100 · S/N SN-0002', detail: 'OP40 总装 · 线体 LINE-2 · 测试：绝缘耐压 OK、空载电流 1.86A · 作业员 赵磊 · 2026-11-22 · 发货客户：华南客户 B（2026-11-26）', up: ['WIP-301', 'WIP-201'], down: [] },
    'SN-0003': { type: '成品序列号', name: '电机总成 E100 · S/N SN-0003', detail: 'OP40 总装 · 线体 LINE-2 · 测试：空载电流 2.31A（偏高，已隔离评审）· 2026-11-22 · 未发货，库存隔离中', up: ['WIP-301', 'WIP-201'], down: [] }
  };
  const ORDER = ['RM-2401', 'RM-2402', 'RM-2403', 'RM-2404', 'WIP-101', 'WIP-201', 'WIP-301', 'SN-0001', 'SN-0002', 'SN-0003'];
  const ARROW = { '原材料批次': '⬆ 来自', '工序产出（在制/半成品）': '⋮ 加工后', '成品序列号': '➡ 最终' };
  let trSel = null, trAffected = {};
  function reach(start, key) {
    const seen = new Set([start]); const st = [start];
    while (st.length) { const n = st.pop(); (TN[n][key] || []).forEach(x => { if (!seen.has(x) && TN[x]) { seen.add(x); st.push(x); } }); }
    seen.delete(start); return seen;
  }
  function renderTrace() {
    $('traceNodes').innerHTML = ORDER.map(id => {
      const n = TN[id];
      return `<div class="tnode ${trSel === id ? 'sel' : ''} ${trAffected[id] ? 'affected' : ''}" data-id="${id}">
        <div class="t">${n.type}</div><b>${S.esc(n.name)}</b><div class="d"><span class="arrow">${ARROW[n.type] || ''}</span>${S.esc(n.detail)}</div></div>`;
    }).join('');
    S.qsa('#traceNodes .tnode').forEach(el => el.addEventListener('click', () => { trSel = el.dataset.id; trAffected = {}; renderTrace(); showTraceInfo(); }));
  }
  function showTraceInfo(extra) {
    if (!trSel) return;
    const n = TN[trSel]; const ups = Array.from(reach(trSel, 'up')), dns = Array.from(reach(trSel, 'down'));
    const mk = arr => arr.length ? arr.map(id => `<div class="small">· ${S.esc(TN[id].name)}</div>`).join('') : '<span class="dim small">—</span>';
    $('traceInfo').innerHTML = `<div class="small dim mono">${n.type}</div><h4 style="margin:2px 0 6px">${S.esc(n.name)}</h4>
      <p class="small muted">${S.esc(n.detail)}</p>
      <h3 class="sub">反向追溯（它由什么组成）· ${ups.length}</h3>${mk(ups)}
      <h3 class="sub">正向追溯（它流向了哪里）· ${dns.length}</h3>${mk(dns)}
      ${extra || ''}
      <div class="callout cyan small" style="margin-top:10px">追溯的底层靠三个东西：<b>批次/序列号</b>绑定、<b>工序与设备</b>记录、<b>时间戳</b>对齐。少一样，追溯链就断——这也是 MES + WMS + QMS 必须打通的原因。</div>`;
  }
  $('trBack').addEventListener('click', () => { trSel = 'SN-0002'; trAffected = {}; renderTrace(); showTraceInfo(); });
  $('trFwd').addEventListener('click', () => { trSel = 'RM-2401'; trAffected = {}; renderTrace(); showTraceInfo(); });
  $('trClear').addEventListener('click', () => { trAffected = {}; renderTrace(); showTraceInfo(); });
  $('trRecall').addEventListener('click', () => {
    trSel = 'RM-2401'; const aff = reach('RM-2401', 'down'); trAffected = {}; aff.forEach(x => trAffected[x] = 1);
    const fg = Array.from(aff).filter(x => TN[x].type === '成品序列号');
    const shipped = fg.filter(x => TN[x].detail.includes('发货客户'));
    renderTrace();
    showTraceInfo(`<div class="callout red small" style="margin-top:10px"><b>⚠ 模拟：钢卷 RM-2401 检出性能异常</b><br>
      受影响在制/成品共 <b>${aff.size}</b> 个批次，其中成品序列号 <b>${fg.length}</b> 个；已发货 <b>${shipped.length}</b> 个（${shipped.map(x => x.replace('SN-', 'S/N ')).join('、')}）需通知客户；未发货 ${fg.length - shipped.length} 个可冻结库存。<br>
      <b>耗时视角：</b>过去翻纸质记录可能要 3 天，MES 追溯系统按批次展开 3 秒出清单——这就是"追溯速度"作为 KPI 的意义。</div>`);
  });
  renderTrace();

  /* ================= BOM 展开与 MRP ================= */
  // 每个条目：每台父项用量、单位、现有库存、采购/生产提前期（教学数据）
  const BOM = [
    { id: 'E100', name: '电机总成 E100', level: 0, unit: '台', usage: 1, stock: 0, type: '成品（按单生产）', parent: null },
    { id: 'SA-01', name: '定子组件', level: 1, unit: '件', usage: 1, stock: 20, type: '半成品（自制）', parent: 'E100' },
    { id: 'CV-01', name: '端盖', level: 1, unit: '件', usage: 1, stock: 150, type: '半成品（自制）', parent: 'E100' },
    { id: 'M4-01', name: '紧固件 M4×16', level: 1, unit: '颗', usage: 4, stock: 600, type: '外购件', parent: 'E100' },
    { id: 'ST-01', name: '定子铁芯', level: 2, unit: '件', usage: 1, stock: 60, type: '半成品（自制）', parent: 'SA-01' },
    { id: 'WIRE-01', name: '漆包线', level: 2, unit: 'kg', usage: 0.5, stock: 45, type: '外购件', parent: 'SA-01' },
    { id: 'MG-01', name: '永磁体', level: 2, unit: '片', usage: 2, stock: 300, type: '外购件', parent: 'SA-01' },
    { id: 'STEEL-01', name: '冷轧钢卷', level: 3, unit: 'kg', usage: 0.8, stock: 900, type: '外购件', parent: 'ST-01' }
  ];
  function calcMRP() {
    const demand = Math.max(0, num('mrpDemand', 100)), scrap = Math.max(0, num('mrpScrap', 3)) / 100;
    const byId = {}; BOM.forEach(b => byId[b.id] = b);
    const gross = {}; // 每台成品所需该物料（累计）
    const perUnit = (id) => { if (gross[id] != null) return gross[id]; const b = byId[id]; return gross[id] = b.parent ? perUnit(b.parent) * b.usage : b.usage; };
    let rows = '';
    BOM.forEach(b => {
      const per = perUnit(b.id);
      const g = per * demand;                         // 毛需求（不含损耗）
      const withScrap = g * (1 + scrap);              // 含损耗需求
      const net = Math.max(0, withScrap - b.stock);   // 扣除库存后的净需求
      const suggest = net > 0 ? Math.ceil(net) : 0;
      const shortage = b.stock < g;                   // 库存够不够（不含损耗口径）
      rows += `<tr>
        <td style="padding-left:${10 + b.level * 18}px">${b.level ? '└ ' : ''}<b>${b.id}</b> ${S.esc(b.name)}</td>
        <td>${b.level}</td><td class="mono">${per} ${b.unit}</td><td class="mono">${(+withScrap.toFixed(2))} ${b.unit}</td>
        <td class="mono">${b.stock} ${b.unit}</td>
        <td class="mono" style="color:${shortage ? '#fca5a5' : '#4ade80'}">${suggest ? '+' + suggest + ' ' + b.unit : '0（够用）'}</td>
        <td>${S.esc(b.type)}</td></tr>`;
    });
    $('mrpTable').innerHTML = `<thead><tr><th>物料（按 BOM 层级缩进）</th><th>层级</th><th>每台用量</th><th>毛需求（含损耗）</th><th>现有库存</th><th>净需求 / 建议采购</th><th>类型</th></tr></thead><tbody>${rows}</tbody>`;
  }
  ['mrpDemand', 'mrpScrap'].forEach(id => $(id).addEventListener('input', calcMRP));
  calcMRP();

  /* ================= 安全库存 / ROP ================= */
  function calcSS() {
    const d = Math.max(0, num('ssD', 200)), L = Math.max(0, num('ssL', 10)), sd = Math.max(0, num('ssSd', 30)), sL = Math.max(0, num('ssSl', 2));
    const z = { '90': 1.28, '95': 1.65, '99': 2.33 }[$('ssSL').value] || 1.65;
    const sigma = Math.sqrt(L * sd * sd + d * d * sL * sL);
    const SS = z * sigma, ROP = d * L + SS;
    $('ssSS').textContent = Math.ceil(SS) + ' 件';
    $('ssROP').textContent = Math.ceil(ROP) + ' 件';
    $('ssAvg').textContent = Math.ceil(d * L) + ' 件';
    $('ssDays').textContent = d > 0 ? (SS / d).toFixed(1) + ' 天' : '—';
    $('ssDiag').innerHTML = `<b>怎么读这组数：</b>补货期间平均要消耗 ${Math.ceil(d * L)} 件，考虑需求波动（±${sd}/天）和到货延迟（±${sL} 天）后，为了在 ${$('ssSL').value}% 的情况下不断货，要多备 ${Math.ceil(SS)} 件安全库存；
      当库存降到 <b>${Math.ceil(ROP)} 件</b>时立刻下采购单。<br>· 如果提前期不稳定（σL 大），SS 会涨得很快 → 先治供应商交期，比单纯加库存更省钱。<br>· 服务水平从 95% 提到 99%，SS 约增加 41%，但缺货风险只降 4 个百分点 → 不是所有物料都值得 99%。`;
  }
  ['ssD', 'ssL', 'ssSd', 'ssSl', 'ssSL'].forEach(id => $(id).addEventListener('input', calcSS));
  $('ssSL').addEventListener('change', calcSS);
  calcSS();
})();