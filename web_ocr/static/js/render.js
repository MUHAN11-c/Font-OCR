/**
 * render.js — 结果渲染函数
 * 负责：表格、统计、质量卡片、折叠切换、复选框联动
 */

// 共享状态（main.js 写入）
export let qualityData = null;
export let excludedSet = new Set();

export function setQualityData(data) {
  qualityData = data;
  excludedSet = new Set();
}

/** HTML 转义（防 XSS） */
export function esc(s) {
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}

/** 折叠/展开区块 */
export function toggleSection(wrapId) {
  const wrap = document.getElementById(wrapId);
  const arrow = document.getElementById(wrapId.replace('Wrap', 'Arrow'));
  wrap.classList.toggle('collapsed');
  if (arrow) arrow.classList.toggle('collapsed');
}

/** 全选/取消复选框 */
export function toggleAll(el) {
  const checked = el.checked;
  document.querySelectorAll('.row-check').forEach(cb => {
    cb.checked = checked;
    const idx = parseInt(cb.dataset.idx);
    if (checked) excludedSet.delete(idx);
    else excludedSet.add(idx);
  });
  refreshStats();
  filterQualityCards();
}

/** 行复选框：排除/恢复参与质量分析 */
export function onRowToggle(cb) {
  const idx = parseInt(cb.dataset.idx);
  if (cb.checked) {
    excludedSet.delete(idx);
  } else {
    excludedSet.add(idx);
  }
  document.getElementById('checkAll').checked = excludedSet.size === 0;
  refreshStats();
  filterQualityCards();
}

/** 重算统计（排除未选中的行） */
export function refreshStats() {
  const data = qualityData;
  if (!data || !data.results) return;
  let pass = 0, fail = 0;
  data.results.forEach((r, i) => {
    if (excludedSet.has(i)) return;
    const q = r.quality || {};
    if (q.blur_pass && q.continuity_pass && q.skew_pass && q.ghosting_pass) pass++;
    else fail++;
  });
  document.getElementById('statTotal').textContent = data.count - excludedSet.size;
  document.getElementById('statPass').textContent = pass;
  document.getElementById('statFail').textContent = fail;
  document.getElementById('defectTotal').textContent = fail;
}

/** 过滤质量分析卡片 */
export function filterQualityCards() {
  document.querySelectorAll('.defect-card').forEach(el => {
    const idx = parseInt(el.dataset.qidx);
    el.style.display = excludedSet.has(idx) ? 'none' : '';
  });
  toggleQualityView();
}

/** 切换质量分析显示：仅不合格 / 全部 */
export function toggleQualityView() {
  const onlyFail = document.getElementById('showFailOnly').checked;
  document.querySelectorAll('.q-pass-card').forEach(el => {
    const idx = parseInt(el.dataset.qidx);
    el.style.display = (onlyFail || excludedSet.has(idx)) ? 'none' : '';
  });
  document.querySelectorAll('.q-fail-card').forEach(el => {
    const idx = parseInt(el.dataset.qidx);
    el.style.display = excludedSet.has(idx) ? 'none' : '';
  });
}

// ── 检测标注切换：字符级 / 行级 ──
let _annotLine = '';
let _annotChar = '';
let _annotMode = localStorage.getItem('annotMode') || 'char';
let _lineData = null;   // 行级 results
let _charData = null;   // 字符级 char_results

function applyAnnotMode() {
  const canvas = document.getElementById('annotCanvas');
  const img = document.getElementById('annotImg');
  const label = document.getElementById('annotModeLabel');
  const hint = document.getElementById('adjustHint');
  const rCanvas = document.getElementById('rightCanvas');
  if (_annotMode === 'char') {
    img.style.display = 'none';
    canvas.style.display = 'block';
    if (rCanvas) rCanvas.style.display = 'block';
    if (hint) hint.style.display = 'inline';
    label.textContent = '字符级 ✓';
    label.style.color = '#3b82f6';
    if (_charData) renderCharTable(_charData);
  } else {
    canvas.style.display = 'none';
    if (rCanvas) rCanvas.style.display = 'none';
    img.style.display = 'block';
    img.src = _annotLine || _annotChar;
    if (hint) hint.style.display = 'none';
    label.textContent = '行级';
    label.style.color = '#64748b';
    if (_lineData) renderLineTable(_lineData);
  }
}

