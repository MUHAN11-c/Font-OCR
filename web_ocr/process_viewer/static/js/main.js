/**
 * main.js — OCR 18 阶段过程可视化
 */

const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('fileInput');
const loading = document.getElementById('loading');
const errorBox = document.getElementById('errorBox');
const stagesContainer = document.getElementById('stagesContainer');
const uploadSection = document.getElementById('uploadSection');
const devBadge = document.getElementById('devBadge');
const timelineList = document.getElementById('timelineList');
const tlProgress = document.getElementById('tlProgress');
const lightbox = document.getElementById('lightbox');
const lightboxImg = document.getElementById('lightboxImg');
const lightboxClose = document.getElementById('lightboxClose');

// ═══════════ 初始化 ═══════════
async function init() {
  try {
    const res = await fetch('/info');
    const info = await res.json();
    devBadge.textContent = `PP-OCRv6 · ${info.device || 'cpu'} · Paddle ${info.paddle_version}`;
  } catch (e) {
    devBadge.textContent = 'PP-OCRv6';
  }
}

// ═══════════ 上传 ═══════════
dropzone.addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', e => { if (e.target.files[0]) handleFile(e.target.files[0]); });
dropzone.addEventListener('dragover', e => { e.preventDefault(); dropzone.classList.add('drag-over'); });
dropzone.addEventListener('dragleave', () => dropzone.classList.remove('drag-over'));
dropzone.addEventListener('drop', e => {
  e.preventDefault(); dropzone.classList.remove('drag-over');
  if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
});

async function handleFile(file) {
  loading.classList.add('show');
  errorBox.classList.remove('show'); errorBox.textContent = '';
  stagesContainer.classList.remove('show'); stagesContainer.innerHTML = '';
  uploadSection.style.display = 'none';

  try {
    const fd = new FormData(); fd.append('image', file);
    const res = await fetch('/api/process', { method: 'POST', body: fd });
    if (!res.ok) { const e = await res.json(); throw new Error(e.error || e.detail || `HTTP ${res.status}`); }
    const data = await res.json();
    renderAll(data);
  } catch (e) {
    errorBox.textContent = '❌ ' + e.message; errorBox.classList.add('show');
    uploadSection.style.display = 'block';
  } finally {
    loading.classList.remove('show');
  }
}

// ═══════════ 渲染 ═══════════
function renderAll(data) {
  const stages = data.stages;
  stagesContainer.innerHTML = '';
  stagesContainer.classList.add('show');
  tlProgress.textContent = `0 / ${stages.length}`;

  // 构建时间线
  const tlFrag = document.createDocumentFragment();
  stages.forEach(s => {
    const a = document.createElement('a');
    a.className = 'tl-step'; a.dataset.stage = s.stage;
    a.innerHTML = `<span class="tl-num s${s.stage}">${s.stage}</span><span class="tl-label">${s.icon || ''} ${s.title}</span>`;
    tlFrag.appendChild(a);
  });
  timelineList.innerHTML = ''; timelineList.appendChild(tlFrag);

  // 构建阶段卡片
  const frag = document.createDocumentFragment();
  stages.forEach(s => {
    const card = document.createElement('div');
    card.className = 'stage-card'; card.id = `stage-${s.stage}`;

    let techRows = '';
    if (s.tech) {
      for (const [k, v] of Object.entries(s.tech)) {
        techRows += `<tr><th>${esc(k)}</th><td>${esc(String(v))}</td></tr>`;
      }
    }

    card.innerHTML = `
      <div class="stage-card-header" onclick="toggleCard(this)">
        <span class="stage-icon">${s.icon || '📌'}</span>
        <span class="stage-badge s${s.stage}">${s.stage}</span>
        <h3>${esc(s.title)}</h3>
        <span class="collapse-arrow">▼</span>
      </div>
      <div class="stage-card-body">
        ${s.image ? `<div class="stage-image-wrap"><img src="${s.image}" alt="${esc(s.title)}" loading="lazy" onclick="openLightbox(this.src)" onerror="this.style.display='none'" title="点击放大"></div>` : ''}
        <div class="stage-description">${esc(s.desc)}</div>
        ${techRows ? `<details class="tech-details"><summary>🔧 技术参数</summary><table class="tech-table"><tbody>${techRows}</tbody></table></details>` : ''}
      </div>
    `;
    frag.appendChild(card);
  });
  stagesContainer.appendChild(frag);

  // 滚动到第一个阶段
  setTimeout(() => {
    const first = document.querySelector('.stage-card');
    if (first) first.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }, 150);
}

// ═══════════ 时间线交互 ═══════════
timelineList.addEventListener('click', e => {
  const step = e.target.closest('.tl-step');
  if (!step) return;
  const card = document.getElementById(`stage-${step.dataset.stage}`);
  if (card) card.scrollIntoView({ behavior: 'smooth', block: 'start' });
});

let scrollT = null;
window.addEventListener('scroll', () => {
  if (scrollT) return;
  scrollT = setTimeout(() => { scrollT = null; highlightCurrent(); }, 80);
});

function highlightCurrent() {
  const cards = document.querySelectorAll('.stage-card');
  let cur = -1;
  cards.forEach(c => {
    const top = c.getBoundingClientRect().top;
    if (top <= 160) cur = parseInt(c.id.replace('stage-', ''));
  });
  document.querySelectorAll('.tl-step').forEach(el => {
    el.classList.toggle('active', parseInt(el.dataset.stage) === cur);
  });
  if (cur >= 0) tlProgress.textContent = `${cur + 1} / ${document.querySelectorAll('.stage-card').length}`;
}

// ═══════════ 图片灯箱 ═══════════
function openLightbox(src) {
  lightboxImg.src = src; lightbox.classList.add('show');
}
lightboxClose.addEventListener('click', () => lightbox.classList.remove('show'));
lightbox.addEventListener('click', e => { if (e.target === lightbox) lightbox.classList.remove('show'); });
document.addEventListener('keydown', e => { if (e.key === 'Escape') lightbox.classList.remove('show'); });

// ═══════════ 卡片折叠 ═══════════
function toggleCard(header) {
  header.closest('.stage-card').classList.toggle('collapsed');
}

function esc(s) {
  if (!s) return '';
  const d = document.createElement('div'); d.textContent = s; return d.innerHTML;
}

init();
