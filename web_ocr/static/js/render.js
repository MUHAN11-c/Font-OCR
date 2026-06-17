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

/** 渲染完整结果：标注图、统计、表格、质量卡片 */
export function renderResults(data) {
  // 标注图
  document.getElementById('annotImg').src = data.annotated;
  if (data.ocr_overlay) {
    document.getElementById('ocrOverlayImg').src = data.ocr_overlay;
  }

  // 统计徽章
  document.getElementById('countBadge').innerHTML =
    data.count + ' texts | ' +
    data.size[0] + '×' + data.size[1] + ' | ' +
    '<span style="color:#16a34a">' + data.time + 's</span>';

  // 统计条
  document.getElementById('statTotal').textContent = data.count;
  document.getElementById('statPass').textContent = data.pass_count || 0;
  document.getElementById('statFail').textContent = data.fail_count || 0;
  document.getElementById('statsBar').style.display = 'flex';

  // 渲染表格
  renderTable(data);

  // 渲染质量卡片
  renderQualityCards(data);

  // 显示结果面板
  document.getElementById('result').style.display = 'block';
}

function renderTable(data) {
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
}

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
        ${v.compare_crop ? `<figure class="wide"><img src="${v.compare_crop}"><figcaption>① 原图/模板对比</figcaption></figure>` : ''}
        ${v.denoise ? `<figure class="wide"><img src="${v.denoise}"><figcaption>② 中值滤波去噪</figcaption></figure>` : ''}
        ${v.clahe ? `<figure class="wide"><img src="${v.clahe}"><figcaption>③ CLAHE对比度增强</figcaption></figure>` : ''}
        ${v.compare_binary ? `<figure class="wide"><img src="${v.compare_binary}"><figcaption>④ 二值化对比</figcaption></figure>` : ''}
      </div>
      <div class="defect-imgs" style="margin-top:6px">
        ${q.coverage_map ? `<figure><img src="${q.coverage_map}"><figcaption>⑤ 覆盖率(参考)</figcaption></figure>` : ''}
        ${q.continuity_map ? `<figure><img src="${q.continuity_map}"><figcaption>⑥ 连续性/孔洞</figcaption></figure>` : ''}
      </div>
      ${v.defect_marked ? `<div class="defect-imgs" style="margin-top:6px"><figure class="wide" style="border:2px solid ${allPass ? '#16a34a' : '#dc2626'}"><img src="${v.defect_marked}"><figcaption style="font-weight:600;color:${allPass ? '#16a34a' : '#dc2626'}">🔍 ⑦ 缺陷标注</figcaption></figure></div>` : ''}
      </div></div>`;
  });
  defectCards.innerHTML = cards;
  defectSection.style.display = 'block';
  document.getElementById('defectTotal').textContent = data.fail_count || 0;
  toggleQualityView();
}