window._switchAnnot = function() {
  _annotMode = _annotMode === 'char' ? 'line' : 'char';
  localStorage.setItem('annotMode', _annotMode);
  applyAnnotMode();
  if (_lineData) {
    const data = _lineData;
    const showCount = _annotMode === 'char' && data.char_count
      ? data.char_count + ' words' : data.count + ' texts';
    document.getElementById('countBadge').innerHTML =
      showCount + ' | ' + data.size[0] + '×' + data.size[1] + ' | ' +
      '<span style="color:#16a34a">' + data.time + 's</span>';
    if (_annotMode === 'char') {
      document.getElementById('statsBar').style.display = 'none';
      document.getElementById('textTableWrap').classList.add('collapsed');
      document.getElementById('defectSection').style.display = 'none';
      document.getElementById('charGridSection').style.display = 'block';
      renderCharGrid(data.char_qualities || data.char_results || []);
    } else {
      document.getElementById('statTotal').textContent = data.count;
      document.getElementById('statPass').textContent = data.pass_count || 0;
      document.getElementById('statFail').textContent = data.fail_count || 0;
      document.getElementById('statsBar').style.display = 'flex';
      document.getElementById('textTableWrap').classList.remove('collapsed');
      document.getElementById('charGridSection').style.display = 'none';
      document.getElementById('defectSection').style.display = 'block';
      renderLineTable(data);
      renderQualityCards(data);
    }
  }
};

/** 渲染完整结果：标注图、统计、表格、质量卡片 */
export function renderResults(data) {
  _annotLine = data.annotated || '';
  _annotChar = data.char_annotated || data.annotated || '';
  applyAnnotMode();
  if (data.ocr_overlay) {
    document.getElementById('ocrOverlayImg').src = data.ocr_overlay;
  }

  // 统计徽章（根据模式显示行数或词数）
  const showCount = _annotMode === 'char' && data.char_count
    ? data.char_count + ' words'
    : data.count + ' texts';
  document.getElementById('countBadge').innerHTML =
    showCount + ' | ' +
    data.size[0] + '×' + data.size[1] + ' | ' +
    '<span style="color:#16a34a">' + data.time + 's</span>';

  // 统计条（字符级不适用，隐藏）
  if (_annotMode === 'char') {
    document.getElementById('statsBar').style.display = 'none';
    document.getElementById('defectSection').style.display = 'none';
  } else {
    document.getElementById('statTotal').textContent = data.count;
    document.getElementById('statPass').textContent = data.pass_count || 0;
    document.getElementById('statFail').textContent = data.fail_count || 0;
    document.getElementById('statsBar').style.display = 'flex';
  }

  // 存储数据供电表格切换
  _lineData = data;
  _charData = data.char_results || null;

  // 渲染表格（根据当前模式）
  if (_annotMode === 'char' && _charData) {
    document.getElementById('textTableWrap').classList.add('collapsed');
    document.getElementById('defectSection').style.display = 'none';
    document.getElementById('charGridSection').style.display = 'block';
    renderCharGrid(data.char_qualities || data.char_results || []);
  } else {
    document.getElementById('charGridSection').style.display = 'none';
    document.getElementById('textTableWrap').classList.remove('collapsed');
    renderLineTable(data);
    renderQualityCards(data);
    document.getElementById('defectSection').style.display = 'block';
  }

  // 显示结果面板
  document.getElementById('result').style.display = 'block';
}

function renderLineTable(data) {
  // 更新表头
  document.getElementById('tableHeadRow').innerHTML =
    `<th><input type="checkbox" id="checkAll" checked onchange="toggleAll(this)" title="全选/取消"></th>
     <th>#</th><th>文本</th><th>识别率</th><th>清晰度</th><th>断裂/孔洞</th><th>歪斜</th><th>重影</th>`;
  document.getElementById('checkAll').checked = excludedSet.size === 0;

  let rows = '';
  data.results.forEach((r, i) => {
    const q = r.quality || {};
    const b = (v, pass) => `<span class="${pass ? 'q-pass' : 'q-fail'}">${v}</span>`;
    rows +=
      `<tr>
        <td><input type="checkbox" class="row-check" data-idx="${i}" checked onchange="window._onRowToggle(this)"></td>
        <td>${i + 1}</td>
        <td>${esc(r.text)}</td>
        <td class="conf">${Math.round(r.confidence * 100)}%</td>
        <td>${b(q.blur, q.blur_pass)}</td>
        <td>${b(q.continuity_score, q.continuity_pass)}</td>
        <td>${b(q.skew_score ?? 1, q.skew_pass ?? true)}</td>
        <td>${b(q.ghosting_score ?? 1, q.ghosting_pass ?? true)}</td>
      </tr>`;
  });
  document.getElementById('textTable').innerHTML = rows;
  document.getElementById('checkAll').checked = excludedSet.size === 0;
}

