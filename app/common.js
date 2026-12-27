/* 制造业软件集群 · 公共脚本（离线可用，无外部依赖） */
(function () {
  const NAV = [
    ['index.html', '系统全景', 'index'],
    ['blueprint.html', '建设方案与资料包', 'blueprint'],
    ['template.html', '模板子系统', 'template'],
    ['ops/playbook.html', '建设总纲', 'playbook'],
    ['map.html', 'ISA-95 分层', 'map'],
    ['knowledge.html', '知识图谱', 'knowledge'],
    ['glossary.html', '术语·指标·标准', 'glossary'],
    ['vendors.html', '厂商格局', 'vendors'],
    ['learn.html', '30 天路线', 'learn'],
    ['lab.html', '交互实验室', 'lab'],
    ['docs.html', '文档中心', 'docs']
  ];

  const S = {
    /* HTML 转义 */
    esc(s) {
      return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    },
    qs(sel, root) { return (root || document).querySelector(sel); },
    qsa(sel, root) { return Array.from((root || document).querySelectorAll(sel)); },
    /* 顶部导航 */
    nav(active) {
      const host = document.getElementById('topbar');
      if (!host) return;
      const total = (window.MFG_SYSTEMS && window.MFG_SYSTEMS.systems.length) || 180;
      host.className = 'topbar';
      const showToggle = active === 'index' || active === 'blueprint' || active === 'template';
      host.innerHTML = `<a class="brand" href="index.html"><span class="logo">MFG</span><span>制造业软件集群<small>Manufacturing Software Atlas · ${total} 系统</small></span></a>
        <nav class="nav">${NAV.map(n => `<a href="${n[0]}" class="${n[2] === active ? 'on' : ''}">${n[1]}</a>`).join('')}</nav>
        <span class="spacer"></span>
        ${showToggle ? '<button class="theme-toggle" id="appleThemeToggle" type="button" title="切换简约浅色 / 工业深色">◐ 外观</button>' : ''}
        <span class="badge" title="数据为学习模拟，不涉及任何真实企业数据">学习模拟数据 · 离线版</span>`;
      if (showToggle) {
        const btn = document.getElementById('appleThemeToggle');
        btn.addEventListener('click', () => {
          const light = document.body.classList.toggle('apple');
          try { localStorage.setItem('mfg_atlas_theme', light ? 'apple' : 'industrial'); } catch (e) { }
          window.S.toast(light ? '已切换：简约浅色' : '已切换：工业深色');
        });
      }
    },
    /* 学习进度（localStorage） */
    progress: {
      key: 'mfg_atlas_progress_v1',
      load() { try { return JSON.parse(localStorage.getItem(this.key) || '{}'); } catch (e) { return {}; } },
      save(o) { try { localStorage.setItem(this.key, JSON.stringify(o)); } catch (e) { } },
      isDone(id) { return !!this.load()[id]; },
      toggle(id) { const o = this.load(); if (o[id]) delete o[id]; else o[id] = 1; this.save(o); return !!o[id]; },
      count() { return Object.keys(this.load()).length; }
    },
    /* 轻提示 */
    toast(msg) {
      let t = document.querySelector('.toast');
      if (!t) { t = document.createElement('div'); t.className = 'toast'; document.body.appendChild(t); }
      t.textContent = msg; t.classList.add('show');
      clearTimeout(t._tm); t._tm = setTimeout(() => t.classList.remove('show'), 1800);
    },
    /* 参数解析：#k=v 或 query */
    hashParams() {
      const h = location.hash.replace(/^#/, '');
      const p = {};
      h.split('&').forEach(kv => { if (!kv) return; const i = kv.indexOf('='); if (i < 0) p[kv] = ''; else p[kv.slice(0, i)] = decodeURIComponent(kv.slice(i + 1)); });
      return p;
    },
    /* 离线文件下载 */
    download(filename, content, mime) {
      const blob = new Blob([content], { type: mime || 'text/plain;charset=utf-8' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = filename;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    },
    /* 单系统知识包 → Markdown（与 JSON 知识包内容同源） */
    packToMarkdown(id) {
      const SYS = (window.MFG_SYSTEMS && window.MFG_SYSTEMS.systems) || [];
      const KG = window.MFG_KNOWLEDGE || { bySystem: {} };
      const s = SYS.find(x => x.id === id), p = KG.bySystem && KG.bySystem[id];
      if (!s || !p) return '';
      const cell = v => String(v == null ? '' : v).replace(/\|/g, '\\|').replace(/\r?\n/g, ' ').trim();
      const list = arr => (arr || []).length ? (arr || []).map(x => '- ' + (typeof x === 'string' ? x : cell(JSON.stringify(x)))).join('\n') : '- —';
      const table = (head, rows) => '| ' + head.join(' | ') + ' |\n| ' + head.map(() => '---').join(' | ') + ' |\n' +
        (rows.length ? rows.map(r => '| ' + r.map(cell).join(' | ') + ' |').join('\n') : '| ' + head.map(() => '—').join(' | ') + ' |');
      const L = [];
      L.push(`# ${s.id} ${s.name}${s.abbr ? '（' + s.abbr + '）' : ''} · 单系统知识包`, '');
      L.push(`> 制造业软件集群 · 由 \`app/knowledge-data.js\` 的知识包自动导出 · 导出日期 ${new Date().toISOString().slice(0, 10)}`, '');
      L.push('## 1. 系统概览', '');
      L.push(`- **编号**：${s.id}`);
      L.push(`- **业务大类**：${s.category} ${s.category_name}`);
      L.push(`- **ISA-95 层级**：${s.layer} ${String(s.layer_name || '').replace(new RegExp('^' + s.layer + '\\s*'), '')}`);
      L.push(`- **建设优先级**：${s.priority}（P0 必建 / P1 重要 / P2 锦上添花）`);
      L.push(`- **一句话定位**：${cell(s.description)}`);
      const pr = s.project || {};
      L.push(`- **归口部门**：${cell(pr.owner)} · **部署形态**：${cell(s.deploy)} · **参考周期**：${cell(s.weeks)} · **预算量级**：${cell(s.budget)}`);
      L.push(`- **建设状态（模拟）**：${cell(pr.status)} ${pr.progress != null ? pr.progress + '%' : ''} · ${cell(pr.phase || '')}`);
      L.push(`- **参考厂商（模拟）**：${cell(pr.vendor_sim || '—')}`);
      L.push(`- **适用行业**：${(s.industries || []).join('、') || '—'}`, '');
      L.push('## 2. 业务痛点', '', list(s.pain_points), '');
      L.push('## 3. 核心功能', '', list(s.functions), '');
      L.push('## 4. 常见踩坑', '', list(s.pitfalls), '');
      L.push('## 5. 上下游与业务链路', '');
      L.push('### 5.1 上游系统', '', table(['编号', '名称', '缩写', '层级'], (p.upstream || []).map(x => [x.id, x.name, x.abbr, x.layer])), '');
      L.push('### 5.2 下游系统', '', table(['编号', '名称', '缩写', '层级'], (p.downstream || []).map(x => [x.id, x.name, x.abbr, x.layer])), '');
      L.push('### 5.3 参与的业务链路', '', table(['链路', '步骤', '角色', '动作', '产出物', '典型卡点'],
        (p.chains || []).map(c => [c.chain_id + ' ' + c.chain_name, '#' + c.step_no, c.role, c.action, c.output, c.pain])), '');
      L.push('## 6. 衡量指标（KPI）', '', table(['指标', '公式', '单位', '方向'],
        (p.kpis_info || []).map(k => [k.name, k.formula, k.unit, k.direction === 'down' ? '越低越好' : '越高越好'])), '');
      L.push('## 7. 标准与合规', '', table(['代号', '名称', '级别', '为什么适用'],
        (p.standards_info || []).map(x => [x.code, x.name, x.level, x.why])), '');
      L.push('## 8. 核心数据对象', '', table(['对象', '类型', '定义'],
        (p.objects_info || []).map(o => [o.name, o.kind, o.def])), '');
      L.push('## 9. 必须搞懂的术语', '', table(['术语', '定义'],
        (p.terms || []).map(t => [t.term || t.name, t.def])), '');
      L.push('## 10. 集成模式 / 适用行业 / 相关岗位', '');
      L.push('**集成模式**：', '', table(['编号', '名称', '适用场景'], (p.patterns || []).map(x => [x.id, x.name, x.scenario])), '');
      L.push('**适用行业**：' + ((p.industries || []).map(x => x.name).join('、') || '—'));
      L.push('**相关岗位**：' + ((p.roles || []).map(x => x.name).join('、') || '—'), '');
      L.push('## 11. 公开资源（已实测可达）', '', table(['资源', '类型', '地址', '为什么相关'],
        (s.links || []).map(l => [l.name, l.type, l.url, l.why])), '');
      L.push('## 12. 单系统建设档案', '');
      (s.docs || []).forEach(d => L.push(`- \`${d.path}\`${d.title ? ' · ' + d.title : ''}`));
      L.push('', '---', '', '> 数据为学习整理与模拟，不涉及任何真实企业数据；公式与标准解释以发布机构原文为准。');
      return L.join('\n') + '\n';
    },
    layerCls(layer) {
      return ({ 'L4': 'amber', 'L5': 'amber', 'L3': 'cyan', 'L2': 'green', 'L0/L1': 'purple' }[layer] || 'purple');
    },
    prioCls(p) { return p === 'P0' ? 'p0' : p === 'P1' ? 'p1' : 'p2'; },
    statusDot(st) {
      const m = { '已上线': 'green', '试运行': 'cyan', '建设中': 'amber', '试点中': 'purple', '立项中': 'gray', '规划中': 'gray' };
      return `<span class="tag ${m[st] || 'gray'}">${S.esc(st)}</span>`;
    },
    /* 极简 Markdown 渲染：标题、表格、代码块、列表、引用、粗体、行内代码、链接 */
    md(src) {
      const esc = S.esc;
      const lines = String(src || '').replace(/\r\n/g, '\n').split('\n');
      let out = [], i = 0, inCode = false, codeBuf = [];
      const inline = (t) => {
        t = esc(t);
        t = t.replace(/`([^`]+)`/g, '<code>$1</code>');
        t = t.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
        t = t.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (m, a, b) => {
          if (/^(https?:)?\/\//.test(b)) return `<a href="${b}" target="_blank" rel="noopener">${a}</a>`;
          return `<a href="${b}">${a}</a>`;
        });
        return t;
      };
      const flushTable = (rows) => {
        if (rows.length < 2) return;
        const head = rows[0].split('|').slice(1, -1).map(c => c.trim());
        const body = rows.slice(2).map(r => r.split('|').slice(1, -1).map(c => c.trim()));
        out.push('<table><thead><tr>' + head.map(h => `<th>${inline(h)}</th>`).join('') + '</tr></thead><tbody>' +
          body.map(r => '<tr>' + r.map(c => `<td>${inline(c)}</td>`).join('') + '</tr>').join('') + '</tbody></table>');
      };
      const used = {}; 
      const slug = (t) => { const base = String(t || '').toLowerCase().replace(/[^\p{L}\p{N}_\-\s]/gu, '').trim().replace(/\s+/g, '-'); if (used[base] === undefined) { used[base] = 0; return base; } const x = base + '-' + used[base]; used[base] += 1; return x; };
      while (i < lines.length) {
        let ln = lines[i];
        if (/^\s*<!--.*-->\s*$/.test(ln)) { i++; continue; }
        if (/^```/.test(ln)) {
          if (inCode) { out.push('<pre><code>' + esc(codeBuf.join('\n')) + '</code></pre>'); codeBuf = []; inCode = false; }
          else inCode = true;
          i++; continue;
        }
        if (inCode) { codeBuf.push(ln); i++; continue; }
        if (/^\|.*\|\s*$/.test(ln)) {
          const rows = [];
          while (i < lines.length && /^\|.*\|\s*$/.test(lines[i])) { rows.push(lines[i]); i++; }
          flushTable(rows); continue;
        }
        let m;
        if ((m = ln.match(/^(#{1,4})\s+(.*)$/))) { const hv = m[1].length; out.push(`<h${hv} id="${slug(m[2])}">${inline(m[2])}</h${hv}>`); i++; continue; }
        if (/^\s*---+\s*$/.test(ln)) { out.push('<hr>'); i++; continue; }
        if (/^>\s?/.test(ln)) {
          const buf = [];
          while (i < lines.length && /^>\s?/.test(lines[i])) { buf.push(lines[i].replace(/^>\s?/, '')); i++; }
          out.push('<blockquote>' + buf.map(inline).join('<br>') + '</blockquote>'); continue;
        }
        if (/^\s*[-*]\s+/.test(ln)) {
          const buf = [];
          while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) { buf.push(lines[i].replace(/^\s*[-*]\s+/, '')); i++; }
          out.push('<ul>' + buf.map(b => { const t = /^\[[ \]\]\s+/.test(b) ? '☐ ' + b.replace(/^\[[ \]\]\s+/, '') : /^\[[xX]\]\s+/.test(b) ? '☑ ' + b.replace(/^\[[xX]\]\s+/, '') : b; return `<li>${inline(t)}</li>`; }).join('') + '</ul>'); continue;
        }
        if (/^\s*\d+[.)]\s+/.test(ln)) {
          const buf = [];
          while (i < lines.length && /^\s*\d+[.)]\s+/.test(lines[i])) { buf.push(lines[i].replace(/^\s*\d+[.)]\s+/, '')); i++; }
          out.push('<ol>' + buf.map(b => `<li>${inline(b)}</li>`).join('') + '</ol>'); continue;
        }
        if (ln.trim() === '') { i++; continue; }
        const buf = [ln]; i++;
        while (i < lines.length && lines[i].trim() !== '' && !/^(#{1,4}\s|```|\||>|\s*[-*]\s|\s*\d+[.)]\s|\s*---+\s*$)/.test(lines[i])) { buf.push(lines[i]); i++; }
        out.push('<p>' + buf.map(inline).join('<br>') + '</p>');
      }
      if (inCode) out.push('<pre><code>' + esc(codeBuf.join('\n')) + '</code></pre>');
      return out.join('\n');
    }
  };
  window.S = S;
})();