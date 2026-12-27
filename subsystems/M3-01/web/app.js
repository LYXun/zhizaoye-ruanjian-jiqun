/* M3-01 MES 4.0 · 工业级 MES 工作台（ISA-95 / MESA-11 / ISO 22400）
 * 全部数据来自 22079 真实 API；默认 DENY + DEV 占位令牌 + 契约头 + 幂等键。
 */
(function () {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const CONTRACT = 'IF-0001';
  const META = {
    overview:   ['生产总览', 'ISA-95 L3 车间实时态势 · ISO 22400 OEE 三因子分解 · 异常置顶'],
    orders:     ['工单与派工', 'ERP 生产订单下发 → 工单 → 工序派工 · 齐套与乐观锁'],
    station:    ['工位作业', 'eSOP 作业指导 · 首件防错(FAI) · 参数越限防错 · 工序报工'],
    materials:  ['在制品与物料', 'BOM 齐套检查 · 领发料批次绑定 · WIP 移动与单件序列号'],
    quality:    ['质量与不合格处置', '特性级检验(USL/LSL) · NCR/MRB 8D · 质量锁定与电子签名放行'],
    trace:      ['追溯与召回', 'GS1/EPCIS 事件流 · 正反向批次谱系 · 24h 召回影响 · 电子批记录'],
    equipment:  ['设备与安灯', 'OPC UA 设备台账 · 参数采集 · 停机 Pareto · ISA-18.2 三级安灯'],
    compliance: ['报表与合规', 'ISO 22400 KPI 口径 · MESA-11 覆盖 · ALCOA+ · 审计哈希链'],
  };
  let authToken = '';
  let view = 'overview';
  let seq = 0;
  const C = { dash: null, master: null, orders: null, dispatch: null, station: null,
              andon: null, downtime: null, ncr: null, insp: null, materials: null,
              epcis: null, chain: null, compliance: null, kpi: null, oee: null,
              traceBatch: 'FG-2612-C041', lastApi: null };

  const idem = (p) => `${p}-${Date.now().toString(36)}-${(++seq).toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
  const badge = (s) => {
    const m = {
      OK: 'b-green', PASS: 'b-green', COMPLETED: 'b-green', CLOSED: 'b-green', DONE: 'b-green',
      SIGNED: 'b-green', RELEASED: 'b-blue', DISPATCHED: 'b-blue', IN_PROGRESS: 'b-blue',
      RUNNING: 'b-green', IN_SPEC: 'b-green', DELIVERED: 'b-blue', RESOLVED: 'b-green',
      CREATED: 'b-gray', PENDING: 'b-gray', PENDING_MRB: 'b-amber', IDLE: 'b-gray',
      FAIL: 'b-red', OPEN: 'b-red', CRITICAL: 'b-red', HIGH: 'b-red', HOLD: 'b-red',
      ALARM: 'b-red', ON_HOLD: 'b-red', OUT_OF_SPEC: 'b-red', REJECTED: 'b-red',
      WARNING: 'b-amber', MEDIUM: 'b-amber', ACKNOWLEDGED: 'b-amber', MAINTENANCE: 'b-amber',
      INFO: 'b-blue', LOW: 'b-gray', CANCELLED: 'b-gray', CONSUMED: 'b-gray',
      REWORK: 'b-amber', SCRAP: 'b-red', CONCESSION: 'b-purple',
    };
    return `<span class="badge ${m[s] || 'b-gray'}">${esc(s || '—')}</span>`;
  };
  const pct = (v) => `${Number(v || 0).toFixed(1)}%`;
  const tshort = (s) => esc(String(s || '').replace('T', ' ').slice(0, 19));
  const options = (arr, val, key, label) => (arr || []).map((x) =>
    `<option value="${esc(x[key])}" ${String(x[key]) === String(val) ? 'selected' : ''}>${esc(x[label] || x[key])}</option>`).join('');

  function toast(msg, isErr) {
    const el = $('#toast');
    el.textContent = msg;
    el.className = 'toast' + (isErr ? ' err' : ' ok');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => { el.classList.add('hidden'); }, 4500);
  }
  function status(msg) { $('#statusLeft').textContent = msg; }

  async function api(path, opt) {
    opt = opt || {};
    const method = opt.method || 'GET';
    const headers = { Accept: 'application/json' };
    if (authToken) headers.Authorization = authToken;
    if (method !== 'GET') {
      headers['Idempotency-Key'] = opt.key || idem('mes');
      headers['X-Contract-Id'] = CONTRACT;
      headers['Content-Type'] = 'application/json';
    }
    const res = await fetch(path, { method, headers, body: opt.body ? JSON.stringify(opt.body) : undefined });
    const json = await res.json().catch(() => ({ code: 'HTTP_ERROR', message: 'HTTP ' + res.status }));
    C.lastApi = { path, method, status: res.status, code: json.code,
                  trace: (json.meta && json.meta.trace_id || '').slice(0, 12) };
    status(`${method} ${path} → ${res.status} ${json.code || 'OK'} · trace ${C.lastApi.trace}`);
    if (!res.ok || json.code !== 'OK') {
      toast(`${json.code || res.status} · ${json.message || '请求失败'}`, true);
      throw new Error(json.message || json.code);
    }
    return json.data;
  }

  function card(title, hint, body, tools) {
    return `<section class="card"><div class="card-head"><h2>${title}</h2>
      <div class="hint">${hint || ''}</div>${tools || ''}</div><div class="card-body">${body}</div></section>`;
  }
  function tbl(headers, rows, emptyText) {
    if (!rows || !rows.length) return `<div class="empty">${emptyText || '暂无数据'}</div>`;
    return `<div class="tbl-wrap"><table><thead><tr>${headers.map((h) =>
      `<th class="${h.num ? 'num' : ''}">${esc(h.t)}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
  }
  function modal(title, body, foot) {
    $('#modalTitle').textContent = title;
    $('#modalBody').innerHTML = body;
    $('#modalFoot').innerHTML = foot || '<button class="btn" data-act="close-modal">关闭</button>';
    $('#modalBackdrop').classList.remove('hidden');
  }
  function closeModal() { $('#modalBackdrop').classList.add('hidden'); }
  function drawer(title, body) {
    $('#drawerTitle').textContent = title;
    $('#drawerBody').innerHTML = body;
    $('#drawerBackdrop').classList.remove('hidden');
  }
  function closeDrawer() { $('#drawerBackdrop').classList.add('hidden'); }

  async function loadCore() {
    const [dash, master, orders, dispatch, andon, downtime, ncr, insp, materials, epcis, compliance, kpi, oee, integration] =
      await Promise.all([
        api('/v1/mes/dashboard'), api('/v1/mes/master-data'), api('/v1/work-orders'),
        api('/v1/mes/dispatch'), api('/v1/mes/andon'), api('/v1/mes/downtime'),
        api('/v1/mes/ncr'), api('/v1/mes/inspections'), api('/v1/mes/materials'),
        api('/v1/mes/epcis'), api('/v1/mes/compliance'), api('/v1/mes/kpi'), api('/v1/mes/oee'),
        api('/v1/mes/integration'),
      ]);
    Object.assign(C, { dash, master, orders: orders.items, dispatch: dispatch.items,
      andon: andon.items, downtime, ncr: ncr.items, holds: ncr.holds,
      insp: insp.items, inspResults: insp.results, materials: materials.items,
      wip: materials.wip, serials: materials.serials, epcis: epcis.items,
      compliance, kpi: kpi.items, oee, integration: integration.items });
    $('#plantChip').textContent = `${dash.plant} · ${dash.seed_version}`;
    const crit = andon.items.filter((a) => a.level === 'CRITICAL' && a.status !== 'CLOSED').length;
    const warn = andon.items.filter((a) => a.level === 'WARNING' && a.status !== 'CLOSED').length;
    const chip = $('#alarmChip');
    chip.className = 'meta-chip status-chip ' + (crit ? 'crit' : warn ? 'warn' : 'ok');
    chip.textContent = `安灯 严重 ${crit} / 预警 ${warn}`;
    const strip = $('#alarmStrip');
    const critical = andon.items.filter((a) => a.level === 'CRITICAL' && a.status !== 'CLOSED');
    if (critical.length) {
      strip.classList.remove('hidden');
      strip.innerHTML = `<span class="alarm-tag">ALARM</span><b>${esc(critical.length)} 项严重安灯未闭环</b>` +
        critical.map((a) => `<span>${esc(a.andon_no)} · ${esc(a.message)}</span>`).join('') +
        `<button class="btn btn-sm" data-act="goto" data-view="equipment">进入安灯处置 →</button>`;
    } else strip.classList.add('hidden');
    renderKpis();
  }

  function renderKpis() {
    const d = C.dash || {};
    const o = d.oee_iso22400 || {};
    const items = [
      { label: 'OEE (ISO 22400)', val: pct(o.oee), foot: `A ${pct(o.availability)} × P ${pct(o.performance)} × Q ${pct(o.quality)}`, cls: o.oee >= 80 ? 'ok' : o.oee >= 65 ? 'warn' : 'crit' },
      { label: '计划达成率', val: pct(d.attainment_rate), foot: `${d.produced_qty || 0} / ${d.planned_qty || 0} 件`, cls: d.attainment_rate >= 90 ? 'ok' : 'warn' },
      { label: '一次合格率 FPY', val: pct(d.fpy), foot: `不良 ${d.scrap_qty || 0} 件`, cls: d.fpy >= 98 ? 'ok' : 'warn' },
      { label: '在制品 WIP', val: `${d.wip_total || 0} 件`, foot: `工单 ${d.work_orders || 0} 张`, cls: '' },
      { label: '未闭环安灯', val: `${(d.andon_open || []).length}`, foot: `质量锁定 ${(d.quality_holds || []).length} 项`, cls: (d.andon_open || []).some((a) => a.level === 'CRITICAL') ? 'crit' : 'warn' },
      { label: 'MRB 待处置', val: `${d.ncr_pending_mrb || 0}`, foot: `派工单 ${C.dispatch.length} 张`, cls: d.ncr_pending_mrb ? 'crit' : 'ok' },
    ];
    $('#kpiRibbon').innerHTML = items.map((k) =>
      `<div class="kpi ${k.cls}"><div class="kpi-label">${k.label}</div><div class="kpi-val">${esc(k.val)}</div><div class="kpi-foot">${esc(k.foot)}</div></div>`).join('');
  }

  // ================= 01 生产总览 =================
  function renderOverview() {
    const d = C.dash, o = d.oee_iso22400, inp = o.inputs;
    $('#headTools').innerHTML = '<button class="btn btn-sm" data-act="refresh">刷新实时数据</button><button class="btn btn-sm" data-act="goto" data-view="equipment">安灯处置</button>';
    const factors = [
      ['可用率 A', o.availability, '(APT - 非计划停机) / APT', `${inp.available_production_time_min} - ${inp.unplanned_downtime_min} = ${inp.run_time_min} min`],
      ['性能率 P', o.performance, '(理想节拍 × 总产出) / 运行时间', `${inp.ideal_cycle_sec}s × ${inp.total_qty} = ${inp.theoretical_run_time_min} min`],
      ['质量率 Q', o.quality, '合格品 / 总产出', `${inp.good_qty} / ${inp.total_qty} 件`],
      ['OEE', o.oee, 'A × P × Q (ISO 22400-2)', `计划 ${inp.planned_production_time_min} min · ${inp.active_lines.length} 产线`],
    ];
    const html =
      card('ISO 22400 · OEE 三因子分解', '每个输入量均可追溯至停机 / 工艺路线 / 报工事件表',
        `<div class="grid-oee">${factors.map(([lbl, val, f, det]) =>
          `<div class="oee-factor"><div class="lbl">${lbl}</div><div class="val">${pct(val)}</div>
             <div class="formula">${f}<br>${esc(det)}</div>
             <div class="bar-track" style="margin-top:7px"><div class="bar-fill ${val >= 85 ? 'ok' : val >= 70 ? 'warn' : 'crit'}" style="width:${Math.min(100, val)}%"></div></div></div>`).join('')}</div>`) +
      `<div class="grid-2">` +
        card('产线实时状态', '设备状态 / 在制 / OEE / 安灯', tbl(
          [{ t: '产线' }, { t: '状态' }, { t: '工单' }, { t: '在制', num: 1 }, { t: 'OEE', num: 1 }, { t: '设备状态' }],
          (d.lines || []).map((l) => `<tr><td><b>${esc(l.line_code)}</b></td><td>${badge(l.status)}</td>
            <td class="num">${l.work_orders} (执行 ${l.in_progress})</td><td class="num">${l.wip_qty}</td>
            <td class="num">${pct(l.oee)}</td><td>${l.equipment.map((e) =>
              `<span class="mono">${esc(e.code)} ${badge(e.status)}</span>`).join(' ')}</td></tr>`))) +
        card('未闭环安灯与质量锁定', 'ISA-18.2 分级报警 · IATF 16949 不合格隔离',
          `<div class="toolbar"><button class="btn btn-sm btn-primary" data-act="goto" data-view="equipment">处置安灯 →</button>
             <button class="btn btn-sm" data-act="goto" data-view="quality">NCR / 放行 →</button></div>` +
          (d.andon_open || []).slice(0, 5).map((a) =>
            `<div class="alert-box ${a.level === 'CRITICAL' ? 'alert-crit' : 'alert-warn'}">
               <b>${esc(a.andon_no)} ${badge(a.level)} ${badge(a.status)}</b> ${esc(a.message)}
               <div class="small">${esc(a.line_code)} · ${esc(a.equipment_code)} · ${tshort(a.raised_at)}</div></div>`).join('') +
          (d.quality_holds || []).length ? `<div class="alert-box alert-crit">质量锁定：${(d.quality_holds || []).map((h) =>
            `${esc(h.hold_no)} (${esc(h.batch_no)})`).join(' · ')}</div>` : '') +
      `</div>` +
      `<div class="grid-2">` +
        card('最近交接班', '班次交接与遗留问题', d.last_handover ?
          `<div class="kv-list"><div class="kv"><div class="k">班次</div><div class="v">${esc(d.last_handover.from_shift)} → ${esc(d.last_handover.to_shift)} · ${esc(d.last_handover.line_code)}</div></div>
           <div class="kv"><div class="k">交接人</div><div class="v">${esc(d.last_handover.handed_by)}</div></div>
           <div class="kv"><div class="k">在制摘要</div><div class="v">${esc(d.last_handover.wip_summary)}</div></div></div>
           <div class="alert-box alert-warn" style="margin-top:10px"><b>遗留问题</b> ${esc(d.last_handover.open_issues)}</div>` :
          '<div class="empty">暂无交接班记录</div>') +
        card('工单状态分布', 'ISA-95 工单生命周期', tbl([{ t: '状态' }, { t: '数量', num: 1 }],
          Object.entries(d.status_distribution || {}).map(([k, v]) =>
            `<tr><td>${badge(k)}</td><td class="num">${v}</td></tr>`))) +
      `</div>`;
    $('#viewRoot').innerHTML = html;
  }

  // ================= 02 工单与派工 =================
  function renderOrders() {
    const sc = C.master.isa95_levels;
    const woRows = C.orders.map((w) => {
      const p = Math.min(100, w.produced_qty / Math.max(1, w.planned_qty) * 100);
      return `<tr><td><button class="link-btn" data-act="wo-detail" data-no="${esc(w.work_order_no)}"><b>${esc(w.work_order_no)}</b></button>
        <div class="small mono">${esc(w.production_order_no || '—')}</div></td>
        <td>${esc(w.product_name)}<div class="small mono">${esc(w.product_code)} · ${esc(w.route_code || '—')}</div></td>
        <td>${esc(w.line_code)} / ${esc(w.shift_code)}</td><td>${badge(w.status)}</td>
        <td style="min-width:120px"><div class="bar-track"><div class="bar-fill ${p >= 99 ? 'ok' : ''}" style="width:${p.toFixed(1)}%"></div></div>
          <div class="small mono">${w.produced_qty} / ${w.planned_qty}</div></td>
        <td class="num">${w.scrap_qty}</td><td class="mono">v${w.version}</td>
        <td><button class="btn btn-sm" data-act="wo-detail" data-no="${esc(w.work_order_no)}">详情</button>
            <button class="btn btn-sm" data-act="kit" data-no="${esc(w.work_order_no)}">齐套</button></td></tr>`;
    });
    const doRows = C.dispatch.map((d) => `<tr>
      <td class="mono"><b>${esc(d.dispatch_no)}</b></td><td>${esc(d.wo_no)}</td><td>${esc(d.operation_no)}</td>
      <td>${esc(d.work_center)} · ${esc(d.equipment_code || '未绑定')}</td>
      <td>${esc(d.person_code || '未指派')} / ${esc(d.shift_code)}</td>
      <td class="num">${d.dispatched_qty} / ${d.planned_qty}</td>
      <td>${badge(d.fai_status)}</td><td>${badge(d.status)}</td>
      <td><button class="btn btn-sm btn-primary" data-act="goto-station" data-no="${esc(d.dispatch_no)}">工位作业</button></td></tr>`);
    $('#headTools').innerHTML = '<button class="btn btn-sm btn-primary" data-act="new-wo">+ 新建工单</button><button class="btn btn-sm" data-act="new-dispatch">+ 新建派工</button>';
    $('#viewRoot').innerHTML =
      card('ISA-95 层级与工单流转', sc.map((s) => `${s.level} ${s.name}`).join(' → '),
        `<div class="alert-box alert-info">上游 ERP 生产订单 (L4) → <b>MES 工单 / 派工 / 报工 (L3)</b> → SCADA/OPC UA 设备参数 (L2)。工单状态机与乐观锁 version 保证并发一致；所有写操作强制契约头与幂等键。</div>`) +
      card('生产工单台账', `${C.orders.length} 张 · 含生产订单号 / 工艺路线 / BOM 版本`,
        tbl([{ t: '工单号 / 生产订单' }, { t: '产品 / 工艺路线' }, { t: '产线 / 班次' },
             { t: '状态' }, { t: '产出进度' }, { t: '不良', num: 1 }, { t: '版本' }, { t: '操作' }], woRows)) +
      card('ISA-95 派工单（Work Directive）', `${C.dispatch.length} 张 · 派工到工序 / 设备 / 班组 / 人员`,
        tbl([{ t: '派工单' }, { t: '工单' }, { t: '工序' }, { t: '工作中心 / 设备' },
             { t: '人员 / 班次' }, { t: '报工 / 计划', num: 1 }, { t: '首件 FAI' }, { t: '状态' }, { t: '操作' }], doRows));
  }

  async function showWoDetail(no) {
    const w = await api('/v1/work-orders/' + encodeURIComponent(no));
    const kit = await api('/v1/mes/kit/' + encodeURIComponent(no));
    const next = (w.allowed_transitions || []).map((st) =>
      `<button class="btn btn-sm" data-act="wo-transition" data-no="${esc(no)}" data-status="${esc(st)}" data-ver="${w.version}">流转至 ${esc(st)}</button>`).join('');
    drawer(no, `<div class="kv-list" style="margin-bottom:14px">
        <div class="kv"><div class="k">状态 / 版本</div><div class="v">${badge(w.status)} v${w.version}</div></div>
        <div class="kv"><div class="k">产品 / 路线</div><div class="v">${esc(w.product_code)} / ${esc(w.route_code || '—')}</div></div>
        <div class="kv"><div class="k">生产订单 / 销售订单</div><div class="v">${esc(w.production_order_no || '—')} / ${esc(w.sales_order_no || '—')}</div></div>
        <div class="kv"><div class="k">BOM / 班次</div><div class="v">${esc(w.bom_version || '—')} / ${esc(w.shift_code)}</div></div>
      </div>
      <div class="card-head" style="margin:0 -16px 10px"><h2>状态流转（乐观锁）</h2></div>
      <div class="toolbar">${next || '<span class="small">终态，无后续跃迁</span>'}</div>
      <div class="alert-box ${kit.ok ? 'alert-ok' : 'alert-warn'}"><b>BOM 齐套检查：${kit.ok ? '齐套' : '欠料'}</b> ${(kit.items || []).map((i) =>
        `${esc(i.component_code)} ${i.issued}/${i.required}${i.uom}`).join(' · ')}</div>
      <h3>工序进度</h3>${tbl([{ t: '工序' }, { t: '名称' }, { t: '工作中心' }, { t: '计划', num: 1 }, { t: '产出', num: 1 }, { t: '不良', num: 1 }, { t: '状态' }],
        (w.operations || []).map((o) => `<tr><td class="mono">${esc(o.operation_no)}</td><td>${esc(o.operation_name)}</td>
          <td>${esc(o.work_center)}</td><td class="num">${o.planned_qty}</td><td class="num">${o.produced_qty}</td>
          <td class="num">${o.scrap_qty}</td><td>${badge(o.status)}</td></tr>`))}
      <h3>报工记录</h3>${tbl([{ t: '工序' }, { t: '数量', num: 1 }, { t: '不良', num: 1 }, { t: '批次' }, { t: '设备 / 人员' }, { t: '时间' }],
        (w.reports || []).map((r) => `<tr><td class="mono">${esc(r.operation_no)}</td><td class="num">${r.qty}</td>
          <td class="num">${r.scrap_qty}</td><td class="mono">${esc(r.batch_no || '—')}</td>
          <td>${esc(r.equipment_code)} / ${esc(r.operator)}</td><td class="small">${tshort(r.reported_at)}</td></tr>`), '尚未报工')}
      <h3>检验与异常</h3>${(w.inspections || []).map((i) => `<div class="small">${esc(i.inspection_no)} · ${esc(i.batch_no)} · ${badge(i.result)} ${esc(i.defect_code)}</div>`).join('') || '<div class="small">无检验记录</div>'}
      ${(w.exceptions || []).map((x) => `<div class="small">${esc(x.exception_no)} · ${esc(x.kind)} ${badge(x.status)} ${esc(x.reason)}</div>`).join('')}
      <div class="small" style="margin-top:10px">投入批次：${esc((w.material_batches || []).join(', ') || '—')}</div>`);
  }

  // ================= 03 工位作业 =================
  async function renderStation() {
    const list = C.dispatch;
    const selected = C.station && C.station.dispatch ? C.station.dispatch.dispatch_no : (list[0] || {}).dispatch_no;
    $('#headTools').innerHTML = '<button class="btn btn-sm" data-act="goto" data-view="orders">派工单管理</button>';
    $('#viewRoot').innerHTML =
      card('选择派工单 / 工位终端', '工位作业强制校验：FAI 首件 → 前道工序完工 → 参数未越限 → 质量未锁定',
        `<div class="toolbar">${list.map((d) =>
          `<button class="btn btn-sm ${d.dispatch_no === selected ? 'btn-primary' : ''}" data-act="pick-station" data-no="${esc(d.dispatch_no)}">${esc(d.dispatch_no)} · ${esc(d.wo_no)}/${esc(d.operation_no)} ${badge(d.status)}</button>`).join('')}</div>`) +
      '<div id="stationPanel"><div class="loading">加载工位作业数据…</div></div>';
    if (selected) await loadStation(selected);
  }

  async function loadStation(no) {
    const s = await api('/v1/mes/station/' + encodeURIComponent(no));
    C.station = s;
    const d = s.dispatch, w = s.work_order || {}, ro = s.route_operation || {};
    const actions = [
      ['DISPATCH', '下发工位'], ['START', '开工'], ['FAI_PASS', '首件 PASS'], ['FAI_FAIL', '首件 FAIL'],
      ['HOLD', '暂停/锁定'], ['RESUME', '恢复'], ['COMPLETE', '完工'],
    ].filter(([a]) => ['FAI_PASS', 'FAI_FAIL'].includes(a) || (s.allowed_actions || []).includes(a));
    const kit = s.kit || { ok: false, items: [] };
    const html =
      `<div class="grid-2">` +
        card(`工位 ${esc(d.dispatch_no)} · ${esc(w.work_order_no)} / ${esc(d.operation_no)}`,
          `${esc(ro.operation_name || '')} · ${esc(d.work_center)} · ${esc(d.equipment_code)} · ${esc(d.sop_version)}`,
          `<div class="kv-list" style="margin-bottom:12px">
            <div class="kv"><div class="k">派工状态 / 首件</div><div class="v">${badge(d.status)} ${badge(d.fai_status)}</div></div>
            <div class="kv"><div class="k">报工 / 计划</div><div class="v">${d.dispatched_qty} / ${d.planned_qty}</div></div>
            <div class="kv"><div class="k">设备 / 人员</div><div class="v">${esc(d.equipment_code || '—')} / ${esc(d.person_code || '—')}</div></div>
            <div class="kv"><div class="k">理想节拍 / 控制计划</div><div class="v">${esc(ro.ideal_cycle_sec || '—')}s / ${esc(ro.control_plan || '—')}</div></div>
          </div>
          <div class="toolbar">${actions.map(([a, label]) =>
            `<button class="btn btn-sm ${a === 'FAI_FAIL' ? 'btn-danger' : a === 'START' || a === 'FAI_PASS' ? 'btn-primary' : ''}" data-act="dispatch-action" data-no="${esc(d.dispatch_no)}" data-action="${a}">${label}</button>`).join('')}</div>
          ${s.hold ? `<div class="alert-box alert-crit"><b>质量锁定</b> ${esc(s.hold.hold_no)}：${esc(s.hold.reason)} — 工位报工已禁止</div>` : ''}
          <div class="alert-box ${kit.ok ? 'alert-ok' : 'alert-warn'}"><b>BOM 齐套 ${kit.ok ? '通过' : '欠料'}</b> ${(kit.items || []).map((i) =>
            `${esc(i.component_code)} ${i.issued}/${i.required} ${esc(i.uom)}`).join(' · ')}</div>`) +
        card('eSOP 电子作业指导与防错', `${(s.sop_steps || []).length} 个步骤 · 关键步骤标红`,
          (s.sop_steps || []).length ? (s.sop_steps || []).map((st) =>
            `<div class="sop-step ${st.critical ? 'critical' : ''}"><h4>步骤 ${st.step_no} · ${esc(st.title)}</h4>
              <p>${esc(st.instruction)}</p>${st.poka_yoke ? `<div class="poka">防错：${esc(st.poka_yoke)}</div>` : ''}</div>`).join('')
            : '<div class="empty">该工艺路线尚未配置 eSOP 步骤</div>') +
      `</div>` +
      `<div class="grid-2">` +
        card('工位报工（标准工序顺序）', 'FAI PASS + 前道完工 + 参数未越限 + 质量未锁定',
          `<form id="stationReportForm">
            <div class="field-row"><div class="field"><label>合格数量</label><input name="qty" type="number" min="1" value="10" required></div>
              <div class="field"><label>报废数量</label><input name="scrap_qty" type="number" min="0" value="0"></div></div>
            <div class="field-row"><div class="field"><label>产出批次号（留空不建批次）</label><input name="batch_no" placeholder="FG-DEMO-001"></div>
              <div class="field"><label>操作员</label><input name="operator" value="${esc(d.person_code || 'EMP-001')}"></div></div>
            <div class="field"><label>设备编码</label><input name="equipment_code" value="${esc(d.equipment_code || '')}"></div>
            <button class="btn btn-primary" type="submit">提交工位报工</button>
            <span class="small" style="margin-left:8px">自动联动 WIP / EPCIS / EBR</span>
          </form>`) +
        card('工艺参数采集与越限防错', '模拟 OPC UA 采集 · 越限自动触发 CRITICAL 安灯',
          `<form id="paramForm">
            <div class="field-row"><div class="field"><label>参数代码</label><select name="parameter_code">
              <option>SPINDLE_RPM</option><option>CUT_TEMP</option><option>OUTER_DIA</option><option>TEST_VOLT</option></select></div>
              <div class="field"><label>实测值</label><input name="value" type="number" step="0.01" value="78.4" required></div></div>
            <div class="field-row"><div class="field"><label>上限 USL</label><input name="usl" type="number" step="0.01" value="85"></div>
              <div class="field"><label>下限 LSL</label><input name="lsl" type="number" step="0.01" value="0"></div></div>
            <div class="field-row"><div class="field"><label>单位</label><input name="uom" value="℃"></div>
              <div class="field"><label>设备</label><input name="equipment_code" value="${esc(d.equipment_code || 'EQ-CNC-01')}"></div></div>
            <button class="btn btn-primary" type="submit">采集并判定</button>
          </form>`) +
      `</div>` +
      card('最近工艺参数读数', '越限记录将阻断批量报工，直至安灯闭环', tbl(
        [{ t: '读数' }, { t: '参数' }, { t: '实测', num: 1 }, { t: '规格' }, { t: '判定' }, { t: '时间' }],
        (s.parameter_readings || []).slice(0, 10).map((r) => `<tr><td class="mono">${esc(r.reading_no)}</td>
          <td>${esc(r.parameter_code)}</td><td class="num">${r.value} ${esc(r.uom)}</td>
          <td class="mono">[${r.lsl ?? '—'}, ${r.usl ?? '—'}]</td><td>${badge(r.status)}</td>
          <td class="small">${tshort(r.reading_at)}</td></tr>`)));
    $('#stationPanel').innerHTML = html;
    $('#stationReportForm').onsubmit = async (e) => {
      e.preventDefault();
      const body = Object.fromEntries(new FormData(e.target).entries());
      body.qty = Number(body.qty); body.scrap_qty = Number(body.scrap_qty || 0);
      body.dispatch_no = d.dispatch_no;
      try {
        const out = await api('/v1/mes/station/report', { method: 'POST', body, prefix: 'strep' });
        toast(`工位报工成功：${out.wo_no}/${out.operation_no} ${out.qty} 件 · 防错 ${out.poka_yoke.join(' / ')}`);
        await loadCore(); await loadStation(d.dispatch_no);
      } catch (_) {}
    };
    $('#paramForm').onsubmit = async (e) => {
      e.preventDefault();
      const body = Object.fromEntries(new FormData(e.target).entries());
      body.value = Number(body.value); body.usl = body.usl === '' ? null : Number(body.usl);
      body.lsl = body.lsl === '' ? null : Number(body.lsl);
      body.wo_no = d.wo_no; body.operation_no = d.operation_no; body.line_code = (w.line_code || 'LINE-A');
      try {
        const out = await api('/v1/mes/parameters', { method: 'POST', body, prefix: 'param' });
        toast(out.andon_no ? `参数 ${out.status}，已触发安灯 ${out.andon_no}` : `参数 ${out.status} 已记录`);
        await loadCore(); await loadStation(d.dispatch_no);
      } catch (_) {}
    };
  }

  // ================= 04 在制品与物料 =================
  function renderMaterials() {
    $('#headTools').innerHTML = '<button class="btn btn-sm btn-primary" data-act="new-issue">+ 领料发料</button>';
    const issues = C.materials.items || [];
    const wip = C.materials.wip || [];
    const serials = C.materials.serials || [];
    $('#viewRoot').innerHTML =
      card('BOM 齐套检查', '按工单产品 BOM 与已领料批次核对，含损耗率',
        `<div class="toolbar"><select id="kitWo">${options(C.orders, C.orders[0] && C.orders[0].work_order_no, 'work_order_no', 'work_order_no')}</select>
          <button class="btn btn-sm btn-primary" data-act="kit-view">检查齐套</button></div><div id="kitResult"><div class="small">选择工单后点击检查</div></div>`) +
      `<div class="grid-2">` +
        card('领发料事务台账', `${issues.length} 笔 · 物料批次与工单绑定`, tbl(
          [{ t: '领料单' }, { t: '工单' }, { t: '物料' }, { t: '批次' }, { t: '数量', num: 1 }, { t: '仓库' }, { t: '状态' }],
          issues.map((i) => `<tr><td class="mono">${esc(i.issue_no)}</td><td>${esc(i.wo_no)}</td>
            <td>${esc(i.material_code)}</td><td class="mono">${esc(i.batch_no)}</td><td class="num">${i.qty} ${esc(i.uom)}</td>
            <td>${esc(i.warehouse)}</td><td>${badge(i.status)}</td></tr>`))) +
        card('在制品 WIP 移动', `${wip.length} 笔 · 工序间流转 / 入库`, tbl(
          [{ t: 'WIP 单' }, { t: '工单' }, { t: '工序流转' }, { t: '数量', num: 1 }, { t: '位置' }, { t: '时间' }],
          wip.map((w) => `<tr><td class="mono">${esc(w.wip_no)}</td><td>${esc(w.wo_no)}</td>
            <td>${esc(w.from_op)} → ${esc(w.to_op)}</td><td class="num">${w.qty}</td>
            <td>${esc(w.location)}</td><td class="small">${tshort(w.moved_at)}</td></tr>`))) +
      `</div>` +
      card('单件序列号（GS1 追溯单元）', `${serials.length} 件`, tbl(
        [{ t: '序列号' }, { t: '批次' }, { t: '产品' }, { t: '状态' }],
        serials.map((s) => `<tr><td class="mono">${esc(s.serial_no)}</td><td class="mono">${esc(s.batch_no)}</td>
          <td>${esc(s.product_code)}</td><td>${badge(s.status)}</td></tr>`)));
    const kitBtn = $('[data-act="kit-view"]');
    if (kitBtn) kitBtn.onclick = async () => {
      const d = await api('/v1/mes/kit/' + encodeURIComponent($('#kitWo').value));
      $('#kitResult').innerHTML = `<div class="alert-box ${d.ok ? 'alert-ok' : 'alert-warn'}"><b>${d.ok ? '齐套' : '欠料'}</b></div>` +
        tbl([{ t: '组件' }, { t: '需求', num: 1 }, { t: '已领', num: 1 }, { t: '缺口', num: 1 }, { t: '判定' }],
          (d.items || []).map((i) => `<tr><td class="mono">${esc(i.component_code)}</td>
            <td class="num">${i.required} ${esc(i.uom)}</td><td class="num">${i.issued}</td>
            <td class="num">${i.shortage}</td><td>${badge(i.ok ? 'OK' : 'HOLD')}</td></tr>`));
    };
  }

  // ================= 05 质量与不合格处置 =================
  function renderQuality() {
    $('#headTools').innerHTML = '<button class="btn btn-sm btn-primary" data-act="new-inspection">+ 特性检验单</button>';
    const passes = C.insp.filter((i) => i.result === 'PASS').length;
    $('#viewRoot').innerHTML =
      `<div class="alert-box ${passes / Math.max(1, C.insp.length) >= 0.9 ? 'alert-ok' : 'alert-crit'}">
        <b>一次交检合格率 FPY ${pct(passes / Math.max(1, C.insp.length) * 100)}</b> ·
        送检 ${C.insp.length} 批次 / PASS ${passes} / FAIL ${C.insp.length - passes} ·
        NCR 待 MRB ${C.ncr.filter((n) => n.disposition === 'PENDING_MRB').length} ·
        质量锁定 ${(C.holds || []).filter((h) => h.status === 'HOLD').length}
      </div>` +
      `<div class="grid-2">` +
        card('检验单与特性实测', '按 USL/LSL 自动判定；FAIL 自动生成 NCR + 质量锁定 + 安灯', tbl(
          [{ t: '检验单' }, { t: '批次' }, { t: '阶段' }, { t: '检验方案' }, { t: '结论' }, { t: '缺陷' }, { t: '检验员' }],
          C.insp.map((i) => `<tr><td class="mono">${esc(i.inspection_no)}</td><td class="mono">${esc(i.batch_no)}</td>
            <td>${esc(i.stage)}</td><td class="mono">${esc(i.inspection_order_no || '—')}</td>
            <td>${badge(i.result)}</td><td>${esc(i.defect_code || '—')}</td><td>${esc(i.inspector)}</td></tr>`))) +
        card('特性级测量值（SPC 原始数据）', 'ISO 22400 / IATF 16949 原始记录', tbl(
          [{ t: '检验单' }, { t: '特性' }, { t: '实测', num: 1 }, { t: '下限', num: 1 }, { t: '上限', num: 1 }, { t: '判定' }],
          C.inspResults.map((r) => `<tr><td class="mono">${esc(r.inspection_no)}</td>
            <td>${esc(r.character_code)}</td><td class="num">${r.measured} ${esc(r.uom)}</td>
            <td class="num">${r.lsl}</td><td class="num">${r.usl}</td><td>${badge(r.verdict)}</td></tr>`))) +
      `</div>` +
      card('NCR 不合格品 / MRB 评审与 8D 闭环', 'IATF 16949：隔离 → MRB 处置 → 8D 阶段推进', tbl(
        [{ t: 'NCR' }, { t: '工单 / 批次' }, { t: '缺陷' }, { t: '数量', num: 1 }, { t: '处置' }, { t: '8D 阶段' }, { t: '责任' }, { t: '操作' }],
        C.ncr.map((n) => `<tr><td class="mono"><b>${esc(n.ncr_no)}</b></td>
          <td>${esc(n.wo_no)} / <span class="mono">${esc(n.batch_no)}</span></td>
          <td>${esc(n.defect_code)}</td><td class="num">${n.qty}</td><td>${badge(n.disposition)}</td>
          <td>${esc(n.eight_d_stage)}</td><td>${esc(n.owner)}</td>
          <td><button class="btn btn-sm btn-primary" data-act="ncr-disp" data-no="${esc(n.ncr_no)}">MRB 处置</button></td></tr>`))) +
      card('质量锁定与电子签名放行', '放行需 signer + reason + SHA-256 摘要（21 CFR Part 11 思路）', tbl(
        [{ t: '锁定单' }, { t: '批次' }, { t: '原因' }, { t: '状态' }, { t: '放行/拒绝人' }, { t: '操作' }],
        (C.holds || []).map((h) => `<tr><td class="mono">${esc(h.hold_no)}</td><td class="mono">${esc(h.batch_no)}</td>
          <td>${esc(h.reason)}</td><td>${badge(h.status)}</td><td>${esc(h.released_by || '—')}</td>
          <td>${h.status === 'HOLD' ? `<button class="btn btn-sm btn-primary" data-act="release-hold" data-no="${esc(h.hold_no)}">电子签名放行</button>` : '—'}</td></tr>`)));
  }

  // ================= 06 追溯与召回 =================
  function genealogySvg(nodes, edges) {
    const W = 920, H = 260;
    const input = (nodes || []).filter((n) => n.kind === 'input');
    const focus = (nodes || []).filter((n) => n.kind === 'focus');
    const out = (nodes || []).filter((n) => n.kind !== 'input' && n.kind !== 'focus');
    const pos = {};
    const place = (arr, x) => arr.forEach((n, i) => {
      pos[n.id] = { x, y: 40 + i * ((H - 90) / Math.max(1, arr.length)) };
    });
    place(input, 24); place(focus, 365); place(out, 700);
    const paths = (edges || []).map((e) => {
      const a = pos[e.from], b = pos[e.to];
      if (!a || !b) return '';
      const x1 = a.x + 180, y1 = a.y + 21, x2 = b.x, y2 = b.y + 21;
      const dx = Math.max(36, Math.abs(x2 - x1) * 0.45);
      return `<path d="M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}" fill="none"
        stroke="#9bb0c9" stroke-width="1.5" marker-end="url(#ar)"/>`;
    }).join('');
    const boxes = (nodes || []).map((n) => {
      const p = pos[n.id]; if (!p) return '';
      const fill = n.kind === 'focus' ? '#1a64d8' : n.kind === 'downstream' ? '#fff4e0' : '#ffffff';
      const fg = n.kind === 'focus' ? '#fff' : '#16253a';
      return `<g><rect x="${p.x}" y="${p.y}" width="180" height="42" rx="5" fill="${fill}"
        stroke="${n.kind === 'focus' ? '#1a64d8' : '#c0ccda'}" stroke-width="1"/>
        <text x="${p.x + 10}" y="${p.y + 17}" fill="${fg}" font-size="11" font-weight="600">${esc(n.id.length > 22 ? n.id.slice(0, 21) + '…' : n.id)}</text>
        <text x="${p.x + 10}" y="${p.y + 33}" fill="${n.kind === 'focus' ? '#cfe2ff' : '#7a8ca3'}" font-size="10">${esc(n.wo_no || n.kind)}</text></g>`;
    }).join('');
    return `<svg class="genealogy" viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg">
      <defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M0,0 L10,5 L0,10 z" fill="#9bb0c9"/></marker></defs>
      <text x="24" y="20" fill="#7a8ca3" font-size="10">上游投入 / 原料批次</text>
      <text x="365" y="20" fill="#1a64d8" font-size="10" font-weight="700">当前追溯批次</text>
      <text x="700" y="20" fill="#7a8ca3" font-size="10">下游产出 / 召回影响</text>
      ${paths}${boxes}</svg>`;
  }

  async function renderTrace() {
    $('#headTools').innerHTML = '<button class="btn btn-sm" data-act="export">导出当前表 CSV</button>';
    $('#viewRoot').innerHTML =
      card('正反向批次谱系与召回影响（CH-08 / GS1 EPCIS / IATF 16949）', '汽车行业 24 小时追溯演练',
        `<div class="toolbar"><select id="traceBatchSel">${options(C.orders.length ? (await api('/v1/batches')).items : [],
            C.traceBatch, 'batch_no', 'batch_no')}</select>
          <button class="btn btn-sm btn-primary" data-act="do-trace">追溯与召回报告</button>
          <button class="btn btn-sm" data-act="ebr-view" data-batch="${esc(C.traceBatch)}">电子批记录 EBR</button></div>
         <div id="tracePanel"><div class="loading">加载谱系…</div></div>`);
    await loadTrace(C.traceBatch);
  }

  async function loadTrace(batch) {
    if (!batch) return;
    C.traceBatch = batch;
    try {
      const [t, r] = await Promise.all([
        api('/v1/trace/' + encodeURIComponent(batch) + '?aspect=all'),
        api('/v1/mes/recall/' + encodeURIComponent(batch)),
      ]);
      const imp = t.recall_impact || {};
      const panel = $('#tracePanel');
      if (!panel) return;
      panel.innerHTML =
        genealogySvg(t.nodes, t.edges) +
        `<div class="grid-3" style="margin-top:12px">
          <div class="kv"><div class="k">风险等级 / 直接数量</div><div class="v">${badge(imp.risk_level)} ${imp.direct_qty} 件</div></div>
          <div class="kv"><div class="k">受影响批次</div><div class="v">${esc((r.affected_batches || []).join(', ') || '—')}</div></div>
          <div class="kv"><div class="k">受影响工单</div><div class="v">${esc((r.affected_work_orders || []).join(', ') || '—')}</div></div>
          <div class="kv"><div class="k">24h 追溯演练</div><div class="v">${r.trace_duration_sec != null ? r.trace_duration_sec + 's · ' + badge(r.trace_within_sla ? 'PASS' : 'FAIL') : '未演练'}</div></div>
          <div class="kv"><div class="k">处置建议</div><div class="v">${esc(r.action || '—')}</div></div>
          <div class="kv"><div class="k">EPCIS 事件数</div><div class="v">${(r.epcis_events || []).length}</div></div>
        </div>
        <div class="alert-box ${imp.risk_level === 'HIGH' ? 'alert-crit' : 'alert-ok'}" style="margin-top:10px">
          <b>召回影响</b> 直接批次 ${esc(batch)} · 上游投入 ${esc((t.backward || []).map((x) => x.batch_no).join(', ') || '—')} ·
          下游消耗 ${esc((r.affected_batches || []).filter((x) => x !== batch).join(', ') || '无')} ·
          检验结论 ${esc((t.inspections || []).map((i) => i.inspection_no + ':' + i.result).join(', ') || '—')}
        </div>` +
        card('GS1 / EPCIS 追溯事件流', 'urn:epc:id:lot · Commissioning / Transformation / Aggregation / Shipping', tbl(
          [{ t: '事件' }, { t: '类型' }, { t: '业务步骤' }, { t: '读点' }, { t: 'EPC' }, { t: '时间' }],
          (r.epcis_events || []).map((e) => `<tr><td class="mono">${esc(e.event_no)}</td>
            <td>${badge(e.event_type)}</td><td>${esc(e.biz_step)}</td><td>${esc(e.read_point)}</td>
            <td class="mono small">${esc(e.epc)}</td><td class="small">${tshort(e.event_at)}</td></tr>`))) +
        card('最近全量 EPCIS 事件', `${C.epcis.length} 条`, tbl(
          [{ t: '事件' }, { t: '类型' }, { t: '批次' }, { t: '工单' }, { t: '读点' }],
          C.epcis.slice(0, 10).map((e) => `<tr><td class="mono">${esc(e.event_no)}</td><td>${badge(e.event_type)}</td>
            <td class="mono">${esc(e.batch_no)}</td><td>${esc(e.wo_no)}</td><td>${esc(e.read_point)}</td></tr>`)));
      const sel = $('#traceBatchSel'); if (sel) sel.value = batch;
    } catch (_) {}
  }

  async function showEbr(batch) {
    const e = await api('/v1/mes/ebr/' + encodeURIComponent(batch));
    const b = e.batch || {}, r = e.ebr || {};
    drawer('电子批记录 EBR · ' + batch,
      `<div class="kv-list" style="margin-bottom:12px">
        <div class="kv"><div class="k">EBR / 状态</div><div class="v">${esc(r.ebr_no || '—')} ${badge(r.status || 'IN_PROGRESS')}</div></div>
        <div class="kv"><div class="k">步骤完成</div><div class="v">${r.steps_completed || 0} / ${r.steps_total || 12}</div></div>
        <div class="kv"><div class="k">工单 / 产品</div><div class="v">${esc(b.wo_no)} / ${esc(b.product_code)}</div></div>
        <div class="kv"><div class="k">GS1 批次 URN</div><div class="v">${esc(b.gs1_lot || '—')}</div></div>
      </div>
      <div class="toolbar"><button class="btn btn-sm btn-primary" data-act="ebr-sign" data-ebr="${esc(r.ebr_no || '')}">电子签名</button>
        <button class="btn btn-sm" data-act="export">导出当前表 CSV</button></div>
      <h3>电子签名（SHA-256 摘要）</h3>${tbl([{ t: '签名' }, { t: '含义' }, { t: '签名人' }, { t: '理由' }, { t: '摘要' }],
        (e.signatures || []).map((s) => `<tr><td class="mono">${esc(s.sig_no)}</td><td>${esc(s.meaning)}</td>
          <td>${esc(s.signer)}</td><td>${esc(s.reason)}</td><td class="mono small">${esc((s.digest || '').slice(0, 16))}…</td></tr>`), '尚无电子签名')}
      <h3>投料 / 报工 / 参数 / 检验汇总</h3>
      <div class="small">领料 ${(e.material_issues || []).length} 笔 · 报工 ${(e.reports || []).length} 笔 ·
        参数 ${(e.parameters || []).length} 条 · 检验 ${(e.inspections || []).length} 条 ·
        异常 ${(e.exceptions || []).length} 条 · EPCIS ${(e.epcis_events || []).length} 条</div>
      <h3>ALCOA+ 数据完整性要素</h3>${tbl([{ t: '要素' }, { t: '要求' }, { t: '系统证据' }],
        (e.alcoa_plus || []).map((a) => `<tr><td><b>${esc(a.code)}</b> ${esc(a.name)}</td><td>${esc(a.check)}</td><td class="mono">${esc(a.evidence)}</td></tr>`))}`);
  }

  // ================= 07 设备与安灯 =================
  function renderEquipment() {
    $('#headTools').innerHTML = '<button class="btn btn-sm btn-primary" data-act="new-andon">+ 安灯呼叫</button><button class="btn btn-sm" data-act="new-downtime">+ 停机登记</button>';
    const dt = C.downtime, maxP = Math.max(1, ...(dt.pareto || []).map((p) => p.minutes));
    $('#viewRoot').innerHTML =
      `<div class="grid-2">` +
        card('设备台账（OPC UA / Modbus 采集点）', `${(C.master.equipment || []).length} 台 · ISA-95 资源模型`, tbl(
          [{ t: '设备' }, { t: '类型' }, { t: '工作中心 / 产线' }, { t: '状态' }, { t: '采集协议' }],
          (C.master.equipment || []).map((e) => `<tr><td class="mono"><b>${esc(e.equipment_code)}</b> ${esc(e.name)}</td>
            <td>${esc(e.equipment_type)}</td><td>${esc(e.work_center)} / ${esc(e.line_code)}</td>
            <td>${badge(e.status)}</td><td class="small">${esc(e.plc_protocol)}</td></tr>`))) +
        card('停机原因 Pareto（ISO 22400 输入）', `计划 ${dt.planned_minutes} min / 非计划 ${dt.unplanned_minutes} min`,
          (dt.pareto || []).map((p) => `<div class="pareto-row"><span>${esc(p.reason_code)}</span>
            <div class="pareto-bar"><i style="width:${(p.minutes / maxP * 100).toFixed(1)}%"></i></div>
            <span class="num">${p.minutes} min</span></div>`).join('') +
          `<div class="small" style="margin-top:10px">停机事件 ${dt.total} 条；原因码来自 reason_codes 主数据，计划性停机不计入 OEE 可用率损失。</div>`) +
      `</div>` +
      card('ISA-18.2 安灯事件与分级闭环', 'CRITICAL 5min / WARNING 15min / INFO 30min 响应时限', tbl(
        [{ t: '安灯' }, { t: '级别' }, { t: '类别' }, { t: '产线 / 设备' }, { t: '消息' }, { t: '状态' }, { t: '操作' }],
        C.andon.map((a) => `<tr><td class="mono">${esc(a.andon_no)}</td><td>${badge(a.level)}</td>
          <td>${esc(a.category)}</td><td>${esc(a.line_code)} / ${esc(a.equipment_code || '—')}</td>
          <td>${esc(a.message)}</td><td>${badge(a.status)}</td>
          <td>${a.status !== 'CLOSED' ? `<button class="btn btn-sm" data-act="andon-ack" data-no="${esc(a.andon_no)}">确认</button>
            <button class="btn btn-sm btn-primary" data-act="andon-close" data-no="${esc(a.andon_no)}">闭环</button>` : '—'}</td></tr>`))) +
      card('停机明细台账', '', tbl(
        [{ t: '停机单' }, { t: '设备 / 产线' }, { t: '原因码' }, { t: '分类' }, { t: '时长', num: 1 }, { t: '开始' }],
        (dt.items || []).map((d) => `<tr><td class="mono">${esc(d.downtime_no)}</td>
          <td>${esc(d.equipment_code)} / ${esc(d.line_code)}</td><td>${esc(d.reason_code)}</td>
          <td>${badge(d.category)}</td><td class="num">${d.duration_min} min</td><td class="small">${tshort(d.start_at)}</td></tr>`)));
  }

  // ================= 08 报表与合规 =================
  function renderCompliance() {
    $('#headTools').innerHTML = '<button class="btn btn-sm" data-act="export">导出当前表 CSV</button>';
    const c = C.compliance, chain = c.audit_chain || {};
    $('#viewRoot').innerHTML =
      `<div class="alert-box ${chain.intact ? 'alert-ok' : 'alert-crit'}">
        <b>ALCOA+ 审计追踪哈希链：${chain.intact ? '完整' : '异常'}</b> · 共 ${chain.total || 0} 条 append-only 记录 ·
        head_hash <span class="mono">${esc((chain.head_hash || '').slice(0, 32))}…</span> ·
        ${esc((c.findings || []).join('；'))}
      </div>` +
      card('ISO 22400 标准 KPI 口径与实测', '分子分母与数据来源全部公开，避免部门口径扯皮', tbl(
        [{ t: '指标' }, { t: '名称' }, { t: '公式' }, { t: '实测', num: 1 }, { t: '分子 / 分母' }, { t: '数据来源' }],
        (C.kpi || []).map((k) => `<tr><td class="mono">${esc(k.code)}</td><td><b>${esc(k.name)}</b></td>
          <td>${esc(k.formula)}</td><td class="num"><b>${esc(k.value)}${esc(k.unit)}</b></td>
          <td class="small">${esc(k.numerator_denominator)}</td><td class="small mono">${esc(k.source)}</td></tr>`))) +
      `<div class="grid-2">` +
        card('标准符合性矩阵', '按公开工业标准逐项映射实现', tbl(
          [{ t: '标准' }, { t: '范围' }, { t: '实现' }, { t: '级别' }],
          (c.standards || []).map((s) => `<tr><td class="mono"><b>${esc(s.code)}</b></td><td>${esc(s.scope)}</td>
            <td class="small">${esc(s.implementation)}</td><td>${badge('OK')} ${esc(s.level)}</td></tr>`))) +
        card('MESA-11 MES 11 大功能覆盖', 'F01~F11 对象与视图映射', tbl(
          [{ t: '编号' }, { t: '功能' }, { t: '业务对象' }, { t: '实现载体' }],
          (c.mesa11 || []).map((f) => `<tr><td class="mono">${esc(f.id)}</td><td><b>${esc(f.name)}</b></td>
            <td>${esc(f.objects)}</td><td class="small mono">${esc(f.implemented)}</td></tr>`))) +
      `</div>` +
      card('ALCOA+ 数据完整性自检', '医药 / 汽车 / 航空审核重点', tbl(
        [{ t: '要素' }, { t: '要求' }, { t: '证据' }, { t: '状态' }],
        (c.alcoa_plus || []).map((a) => `<tr><td><b>${esc(a.code)}</b> ${esc(a.name)}</td><td>${esc(a.check)}</td>
          <td class="mono">${esc(a.evidence)}</td><td>${badge(a.status)}</td></tr>`))) +
      card('ISA-95 / CloudEvents 集成事件', `${(C.integration || []).length} 条 · ERP/PLM/WMS/QMS/SCADA`,
        tbl([{ t: '事件 ID' }, { t: '源 → 目标' }, { t: '消息类型' }, { t: '契约' }, { t: '业务键' }, { t: '状态' }],
          (C.integration || []).map((e) => `<tr><td class="mono">${esc(e.event_id)}</td>
            <td>${esc(e.source)} → ${esc(e.target)}</td><td class="mono">${esc(e.message_type)}</td>
            <td class="mono">${esc(e.contract_id)}</td><td class="mono">${esc(e.business_key)}</td>
            <td>${badge(e.status)}</td></tr>`))) +
      `<div class="alert-box alert-warn"><b>演示边界</b> ${esc(c.boundary || '')}</div>`;
  }

  // ================= 事件委托 =================
  function switchView(next) {
    if (!META[next]) next = 'overview';
    view = next;
    history.replaceState(null, '', '#view=' + next);
    document.querySelectorAll('.nav-item').forEach((n) => n.classList.toggle('active', n.dataset.view === next));
    $('#pageTitle').textContent = META[next][0];
    $('#pageSub').textContent = META[next][1];
    $('#viewRoot').innerHTML = '<div class="loading">加载中…</div>';
    const fn = { overview: renderOverview, orders: renderOrders, station: renderStation,
                 materials: renderMaterials, quality: renderQuality, trace: renderTrace,
                 equipment: renderEquipment, compliance: renderCompliance }[next];
    fn();
  }

  document.addEventListener('click', async (e) => {
    const nav = e.target.closest('.nav-item');
    if (nav) { switchView(nav.dataset.view); return; }
    const el = e.target.closest('[data-act]');
    if (!el) return;
    const act = el.dataset.act, no = el.dataset.no;
    if (act === 'close-modal') { closeModal(); return; }
    if (act === 'close-drawer') { closeDrawer(); return; }
    if (act === 'goto') { switchView(el.dataset.view); return; }
    if (act === 'refresh') { await loadCore(); switchView(view); toast('实时数据已刷新'); return; }
    if (act === 'export') {
      const table = $('#viewRoot table') || $('#drawerBox table') || $('#stationPanel table');
      if (!table) { toast('当前视图无表格可导出', true); return; }
      const lines = [...table.querySelectorAll('tr')].map((tr) =>
        [...tr.querySelectorAll('th,td')].map((td) => `"${td.textContent.replace(/"/g, '""').trim()}"`).join(','));
      const blob = new Blob(['\ufeff' + lines.join('\n')], { type: 'text/csv;charset=utf-8' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `M3-01-${view}-${new Date().toISOString().slice(0, 10)}.csv`;
      a.click(); URL.revokeObjectURL(a.href);
      toast('CSV 已导出'); return;
    }
    if (act === 'wo-detail') { await showWoDetail(no); return; }
    if (act === 'wo-transition') {
      try {
        await api('/v1/work-orders/' + encodeURIComponent(no) + '/transition',
          { method: 'POST', body: { status: el.dataset.status, version: Number(el.dataset.ver) }, prefix: 'wotr' });
        toast(`工单 ${no} 已流转至 ${el.dataset.status}`);
        await loadCore(); await showWoDetail(no); switchView('orders');
      } catch (_) {} return;
    }
    if (act === 'kit') {
      const d = await api('/v1/mes/kit/' + encodeURIComponent(no));
      modal('BOM 齐套检查 · ' + no,
        `<div class="alert-box ${d.ok ? 'alert-ok' : 'alert-warn'}"><b>${d.ok ? '齐套' : '欠料'}</b></div>` +
        tbl([{ t: '组件' }, { t: '需求', num: 1 }, { t: '已领', num: 1 }, { t: '缺口', num: 1 }, { t: '判定' }],
          (d.items || []).map((i) => `<tr><td class="mono">${esc(i.component_code)}</td><td class="num">${i.required}</td>
            <td class="num">${i.issued}</td><td class="num">${i.shortage}</td><td>${badge(i.ok ? 'OK' : 'HOLD')}</td></tr>`)));
      return;
    }
    if (act === 'goto-station') {
      switchView('station');
      setTimeout(() => loadStation(no), 120); return;
    }
    if (act === 'pick-station') { document.querySelectorAll('[data-act="pick-station"]').forEach((b) => b.classList.toggle('btn-primary', b.dataset.no === no)); await loadStation(no); return; }
    if (act === 'dispatch-action') {
      try {
        const out = await api('/v1/mes/dispatch/' + encodeURIComponent(no) + '/action',
          { method: 'POST', body: { action: el.dataset.action }, prefix: 'dact' });
        toast(`派工 ${no} · ${el.dataset.action} 完成 ${out.fai_status ? '· FAI ' + out.fai_status : ''}`);
        await loadCore(); await loadStation(no);
      } catch (_) {} return;
    }
    if (act === 'new-wo') {
      modal('新建生产工单（L4 → L3）', `<form id="newWoForm">
        <div class="field-row"><div class="field"><label>工单号</label><input name="work_order_no" value="WO-DEMO-${Date.now().toString(36).toUpperCase()}" required></div>
          <div class="field"><label>生产订单号</label><input name="production_order_no" value="PP-DEMO-001"></div></div>
        <div class="field-row"><div class="field"><label>产品编码</label><select name="product_code">${options(C.master.materials.filter((m) => m.material_type === 'FG'), 'P-VALVE-200', 'material_code', 'material_name')}</select></div>
          <div class="field"><label>工艺路线</label><select name="route_code">${options(C.master.routes, 'RT-VALVE-01', 'route_code', 'route_code')}</select></div></div>
        <div class="field-row"><div class="field"><label>计划数量</label><input name="planned_qty" type="number" min="1" value="60" required></div>
          <div class="field"><label>产线</label><select name="line_code"><option>LINE-A</option><option>LINE-B</option><option>LINE-C</option></select></div></div>
        <div class="field"><label>投入物料批次（逗号分隔）</label><input name="mats" value="MAT-2612-A01"></div>
      </form>`, '<button class="btn btn-primary" id="submitNewWo">创建工单</button><button class="btn" data-act="close-modal">取消</button>');
      $('#submitNewWo').onclick = async () => {
        const f = Object.fromEntries(new FormData($('#newWoForm')).entries());
        const body = { work_order_no: f.work_order_no, production_order_no: f.production_order_no,
          product_code: f.product_code, product_name: (C.master.materials.find((m) => m.material_code === f.product_code) || {}).material_name,
          route_code: f.route_code, planned_qty: Number(f.planned_qty), line_code: f.line_code,
          material_batches: f.mats.split(',').map((s) => s.trim()).filter(Boolean) };
        try { await api('/v1/work-orders', { method: 'POST', body, prefix: 'newwo' });
          closeModal(); await loadCore(); switchView('orders'); toast(`工单 ${body.work_order_no} 已创建`); } catch (_) {}
      };
      return;
    }
    if (act === 'new-dispatch') {
      modal('新建 ISA-95 派工单', `<form id="newDoForm">
        <div class="field-row"><div class="field"><label>工单</label><select name="wo_no">${options(C.orders.filter((w) => ['RELEASED', 'IN_PROGRESS'].includes(w.status)), '', 'work_order_no', 'work_order_no')}</select></div>
          <div class="field"><label>工序</label><select name="operation_no"><option>OP10</option><option>OP20</option><option>OP30</option></select></div></div>
        <div class="field-row"><div class="field"><label>设备</label><select name="equipment_code">${options(C.master.equipment, '', 'equipment_code', 'equipment_code')}</select></div>
          <div class="field"><label>人员</label><select name="person_code">${options(C.master.personnel.filter((p) => p.role === 'OPERATOR'), '', 'person_code', 'name')}</select></div></div>
        <div class="field"><label>派工数量（留空用工单计划量）</label><input name="planned_qty" type="number" min="1"></div>
      </form>`, '<button class="btn btn-primary" id="submitNewDo">下发派工</button><button class="btn" data-act="close-modal">取消</button>');
      $('#submitNewDo').onclick = async () => {
        const f = Object.fromEntries(new FormData($('#newDoForm')).entries());
        if (f.planned_qty !== '') f.planned_qty = Number(f.planned_qty); else delete f.planned_qty;
        try { const out = await api('/v1/mes/dispatch', { method: 'POST', body: f, prefix: 'newdo' });
          closeModal(); await loadCore(); switchView('orders'); toast(`派工单 ${out.dispatch_no} 已下发`); } catch (_) {}
      };
      return;
    }
    if (act === 'new-issue') {
      modal('领料 / 发料事务', `<form id="issueForm">
        <div class="field-row"><div class="field"><label>工单</label><select name="wo_no">${options(C.orders, '', 'work_order_no', 'work_order_no')}</select></div>
          <div class="field"><label>物料</label><select name="material_code">${options(C.master.materials, '', 'material_code', 'material_code')}</select></div></div>
        <div class="field-row"><div class="field"><label>投入批次号</label><input name="batch_no" value="MAT-2612-A03" required></div>
          <div class="field"><label>数量</label><input name="qty" type="number" step="0.01" min="0.01" value="40" required></div></div>
        <div class="field"><label>仓库</label><input name="warehouse" value="WH-RAW-01"></div>
      </form>`, '<button class="btn btn-primary" id="submitIssue">确认发料</button><button class="btn" data-act="close-modal">取消</button>');
      $('#submitIssue').onclick = async () => {
        const f = Object.fromEntries(new FormData($('#issueForm')).entries());
        f.qty = Number(f.qty);
        try { await api('/v1/mes/materials/issue', { method: 'POST', body: f, prefix: 'issue' });
          closeModal(); await loadCore(); switchView('materials'); toast('领发料事务已登记并绑定工单批次'); } catch (_) {}
      };
      return;
    }
    if (act === 'new-inspection') {
      modal('特性级检验单（USL/LSL 自动判定）', `<form id="insForm">
        <div class="field-row"><div class="field"><label>批次</label><select name="batch_no">${options((await api('/v1/batches')).items, '', 'batch_no', 'batch_no')}</select></div>
          <div class="field"><label>检验阶段</label><select name="stage"><option>IPQC</option><option>FQC</option><option>IQC</option><option>OQC</option></select></div></div>
        <div class="field-row"><div class="field"><label>检验特性</label><select name="character_code">${options(C.master.inspection_characters, 'OUTER-DIA', 'character_code', 'name')}</select></div>
          <div class="field"><label>实测值</label><input name="measured" type="number" step="0.01" value="50.01" required></div></div>
        <div class="field"><label>检验员</label><input name="inspector" value="EMP-008"></div>
        <div class="small">FAIL 将自动生成 NCR、质量锁定、安灯并阻断下游流转。</div>
      </form>`, '<button class="btn btn-primary" id="submitIns">提交检验</button><button class="btn" data-act="close-modal">取消</button>');
      $('#submitIns').onclick = async () => {
        const f = Object.fromEntries(new FormData($('#insForm')).entries());
        const body = { batch_no: f.batch_no, stage: f.stage, inspector: f.inspector,
          characteristics: [{ character_code: f.character_code, measured: Number(f.measured) }] };
        try { const out = await api('/v1/mes/inspections', { method: 'POST', body, prefix: 'ins' });
          closeModal(); await loadCore(); switchView('quality');
          toast(`检验 ${out.result}${out.ncr_no ? ' · 已创建 ' + out.ncr_no + ' 并锁定批次' : ''}`); } catch (_) {}
      };
      return;
    }
    if (act === 'ncr-disp') {
      modal('MRB 处置 · ' + no, `<form id="ncrForm">
        <div class="field"><label>处置结论</label><select name="disposition">
          <option>REWORK</option><option>SCRAP</option><option>CONCESSION</option><option>RETURN</option><option>PENDING_MRB</option></select></div>
        <div class="field"><label>8D 阶段</label><select name="eight_d_stage">
          <option>D2 问题描述</option><option>D3 围堵措施</option><option>D4 根因分析</option><option>D5 永久措施已定</option><option>D6 措施验证</option><option>D7 预防再发</option><option>D8 团队认可</option></select></div>
        <div class="field"><label>评审说明</label><textarea name="note" rows="3">MRB 评审：隔离复检后按处置结论执行</textarea></div>
      </form>`, '<button class="btn btn-primary" id="submitNcr">提交 MRB 结论</button><button class="btn" data-act="close-modal">取消</button>');
      $('#submitNcr').onclick = async () => {
        const f = Object.fromEntries(new FormData($('#ncrForm')).entries());
        try { await api(`/v1/mes/ncr/${encodeURIComponent(no)}/disposition`, { method: 'POST', body: f, prefix: 'ncr' });
          closeModal(); await loadCore(); switchView('quality'); toast('MRB 处置已记录'); } catch (_) {}
      };
      return;
    }
    if (act === 'release-hold') {
      modal('质量锁定放行 · 电子签名 · ' + no, `<form id="holdForm">
        <div class="field"><label>签名人（岗位账号）</label><input name="signer" value="EMP-010" required></div>
        <div class="field"><label>放行理由（必填，写入 SHA-256 签名摘要）</label><textarea name="reason" rows="3" required>复检合格，MRB 批准的让步 / 返工放行</textarea></div>
        <div class="alert-box alert-info">依据 21 CFR Part 11 思路：签名人、含义、理由、时间与摘要一并写入不可篡改审计追踪。</div>
      </form>`, '<button class="btn btn-primary" id="submitHold">签名并放行</button><button class="btn" data-act="close-modal">取消</button>');
      $('#submitHold').onclick = async () => {
        const f = Object.fromEntries(new FormData($('#holdForm')).entries());
        try { await api(`/v1/mes/holds/${encodeURIComponent(no)}/release`, { method: 'POST', body: f, prefix: 'hold' });
          closeModal(); await loadCore(); switchView('quality'); toast(`锁定 ${no} 已电子签名放行`); } catch (_) {}
      };
      return;
    }
    if (act === 'do-trace') { await loadTrace($('#traceBatchSel').value); return; }
    if (act === 'ebr-view') { await showEbr(el.dataset.batch); return; }
    if (act === 'ebr-sign') {
      if (!el.dataset.ebr) { toast('该批次尚无 EBR 记录', true); return; }
      modal('电子批记录签名 · ' + el.dataset.ebr, `<form id="ebrSignForm">
        <div class="field"><label>签名人</label><input name="signer" value="EMP-010" required></div>
        <div class="field"><label>签名含义</label><input name="meaning" value="批记录质量放行" required></div>
        <div class="field"><label>理由</label><input name="reason" value="投料 / 工序 / 参数 / 检验记录齐套" required></div>
      </form>`, '<button class="btn btn-primary" id="submitEbrSign">确认签名</button><button class="btn" data-act="close-modal">取消</button>');
      $('#submitEbrSign').onclick = async () => {
        const f = Object.fromEntries(new FormData($('#ebrSignForm')).entries());
        try { await api('/v1/mes/ebr/sign', { method: 'POST', body: { ...f, ebr_no: el.dataset.ebr }, prefix: 'esig' });
          closeModal(); await showEbr(C.traceBatch); toast('电子签名已写入 EBR'); } catch (_) {}
      };
      return;
    }
    if (act === 'new-andon') {
      modal('安灯呼叫（ISA-18.2）', `<form id="andonForm">
        <div class="field-row"><div class="field"><label>级别</label><select name="level"><option>WARNING</option><option>CRITICAL</option><option>INFO</option></select></div>
          <div class="field"><label>类别</label><select name="category"><option>QUALITY</option><option>MAINTENANCE</option><option>MATERIAL</option><option>PROCESS</option></select></div></div>
        <div class="field-row"><div class="field"><label>产线</label><select name="line_code"><option>LINE-A</option><option>LINE-B</option><option>LINE-C</option></select></div>
          <div class="field"><label>设备</label><select name="equipment_code">${options(C.master.equipment, '', 'equipment_code', 'equipment_code')}</select></div></div>
        <div class="field"><label>呼叫内容</label><input name="message" value="现场呼叫：需班组长支援" required></div>
      </form>`, '<button class="btn btn-primary" id="submitAndon">发起呼叫</button><button class="btn" data-act="close-modal">取消</button>');
      $('#submitAndon').onclick = async () => {
        const f = Object.fromEntries(new FormData($('#andonForm')).entries());
        try { await api('/v1/mes/andon', { method: 'POST', body: f, prefix: 'andon' });
          closeModal(); await loadCore(); switchView('equipment'); toast('安灯已发起'); } catch (_) {}
      };
      return;
    }
    if (act === 'andon-ack' || act === 'andon-close') {
      try { await api(`/v1/mes/andon/${encodeURIComponent(no)}/action`,
        { method: 'POST', body: { action: act === 'andon-ack' ? 'ACK' : 'CLOSE', acknowledged_by: 'EMP-009', response_min: 6 }, prefix: 'andact' });
        await loadCore(); switchView('equipment'); toast(`安灯 ${no} ${act === 'andon-ack' ? '已确认' : '已闭环'}`); } catch (_) {}
      return;
    }
    if (act === 'new-downtime') {
      modal('停机事件登记（ISO 22400）', `<form id="dtForm">
        <div class="field-row"><div class="field"><label>设备</label><select name="equipment_code">${options(C.master.equipment, '', 'equipment_code', 'equipment_code')}</select></div>
          <div class="field"><label>产线</label><select name="line_code"><option>LINE-A</option><option>LINE-B</option><option>LINE-C</option></select></div></div>
        <div class="field-row"><div class="field"><label>原因码</label><select name="reason_code">${options(C.master.reason_codes, 'TOOL-CHANGE', 'code', 'name')}</select></div>
          <div class="field"><label>停机时长（分钟）</label><input name="duration_min" type="number" min="1" value="15" required></div></div>
        <div class="field"><label>关联工单</label><select name="wo_no"><option value="">不关联</option>${options(C.orders, '', 'work_order_no', 'work_order_no')}</select></div>
      </form>`, '<button class="btn btn-primary" id="submitDt">登记停机</button><button class="btn" data-act="close-modal">取消</button>');
      $('#submitDt').onclick = async () => {
        const f = Object.fromEntries(new FormData($('#dtForm')).entries());
        f.duration_min = Number(f.duration_min);
        try { await api('/v1/mes/downtime', { method: 'POST', body: f, prefix: 'dt' });
          closeModal(); await loadCore(); switchView('equipment'); toast('停机事件已登记并纳入 OEE 计算'); } catch (_) {}
      };
      return;
    }
  });

  $('#modalClose').onclick = closeModal;
  $('#drawerClose').onclick = closeDrawer;
  $('#modalBackdrop').addEventListener('click', (e) => { if (e.target === $('#modalBackdrop')) closeModal(); });
  $('#drawerBackdrop').addEventListener('click', (e) => { if (e.target === $('#drawerBackdrop')) closeDrawer(); });
  $('#btnExport').onclick = () => {
    const table = $('#viewRoot table') || $('#drawerBox table');
    if (!table) { toast('当前视图无表格可导出', true); return; }
    const lines = [...table.querySelectorAll('tr')].map((tr) =>
      [...tr.querySelectorAll('th,td')].map((td) => `"${td.textContent.replace(/"/g, '""').trim()}"`).join(','));
    const blob = new Blob(['\ufeff' + lines.join('\n')], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = `M3-01-${view}-${new Date().toISOString().slice(0, 10)}.csv`; a.click(); URL.revokeObjectURL(a.href);
    toast('CSV 已导出');
  };
  $('#btnReset').onclick = async () => {
    if (!confirm('将演示库恢复到初始合成种子？当前操作产生的数据会被清空。')) return;
    try { const r = await api('/v1/demo/reset', { method: 'POST', body: {}, prefix: 'reset' });
      toast(`演示数据已复位：${r.seed_version}`); await loadCore(); switchView(view); } catch (_) {}
  };

  setInterval(() => { $('#timeChip').textContent = new Date().toLocaleTimeString('zh-CN', { hour12: false }); }, 1000);

  (async function init() {
    try {
      const t = await api('/v1/demo/token');
      authToken = t.authorization_header;
    } catch (_) { authToken = ''; }
    const hv = (location.hash.match(/view=([a-z]+)/) || [])[1];
    if (META[hv]) view = hv;
    document.querySelectorAll('.nav-item').forEach((n) => n.classList.toggle('active', n.dataset.view === view));
    $('#pageTitle').textContent = META[view][0];
    $('#pageSub').textContent = META[view][1];
    try { await loadCore(); switchView(view); }
    catch (e) { $('#viewRoot').innerHTML = `<div class="card"><h2>数据加载失败</h2><p class="small">${esc(e.message)}</p></div>`; }
  })();
})();