function renderCharTable(charData) {
  // charData = char_qualities: [{char, line, quality:{cc_ok,hole_ok,gap_ok,cc,expected_cc,holes,expected_holes}, thumb, detail}, ...]
  const results = _lineData?.results || [];

  document.getElementById('tableHeadRow').innerHTML = '';

  // 按行分组
  const groups = [];
  let curLine = -1, curGroup = null;
  charData.forEach((c, i) => {
    if (c.line !== curLine) {
      curLine = c.line;
      curGroup = { line: curLine, text: results[curLine-1]?.text || '第'+curLine+'行', items: [] };
      groups.push(curGroup);
    }
    curGroup.items.push({ ...c, idx: i, q: c.quality || {}, detail: c.detail || '' });
  });

  let html = '';
  groups.forEach(g => {
    const badCount = g.items.filter(it => it.detail !== '正常').length;
    const lineId = `charLine${g.line}`;
    html += `<tr class="char-line-hd" onclick="window._toggleCharLine('${lineId}')" style="cursor:pointer;background:#f1f5f9">
      <td colspan="6" style="font-weight:600;font-size:0.82em;padding:5px 10px">
        <span id="${lineId}_arrow" style="font-size:0.7em">▼</span>
        第${g.line}行 (${g.items.length}词 · ${badCount > 0 ? `<span style="color:#dc2626">${badCount}异常</span>` : '<span style="color:#16a34a">正常</span>'})
        <span style="font-weight:400;color:#94a3b8;font-size:0.85em;margin-left:6px">${esc(g.text.substring(0, 50))}${g.text.length > 50 ? '…' : ''}</span>
      </td></tr>`;

    g.items.forEach(it => {
      const q = it.q;
      const allOk = q.cc_ok && q.hole_ok && q.gap_ok;
      const ccTxt = q.cc != null ? `${q.cc}/${q.expected_cc}` : '-';
      const holeTxt = q.holes != null ? `${q.holes}/${q.expected_holes}` : '-';
      html += `<tr class="char-row ${lineId}_row" style="${allOk ? '' : 'background:#fef2f2'}">
        <td style="width:20px;text-align:center;font-size:0.75em;color:#94a3b8">${it.idx + 1}</td>
        <td style="font-weight:600;font-size:0.82em">${it.thumb ? `<img src="${it.thumb}" style="height:16px;vertical-align:middle;margin-right:3px">` : ''}${esc(it.char || it.text || '?')}</td>
        <td style="width:50px;font-size:0.75em;color:#94a3b8">L${it.line}</td>
        <td style="width:50px;font-size:0.75em;color:${q.cc_ok ? '#16a34a' : '#dc2626'};font-weight:${q.cc_ok ? '400' : '600'}">${ccTxt}</td>
        <td style="width:50px;font-size:0.75em;color:${q.hole_ok ? '#16a34a' : '#dc2626'};font-weight:${q.hole_ok ? '400' : '600'}">${holeTxt}</td>
        <td style="font-size:0.75em">${allOk ? '<span style="color:#16a34a">✅</span>' : '<span style="color:#dc2626">'+esc(it.detail)+'</span>'}</td>
      </tr>`;
    });
  });

  document.getElementById('textTable').innerHTML = html;
}

// 切换行展开/折叠
let _collapsedCharLines = {};
window._toggleCharLine = function(lineId) {
  _collapsedCharLines[lineId] = !_collapsedCharLines[lineId];
  const rows = document.querySelectorAll(`.${lineId}_row`);
  const arrow = document.getElementById(lineId + '_arrow');
  rows.forEach(r => { r.style.display = _collapsedCharLines[lineId] ? 'none' : ''; });
  if (arrow) arrow.textContent = _collapsedCharLines[lineId] ? '▶' : '▼';
};

/** 字符级质量卡片 — 紧凑行内表格 + 仅异常筛选 */
let _charShowAll = false;

