/* 运行态控制面 · 公共框架（离线可用，零外链；与 app/common.css 共用令牌） */
(function () {
  const OPS_NAV = [
    ['overview.html', '运行总览', 'overview'],
    ['playbook.html', '建设总纲', 'playbook'],
    ['contracts.html', '契约工作台', 'contracts'],
    ['integration.html', '事件与对账', 'integration'],
    ['master-data.html', '主数据字典', 'master-data'],
    ['kpi-standard.html', '指标与合规', 'kpi-standard'],
    ['topology.html', '服务拓扑与链路', 'topology'],
    ['releases.html', '发布与回退', 'releases'],
    ['audit.html', '权限与审计', 'audit'],
    ['v2.html', 'v2.0 控制台', 'v2']
  ];

  const O = {
    esc(s) {
      return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    },
    qs(s, r) { return (r || document).querySelector(s); },
    qsa(s, r) { return Array.from((r || document).querySelectorAll(s)); },
    data() { return window.MFG_OPS || {}; },
    hashParams() {
      const p = {};
      location.hash.replace(/^#/, '').split('&').forEach(kv => {
        if (!kv) return; const i = kv.indexOf('=');
        p[i < 0 ? kv : kv.slice(0, i)] = i < 0 ? '' : decodeURIComponent(kv.slice(i + 1));
      });
      return p;
    },
    toast(msg) {
      let t = document.querySelector('.toast');
      if (!t) { t = document.createElement('div'); t.className = 'toast'; document.body.appendChild(t); }
      t.textContent = msg; t.classList.add('show');
      clearTimeout(t._tm); t._tm = setTimeout(() => t.classList.remove('show'), 1800);
    },
    download(name, content, mime) {
      const blob = new Blob([content], { type: mime || 'text/plain;charset=utf-8' });
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    },
    hl(text, q) {
      const s = this.esc(text);
      if (!q) return s;
      const safe = this.esc(q).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      return s.replace(new RegExp(safe, 'gi'), m => `<mark class="hit">${m}</mark>`);
    },
    nav(active) {
      const host = document.getElementById('topbar');
      if (!host) return;
      host.className = 'topbar';
      host.innerHTML = `<a class="brand" href="../index.html"><span class="logo">MFG</span><span>制造业软件集群<small>运行态控制面 · v2.0 / 12 域模块化服务组</small></span></a>
        <nav class="nav ops-nav">${OPS_NAV.map(n => `<a href="${n[0]}" class="${n[2] === active ? 'on' : ''}">${n[1]}</a>`).join('')}</nav>
        <span class="spacer"></span>
        <span class="ops-mode" title="当前为离线快照；在线环境可切换 API 数据源">离线快照 · 参考基线</span>
        <a class="btn sm" href="../index.html">返回知识态</a>`;
    },
    kv(pairs) {
      return '<div class="ops-kv">' + pairs.map(([k, v]) =>
        `<div class="k">${O.esc(k)}</div><div class="v">${v}</div>`).join('') + '</div>';
    },
    table(head, rows) {
      return `<div class="ops-scroll"><table class="ops-table"><thead><tr>${head.map(h => `<th>${O.esc(h)}</th>`).join('')}</tr></thead>
        <tbody>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
    },

    /** 通用工作台：筛选 + 左列表（分页）+ 右详情 + 深链 + 导出 */
    workbench(cfg) {
      this.nav(cfg.key);
      const D = this.data();
      const hp = this.hashParams();
      const root = document.getElementById('opsapp');
      const all = cfg.rows || [];
      const state = {
        q: hp.q || '', chip: '', sel: {}, page: 1, size: 100,
        linkParam: cfg.linkParam || 'id', keyOf: cfg.keyOf || (r => r.id || r.name || r.code)
      };
      // 初始化下拉筛选
      (cfg.selects || []).forEach(sl => { state.sel[sl.id] = hp[sl.id] || ''; });

      root.innerHTML = `
        <div class="hero"><h1>${O.esc(cfg.title)}</h1><p>${O.esc(cfg.desc || '')}</p>
          <div class="ops-note">${O.esc(D.meta && D.meta.notice || '离线快照：登记与契约基线，非实时运行数据')}</div>
          <div class="hero stats" id="opssummary"></div></div>
        <div class="toolbar" id="opschips"></div>
        <div class="ops-bar" id="opsfilters">
          <input type="search" id="opsq" placeholder="${O.esc(cfg.placeholder || '搜索编号 / 名称 / 说明…')}" aria-label="关键字检索">
          ${(cfg.selects || []).map(sl => `<select id="sel-${O.esc(sl.id)}" aria-label="${O.esc(sl.label)}"><option value="">全部${O.esc(sl.label)}</option></select>`).join('')}
          <span class="spacer"></span>
          <button class="btn sm" id="opsExpJson">导出 JSON</button>
          <button class="btn sm" id="opsExpMd">导出 Markdown</button>
          <span id="opscount" class="small dim"></span>
        </div>
        <div class="ops-split">
          <div class="panel tight"><div class="ops-list" id="opslist"></div>
            <div style="text-align:center;margin-top:10px"><button class="btn sm" id="opsMore" style="display:none">加载更多</button></div></div>
          <div class="panel ops-sticky" id="opsdetail"></div>
        </div>`;

      const filtered = () => all.filter(r => {
        if (state.chip && cfg.chipMatch && !cfg.chipMatch(r, state.chip)) return false;
        for (const sl of (cfg.selects || [])) {
          const v = state.sel[sl.id];
          if (v && sl.value(r) !== v) return false;
        }
        if (state.q) {
          const hay = cfg.searchText ? cfg.searchText(r) : Object.values(r).join(' ');
          if (String(hay).toLowerCase().indexOf(state.q.toLowerCase()) < 0) return false;
        }
        return true;
      });

      function fillSelects() {
        (cfg.selects || []).forEach(sl => {
          const el = document.getElementById('sel-' + sl.id);
          const opts = Array.from(new Set(all.map(sl.value).filter(Boolean))).sort();
          el.innerHTML = '<option value="">全部' + O.esc(sl.label) + '</option>' +
            opts.map(o => `<option value="${O.esc(o)}" ${state.sel[sl.id] === o ? 'selected' : ''}>${O.esc(o)}</option>`).join('');
          el.addEventListener('change', () => { state.sel[sl.id] = el.value; state.page = 1; state.chip = ''; render(); });
        });
      }

      function renderSummary(rows) {
        const el = document.getElementById('opssummary');
        const sums = cfg.summary ? cfg.summary(all, rows) : [
          ['登记总量', all.length], ['当前命中', rows.length]
        ];
        el.innerHTML = sums.map(([label, val]) =>
          `<div class="stat"><b>${O.esc(val)}</b><span>${O.esc(label)}</span></div>`).join('');
      }

      function renderChips() {
        const host = document.getElementById('opschips');
        const chips = cfg.chips ? cfg.chips(all) : [];
        host.innerHTML = chips.map(c =>
          `<span class="chip ${state.chip === c.value ? 'on' : ''}" data-v="${O.esc(c.value)}">${O.esc(c.label)}</span>`).join('');
        O.qsa('#opschips .chip').forEach(ch => ch.addEventListener('click', () => {
          state.chip = state.chip === ch.dataset.v ? '' : ch.dataset.v; state.page = 1; render();
        }));
      }

      function select(row) {
        const id = String(state.keyOf(row));
        state.current = row;
        document.getElementById('opsdetail').innerHTML =
          `<h3 class="ops-detail-title">${O.esc(id)}</h3><p class="ops-detail-sub">${O.esc(cfg.title)} · 详情</p>` +
          (cfg.detail ? cfg.detail(row) : '<div class="empty">无详情</div>');
        O.qsa('#opslist .ops-row').forEach(el => el.classList.toggle('on', el.dataset.k === id));
        const h = Object.assign({}, O.hashParams()); h[state.linkParam] = id;
        history.replaceState(null, '', '#' + Object.entries(h).map(([k, v]) => k + '=' + encodeURIComponent(v)).join('&'));
      }

      function render() {
        const rows = filtered();
        renderSummary(rows); renderChips();
        document.getElementById('opscount').textContent = `命中 ${rows.length} / 共 ${all.length}`;
        const slice = rows.slice(0, state.page * state.size);
        const list = document.getElementById('opslist');
        list.innerHTML = slice.length ? slice.map(r => {
          const k = state.keyOf(r);
          return `<div class="ops-row" data-k="${O.esc(k)}" tabindex="0" role="button" aria-label="查看 ${O.esc(k)}">
            <div><div class="t">${O.hl(cfg.rowTitle ? cfg.rowTitle(r) : k, state.q)}</div>
              <div class="s">${O.hl(cfg.rowSub ? cfg.rowSub(r) : '', state.q)}</div></div>
            <div class="right">${cfg.rowTags ? cfg.rowTags(r) : ''}</div></div>`;
        }).join('') : '<div class="empty">无命中结果，请调整筛选条件</div>';
        O.qsa('#opslist .ops-row').forEach((el, i) => {
          const act = () => select(slice[i]);
          el.addEventListener('click', act);
          el.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(); } });
        });
        const more = document.getElementById('opsMore');
        more.style.display = rows.length > slice.length ? 'inline-block' : 'none';
        more.onclick = () => { state.page++; render(); };
        // 详情：优先深链指定项
        const target = hp[state.linkParam];
        if (target && !state.currentInited) {
          state.currentInited = true;
          const found = all.find(r => String(state.keyOf(r)) === target);
          if (found) { select(found); return; }
        }
        if (state.current && rows.includes(state.current)) select(state.current);
        else if (rows.length) select(rows[0]);
        else document.getElementById('opsdetail').innerHTML = '<div class="empty">暂无可展示详情</div>';
      }

      const qInput = document.getElementById('opsq');
      qInput.value = state.q;
      qInput.addEventListener('input', e => {
        state.q = e.target.value.trim(); state.page = 1; render();
      });
      document.getElementById('opsExpJson').addEventListener('click', () => {
        O.download(`${cfg.exportBase || cfg.key}.json`, JSON.stringify(filtered(), null, 2), 'application/json');
        O.toast('已导出 JSON');
      });
      document.getElementById('opsExpMd').addEventListener('click', () => {
        const rows = filtered();
        const cell = v => String(v == null ? '' : v).replace(/\|/g, '\\|').replace(/\r?\n/g, ' ');
        const head = cfg.mdHead || [cfg.title, '标识', '摘要'];
        const lines = [`# ${cfg.title} · 离线快照导出`, '',
          `> 导出时间 ${new Date().toISOString().slice(0, 10)} · 命中 ${rows.length} 条 · 参考基线`,
          '', '| ' + head.join(' | ') + ' |', '| ' + head.map(() => '---').join(' | ') + ' |'];
        rows.forEach(r => lines.push('| ' + (cfg.mdRow ? cfg.mdRow(r) : [state.keyOf(r)]).map(cell).join(' | ') + ' |'));
        O.download(`${cfg.exportBase || cfg.key}.md`, lines.join('\n'), 'text/markdown');
        O.toast('已导出 Markdown');
      });
      document.addEventListener('keydown', e => { if (e.key === 'Escape') { state.q = ''; document.getElementById('opsq').value = ''; state.chip = ''; render(); } });
      fillSelects(); render();
      return { state, render, select };
    }
  };
  window.O = O;
})();