function renderCharQualityCards(charQualities) {
  const defectSection = document.getElementById('defectSection');
  const defectCards = document.getElementById('defectCards');
  if (!charQualities || charQualities.length === 0) {
    defectSection.style.display = 'none';
    return;
  }
  defectSection.style.display = 'block';

  const badCount = charQualities.filter(c => c.detail !== '正常').length;
  document.getElementById('defectTotal').textContent = badCount;

  const groups = {};
  charQualities.forEach(c => {
    const k = c.line;
    if (!groups[k]) groups[k] = [];
    groups[k].push(c);
  });

  let html = `<div style="font-size:0.8em;margin-bottom:8px;color:#64748b">
    ${charQualities.length}字符 · ${badCount}异常 ·
    <label style="cursor:pointer;color:#3b82f6;user-select:none">
      <input type="checkbox" id="charShowAll" ${_charShowAll ? 'checked' : ''}
             onchange="window._toggleCharView()"> 显示全部
    </label>
  </div>`;

  for (const [line, chars] of Object.entries(groups)) {
    const visChars = _charShowAll ? chars : chars.filter(c => c.detail !== '正常');
    if (visChars.length === 0) continue;

    html += `<div style="margin-bottom:8px">
      <div style="font-weight:600;font-size:0.75em;color:#1e293b;margin-bottom:3px">
        ▸ 第${line}行 (${visChars.length}/${chars.length}字符)
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:3px">`;

    visChars.forEach(c => {
      const q = c.quality;
      const allOk = q.cc_ok && q.hole_ok && q.gap_ok;
      const bg = allOk ? '#f0fdf4' : '#fef2f2';
      const border = allOk ? '#bbf7d0' : '#fecaca';
      const charId = `char_${c.line}_${esc(c.char)}`;
      // 异常字符显示详细过程图
      let detailImgs = '';
      if (!allOk) {
        detailImgs = `<div style="display:flex;gap:4px;margin-top:4px">
          ${c.thumb ? `<figure style="margin:0;text-align:center"><img src="${c.thumb}" style="height:50px;border:1px solid #e2e8f0;border-radius:4px" title="二值图"><figcaption style="font-size:0.6em;color:#94a3b8">二值</figcaption></figure>` : ''}
          ${c.cc_vis ? `<figure style="margin:0;text-align:center"><img src="${c.cc_vis}" style="height:50px;border:1px solid #e2e8f0;border-radius:4px" title="连通域着色"><figcaption style="font-size:0.6em;color:#94a3b8">CC着色</figcaption></figure>` : ''}
          ${c.edge_vis ? `<figure style="margin:0;text-align:center"><img src="${c.edge_vis}" style="height:50px;border:1px solid #e2e8f0;border-radius:4px" title="边缘检测"><figcaption style="font-size:0.6em;color:#94a3b8">边缘</figcaption></figure>` : ''}
        </div>`;
      }
      html += `<div id="${charId}" style="display:inline-flex;flex-direction:column;align-items:center;
        background:${bg};border:1px solid ${border};
        border-radius:8px;padding:5px 8px;font-size:0.85em;min-width:70px">
        <span style="display:inline-flex;align-items:center;gap:4px">
          ${c.thumb ? `<img src="${c.thumb}" style="height:28px;width:auto;border-radius:3px;vertical-align:middle">` : ''}
          <b style="font-size:1em">${esc(c.char)}</b>
        </span>
        ${allOk ? '' : `<span style="color:#dc2626;font-weight:600;font-size:0.85em">${c.detail}</span>`}
        ${detailImgs}
      </div>`;
    });

    html += `</div></div>`;
  }

  if (!_charShowAll && badCount === 0) {
    html += `<div style="color:#16a34a;padding:8px">✅ 全部 ${charQualities.length} 个字符正常</div>`;
  }

  defectCards.innerHTML = html;
}

window._toggleCharView = function() {
  _charShowAll = document.getElementById('charShowAll')?.checked ?? false;
  if (_lineData?.char_qualities) {
    renderCharQualityCards(_lineData.char_qualities);
  }
};

// ── 字符网格 ──
let _charGridShowOk = true;

function renderCharGrid(charQualities) {
  const grid = document.getElementById('charGrid');
  const summary = document.getElementById('charGridSummary');
  if (!charQualities || charQualities.length === 0) {
    grid.innerHTML = '<div style="color:#94a3b8;padding:8px">暂无字符数据</div>';
    summary.textContent = '';
    return;
  }

  const results = _lineData?.results || [];

  // 统计
  const total = charQualities.length;
  const bad = charQualities.filter(c => (c.detail || '正常') !== '正常').length;
  const normal = total - bad;
  summary.textContent = bad + ' 异常 / ' + total + ' 字符';

  // 按行分组
  const groups = [];
  let curLine = -1, curGroup = null;
  charQualities.forEach((c, i) => {
    if (c.line !== curLine) {
      curLine = c.line;
      const lineText = results[curLine - 1]?.text || ('第' + curLine + '行');
      curGroup = { line: curLine, text: lineText, items: [] };
      groups.push(curGroup);
    }
    const q = c.quality || {};
    curGroup.items.push({
      ...c, idx: i,
      isOk: (c.detail || '正常') === '正常',
      cc: q.cc != null ? q.cc : '-',
      expCc: q.expected_cc != null ? q.expected_cc : '-',
      holes: q.holes != null ? q.holes : '-',
      expHoles: q.expected_holes != null ? q.expected_holes : '-',
    });
  });

  let html = '';
  groups.forEach(g => {
    const lineBad = g.items.filter(it => !it.isOk).length;
    const lineId = 'cg_line_' + g.line;

    html += '<div class="char-grid-line">';
    html += '<div class="char-grid-line-hd" onclick="window._toggleCharLine(\'' + lineId + '\')">';
    html += '<span id="' + lineId + '_arrow" style="font-size:0.7em">▼</span>';
    html += '第' + g.line + '行';
    if (lineBad > 0) {
      html += ' <span style="color:#dc2626;font-size:0.85em">' + lineBad + '异常</span>';
    } else {
      html += ' <span style="color:#16a34a;font-size:0.85em">正常</span>';
    }
    html += '<span class="line-text">' + esc(g.text.substring(0, 60)) + '</span>';
    html += '</div>';

    html += '<div class="char-grid-row ' + lineId + '_row">';
    g.items.forEach(it => {
      if (!_charGridShowOk && it.isOk) return;
      const cellClass = it.isOk ? 'ok' : 'bad';
      const ccInfo = it.cc + '/' + it.expCc;
      const charId = 'cell_' + g.line + '_' + it.idx;

      html += '<div class="char-cell ' + cellClass + '" id="' + charId + '"';
      html += ' onclick="window._expandCharCell(\'' + charId + '\')"';
      html += ' title="' + esc(it.char || '?') + ' | CC:' + ccInfo + ' | ' + esc(it.detail || '正常') + '"';
      html += '>';

      // 缩略图
      if (it.thumb) {
        html += '<img class="char-thumb" src="' + it.thumb + '" alt="' + esc(it.char || '') + '">';
      } else {
        html += '<div class="char-thumb" style="width:28px;height:28px;background:#f1f5f9;display:flex;align-items:center;justify-content:center;border-radius:3px">';
        html += '<span style="font-size:0.7em;color:#94a3b8">' + esc(it.char || '?') + '</span></div>';
      }

      // 字符名 + CC信息
      html += '<span class="char-label">' + esc(it.char || '?') + '</span>';
      html += '<span class="char-cc">' + ccInfo + '</span>';

      // 异常详情图 (默认隐藏, 点击展开)
      if (!it.isOk) {
        html += '<div class="char-detail-imgs">';
        if (it.cc_vis) {
          html += '<figure style="margin:0"><img src="' + it.cc_vis + '"><figcaption>CC着色</figcaption></figure>';
        }
        if (it.edge_vis) {
          html += '<figure style="margin:0"><img src="' + it.edge_vis + '"><figcaption>边缘</figcaption></figure>';
        }
        html += '<span style="font-size:0.6em;color:#dc2626;text-align:center;max-width:60px">' + esc(it.detail || '') + '</span>';
        html += '</div>';
      }

      html += '</div>';
    });
    html += '</div></div>';
  });

  grid.innerHTML = html;
}

window._expandCharCell = function(cellId) {
  const cell = document.getElementById(cellId);
  if (!cell) return;
  // 关闭其他已展开的
  document.querySelectorAll('.char-cell.expanded').forEach(el => {
    if (el.id !== cellId) el.classList.remove('expanded');
  });
  cell.classList.toggle('expanded');
};

window._toggleCharGrid = function() {
  _charGridShowOk = document.getElementById('charGridShowOk')?.checked ?? true;
  if (_lineData?.char_qualities) {
    renderCharGrid(_lineData.char_qualities);
  }
};

function renderQualityCards(data) {
  const defectSection = document.getElementById('defectSection');
  const defectCards = document.getElementById('defectCards');

  if (!data.quality_visuals || data.quality_visuals.length === 0) {
    defectSection.style.display = 'none';
    return;
  }

  let cards = '';
  data.quality_visuals.forEach(item => {
    const q = item.quality;
    const v = item.visuals;
    const allPass = q.blur_pass &&            q.continuity_pass && q.skew_pass && q.ghosting_pass;
    const icon = allPass ? '✅' : '❌';
    const cardClass = allPass ? '' : 'style="border-left:3px solid #dc2626"';

    // 前后端一致：缺陷类型命名与 stroke_analyzer.py 的 detail 完全对齐
    const issues = [];
    if (!q.blur_pass) issues.push(`模糊(${q.blur})`);
    if (!q.continuity_pass) { const cd = q.detail || ''; const info = cd.includes('孔洞') ? '孔洞异常' : cd.includes('碎片') ? '笔画断裂' : '断裂/孔洞'; issues.push(`${info}(${q.continuity_score})`); }
    if (!q.skew_pass) issues.push(`歪斜(${(q.angle_deg ?? 0).toFixed(1)}°)`);
    if (!q.ghosting_pass) issues.push(`重影(密度${(q.edge_density ?? 0).toFixed(1)})`);
    const issueText = issues.length > 0 ? ` — ⚠ ${issues.join('、')}` : '';

    const detail = q.detail || '';
    // 将后端 detail 按分号拆分为多行，更清晰
    const detailLines = detail ? detail.split('；').filter(d => d.trim()) : [];
    const reasonHtml = detailLines.length > 0
      ? `<div class="defect-reason">${detailLines.map(d => `<div>🔹 ${esc(d.trim())}</div>`).join('')}</div>` : '';

    cards += `<div class="defect-card ${allPass ? 'q-pass-card' : 'q-fail-card'}" data-qidx="${item.index}" ${cardClass}>
      <h4>${icon} ${esc(item.text)}${issueText}</h4>
      ${reasonHtml}
      <div class="defect-imgs">
        ${v.compare_crop ? `<figure class="wide"><img src="${v.compare_crop}" style="max-height:240px"><figcaption>① 原图/模板对比</figcaption></figure>` : ''}
        ${v.denoise ? `<figure class="wide"><img src="${v.denoise}" style="max-height:240px"><figcaption>② 中值滤波去噪</figcaption></figure>` : ''}
        ${v.clahe ? `<figure class="wide"><img src="${v.clahe}" style="max-height:240px"><figcaption>③ CLAHE对比度增强</figcaption></figure>` : ''}
        ${v.compare_binary ? `<figure class="wide"><img src="${v.compare_binary}" style="max-height:240px"><figcaption>④ 二值化对比</figcaption></figure>` : ''}
      </div>
      <div class="defect-imgs" style="margin-top:8px">
        ${q.coverage_map ? `<figure><img src="${q.coverage_map}" style="max-height:160px"><figcaption>⑤ 覆盖率(参考)</figcaption></figure>` : ''}
        ${q.continuity_map ? `<figure><img src="${q.continuity_map}" style="max-height:160px"><figcaption>⑥ 连续性/孔洞</figcaption></figure>` : ''}
      </div>
      ${v.defect_marked ? `<div class="defect-imgs" style="margin-top:8px"><figure class="wide" style="border:2px solid ${allPass ? '#16a34a' : '#dc2626'}"><img src="${v.defect_marked}" style="max-height:260px"><figcaption style="font-weight:600;color:${allPass ? '#16a34a' : '#dc2626'}">🔍 ⑦ 缺陷标注</figcaption></figure></div>` : ''}
      </div></div>`;
  });
  defectCards.innerHTML = cards;
  defectSection.style.display = 'block';
  document.getElementById('defectTotal').textContent = data.fail_count || 0;
  toggleQualityView();
}

// ═══════════════════════════════════════════════════════════════
// 字符框手动微调 — 行级连续共享边界 Canvas 拖拽
// ═══════════════════════════════════════════════════════════════

let _adjImageHash = '';
let _adjLines = [];       // [{chars: [...], bounds: [x0,x1,...,xn]}, ...]
let _adjOffsets = {};     // {line_bound: px}  共享边界偏移量
let _adjCanvas = null, _adjCtx = null, _adjScale = 1, _adjImg = null;
let _adjDrag = null;      // {line, bound, startX, startOff}

const ADJ_COLORS = [
  [220,50,50],[50,160,50],[50,100,220],[200,130,0],
  [160,50,180],[0,160,160],[200,100,50],[100,50,200]
];

// ── 按 y 坐标分组为行 ──
function _groupByLine(boxes) {
  if (!boxes.length) return [];
  const lines = [];
  let cur = [];
  let lastY = boxes[0].y;
  boxes.forEach((b, i) => {
    if (Math.abs(b.y - lastY) > 30 && cur.length) {
      lines.push(cur);
      cur = [];
    }
    cur.push({...b, _idx: i});
    lastY = b.y;
  });
  if (cur.length) lines.push(cur);
  return lines.map(chars => {
    const bounds = [];
    chars.forEach((c, j) => {
      if (j === 0) bounds.push(c.x);
      bounds.push(c.x + c.w);
    });
    return { chars, bounds };
  });
}

// ── 计算每个字符的当前左右边界 ──
function _charEdges(line, ci) {
  const offL = _adjOffsets[`${line}_${ci}`] || 0;
  const offR = _adjOffsets[`${line}_${ci+1}`] || 0;
  return {
    left: line.bounds[ci] + offL,
    right: line.bounds[ci+1] + offR,
  };
}

export function renderAdjustPanel(data) {
  _adjImageHash = data.image_hash || '';
  _adjLines = _groupByLine(data.char_boxes || []);
  // 从旧格式迁移
  const saved = data.char_margins || {};
  _adjOffsets = {};
  Object.entries(saved).forEach(([k, v]) => {
    if (typeof v === 'object' && v.left !== undefined) {
      // 旧格式 char_idx:{left,right} → 新格式 line_bound:offset
      // 近似转换
    } else {
      _adjOffsets[k] = v;
    }
  });

  _adjCanvas = document.getElementById('annotCanvas');
  if (!_adjCanvas || !_adjLines.length) return;
  _adjCtx = _adjCanvas.getContext('2d');

  const origImg = document.getElementById('origImg');
  if (!origImg || !origImg.complete) {
    origImg.onload = () => _initCanvas();
    return;
  }
  _initCanvas();
}

function _initCanvas() {
  const origImg = document.getElementById('origImg');
  _adjImg = origImg;
  const nw = _adjImg.naturalWidth, nh = _adjImg.naturalHeight;
  const mainEl = document.querySelector('.main');
  const availW = mainEl ? mainEl.clientWidth - 20 : _adjCanvas.parentElement.clientWidth;
  _adjScale = Math.max(1.5, availW / nw);
  _adjCanvas.width = nw;
  _adjCanvas.height = nh;
  _adjCanvas.style.width = (nw * _adjScale) + 'px';
  _adjCanvas.style.height = (nh * _adjScale) + 'px';
  _drawCanvas();
  _bindMouse();
}

function _drawCanvas() {
  const ctx = _adjCtx;
  ctx.clearRect(0, 0, _adjCanvas.width, _adjCanvas.height);
  ctx.drawImage(_adjImg, 0, 0);

  _adjLines.forEach((line, li) => {
    const color = ADJ_COLORS[li % ADJ_COLORS.length];
    const y = line.chars[0].y;
    const h = line.chars[0].h;

    // 行内半透明底色带
    const lx = line.bounds[0] + (_adjOffsets[`${li}_0`] || 0);
    const rx = line.bounds[line.bounds.length-1] + (_adjOffsets[`${li}_${line.bounds.length-1}`] || 0);
    ctx.fillStyle = `rgba(${color[0]},${color[1]},${color[2]},0.10)`;
    ctx.fillRect(lx, y, rx - lx, h);

    // 竖线边界
    for (let bi = 0; bi <= line.chars.length; bi++) {
      const bx = line.bounds[bi] + (_adjOffsets[`${li}_${bi}`] || 0);
      const changed = (_adjOffsets[`${li}_${bi}`] || 0) !== 0;
      ctx.strokeStyle = changed ? '#dc2626' : `rgba(${color[0]},${color[1]},${color[2]},0.5)`;
      ctx.lineWidth = changed ? 2 : 0.8;
      ctx.beginPath();
      ctx.moveTo(bx, y);
      ctx.lineTo(bx, y + h);
      ctx.stroke();
      // 小把手
      const isHover = _adjHover && _adjHover.line === li && _adjHover.bound === bi;
      ctx.fillStyle = isHover ? '#3b82f6' : (changed ? '#dc2626' : 'rgba(100,100,100,0.3)');
      ctx.fillRect(bx - 2, y, 5, 6);
      ctx.fillRect(bx - 2, y + h - 6, 5, 6);
    }
  });

  _drawRightPanel();
  _updateStatus();
}

function _drawRightPanel() {
  const rCanvas = document.getElementById('rightCanvas');
  if (!rCanvas) return;
  const w = _adjCanvas.width, h = _adjCanvas.height;
  rCanvas.width = w; rCanvas.height = h;
  rCanvas.style.width = _adjCanvas.style.width;
  rCanvas.style.height = _adjCanvas.style.height;
  const ctx = rCanvas.getContext('2d');
  ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, w, h);

  _adjLines.forEach((line, li) => {
    const y = line.chars[0].y, bh = line.chars[0].h;
    const color = ADJ_COLORS[li % ADJ_COLORS.length];
    // 底色带
    const lx = line.bounds[0] + (_adjOffsets[`${li}_0`] || 0);
    const rx = line.bounds[line.bounds.length-1] + (_adjOffsets[`${li}_${line.bounds.length-1}`] || 0);
    ctx.fillStyle = `rgba(${color[0]},${color[1]},${color[2]},0.06)`;
    ctx.fillRect(lx, y, rx - lx, bh);
    // 竖线
    for (let bi = 0; bi <= line.chars.length; bi++) {
      const bx = line.bounds[bi] + (_adjOffsets[`${li}_${bi}`] || 0);
      ctx.strokeStyle = `rgba(${color[0]},${color[1]},${color[2]},0.3)`;
      ctx.lineWidth = 0.5;
      ctx.beginPath(); ctx.moveTo(bx, y); ctx.lineTo(bx, y + bh); ctx.stroke();
    }
    // 文字
    line.chars.forEach((ch, ci) => {
      const e = _charEdges(line, ci);
      const x = e.left, bw = e.right - e.left;
      if (bw > 12 && ch.char) {
        ctx.fillStyle = '#1e293b';
        ctx.font = `bold ${Math.max(9, bh*0.55)}px sans-serif`;
        ctx.textAlign = 'center';
        ctx.fillText(ch.char, x + bw/2, y + bh/2 + 4);
      }
    });
  });
}

let _adjHover = null;  // {line, bound} for hover highlight

function _bindMouse() {
  const c = _adjCanvas;
  c.addEventListener('pointerdown', e => {
    const pos = _eventPos(e);
    // 先检查边界命中，再检查字符区域命中
    let hit = _hitBoundary(pos.x, pos.y);
    if (!hit) hit = _hitCharEdge(pos.x, pos.y);
    if (hit) {
      _adjDrag = { line: hit.line, bound: hit.bound, startX: pos.x,
                   startOff: _adjOffsets[`${hit.line}_${hit.bound}`] || 0 };
      c.setPointerCapture(e.pointerId);
      c.style.cursor = 'ew-resize';
      c.style.touchAction = 'none';
      e.preventDefault(); e.stopPropagation();
    }
  });
  c.addEventListener('pointermove', e => {
    const pos = _eventPos(e);
    if (_adjDrag) {
      const dx = Math.round((pos.x - _adjDrag.startX) / _adjScale);
      _adjOffsets[`${_adjDrag.line}_${_adjDrag.bound}`] =
        Math.max(-10, Math.min(15, _adjDrag.startOff + dx));
      _drawCanvas();
      e.preventDefault();
    } else {
      let hit = _hitBoundary(pos.x, pos.y);
      if (!hit) hit = _hitCharEdge(pos.x, pos.y);
      if (hit && (!_adjHover || _adjHover.line !== hit.line || _adjHover.bound !== hit.bound)) {
        _adjHover = hit;
        _drawCanvas();
      } else if (!hit && _adjHover) {
        _adjHover = null;
        _drawCanvas();
      }
      c.style.cursor = hit ? 'ew-resize' : 'default';
    }
  });
  const end = e => {
    if (_adjDrag && e.pointerId !== undefined) c.releasePointerCapture(e.pointerId);
    _adjDrag = null; _adjHover = null;
    c.style.cursor = 'default'; c.style.touchAction = '';
    _drawCanvas();
  };
  c.addEventListener('pointerup', end);
  c.addEventListener('pointercancel', end);

  // 键盘微调：hover 时用 ← → 调整
  c.tabIndex = 0;
  c.addEventListener('keydown', e => {
    if (!_adjHover) return;
    const key = `${_adjHover.line}_${_adjHover.bound}`;
    const cur = _adjOffsets[key] || 0;
    if (e.key === 'ArrowLeft') { _adjOffsets[key] = Math.max(-10, cur - 1); _drawCanvas(); e.preventDefault(); }
    if (e.key === 'ArrowRight') { _adjOffsets[key] = Math.min(15, cur + 1); _drawCanvas(); e.preventDefault(); }
  });
}

// 字符区域命中：点击字符靠近左/右边缘 → 触发对应边界拖拽
function _hitCharEdge(px, py) {
  const R = 15;
  for (let li = 0; li < _adjLines.length; li++) {
    const line = _adjLines[li];
    const y = line.chars[0].y, h = line.chars[0].h;
    if (py < y || py > y + h) continue;
    for (let ci = 0; ci < line.chars.length; ci++) {
      const e = _charEdges(line, ci);
      const x = e.left, bw = e.right - e.left;
      if (bw < 2) continue;
      // 点在字符框内
      if (px >= x && px <= x + bw) {
        const dL = px - x, dR = (x + bw) - px;
        if (dL < dR && dL < R) return { line: li, bound: ci };       // 靠近左边
        if (dR <= dL && dR < R) return { line: li, bound: ci + 1 };  // 靠近右边
        // 中间区域：窄字符默认选左边界
        if (bw < 25) return { line: li, bound: ci };
      }
    }
  }
  return null;
}

function _eventPos(e) {
  const rect = _adjCanvas.getBoundingClientRect();
  return { x: (e.clientX - rect.left) / _adjScale, y: (e.clientY - rect.top) / _adjScale };
}

function _hitBoundary(px, py) {
  const R = 10;  // 命中半径
  for (let li = 0; li < _adjLines.length; li++) {
    const line = _adjLines[li];
    const y = line.chars[0].y, h = line.chars[0].h;
    // y 范围放宽一点方便命中
    if (py < y - 4 || py > y + h + 4) continue;
    for (let bi = 0; bi <= line.chars.length; bi++) {
      const bx = line.bounds[bi] + (_adjOffsets[`${li}_${bi}`] || 0);
      if (Math.abs(px - bx) < R) return { line: li, bound: bi };
    }
  }
  return null;
}

function _updateStatus() {
  const el = document.getElementById('adjustStatus');
  if (!el) return;
  let c = 0;
  Object.values(_adjOffsets).forEach(v => { if (v !== 0) c++; });
  el.textContent = c > 0 ? `${c}个边界已调整` : '';
}

window._saveAdjust = async function() {
  if (!_adjImageHash) { alert('无图像标识'); return; }
  const clean = {};
  Object.entries(_adjOffsets).forEach(([k, v]) => { if (v !== 0) clean[k] = v; });
  try {
    const res = await fetch(`/char_adjustments/${_adjImageHash}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ char_margins: clean }),
    });
    if (res.ok) alert('✅ 已保存！');
    else alert('保存失败');
  } catch(e) { alert('保存失败: ' + e.message); }
};

window._resetAdjust = function() { _adjOffsets = {}; _drawCanvas(); };
