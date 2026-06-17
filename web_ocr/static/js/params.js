/**
 * params.js — 参数滑块管理 + localStorage 持久化 + 后端同步
 *
 * 参数持久化策略：
 *   1. 前端 localStorage（优先，刷新不丢失）
 *   2. 后端 runtime_params.json（服务重启恢复）
 *   3. config.py 默认值（最终兜底）
 *
 * 参数维度（4 质量 + 1 识别）：
 *   rec_score_min / blur_min / uniformity_min / continuity_min / skew_max / ghosting_max
 */

import { fetchQualityParams, setQualityParams } from './api.js';

// 默认值（与 config.py 一致）
const PARAM_DEFAULTS = {
  rec_score_min: 0.80,
  blur_min: 0.40,
  continuity_min: 0.30,
  skew_max: 3.0,
  ghosting_max: 2.8,
};
const PARAM_KEY = 'quality_params';

// DOM 引用
let recMin, blurMin, continuityMin, skewMax, ghostingMax;
let recVal, blurVal, continuityVal, skewVal, ghostingVal;

export function initParams() {
  recMin = document.getElementById('recMin');
  blurMin = document.getElementById('blurMin');
  continuityMin = document.getElementById('continuityMin');
  skewMax = document.getElementById('skewMax');
  ghostingMax = document.getElementById('ghostingMax');
  recVal = document.getElementById('recVal');
  blurVal = document.getElementById('blurVal');
  continuityVal = document.getElementById('continuityVal');
  skewVal = document.getElementById('skewVal');
  ghostingVal = document.getElementById('ghostingVal');

  recMin.addEventListener('input', () => onSliderChange(recMin, recVal));
  blurMin.addEventListener('input', () => onSliderChange(blurMin, blurVal));
  continuityMin.addEventListener('input', () => onSliderChange(continuityMin, continuityVal));
  skewMax.addEventListener('input', () => onSliderChange(skewMax, skewVal));
  ghostingMax.addEventListener('input', () => onSliderChange(ghostingMax, ghostingVal));

  loadParams();
}

function onSliderChange(slider, display) {
  const v = Number(slider.value);
  // 歪斜显示为角度
  if (slider === skewMax) display.textContent = v.toFixed(1) + '°';
  else display.textContent = v.toFixed(2);
  saveLocal();
  syncToBackendDebounced();
}

function setSliders(rec, blur, continuity, skew, ghosting) {
  recMin.value = rec; recVal.textContent = Number(rec).toFixed(2);
  blurMin.value = blur; blurVal.textContent = blur;
  continuityMin.value = continuity; continuityVal.textContent = continuity;
  skewMax.value = skew; skewVal.textContent = Number(skew).toFixed(1) + '°';
  ghostingMax.value = ghosting; ghostingVal.textContent = ghosting;
}

function saveLocal() {
  localStorage.setItem(PARAM_KEY, JSON.stringify({
    rec_score_min: +recMin.value,
    blur_min: +blurMin.value,
    continuity_min: +continuityMin.value,
    skew_max: +skewMax.value,
    ghosting_max: +ghostingMax.value,
  }));
}

let saveTimer;
function syncToBackendDebounced() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    setQualityParams({
      rec_score_min: +recMin.value,
      blur_min: +blurMin.value,
        continuity_min: +continuityMin.value,
        skew_max: +skewMax.value,
      ghosting_max: +ghostingMax.value,
      });
  }, 300);
}

function loadParams() {
  const saved = localStorage.getItem(PARAM_KEY);
  if (saved) {
    try {
      const p = JSON.parse(saved);
      setSliders(
        p.rec_score_min ?? PARAM_DEFAULTS.rec_score_min,
        p.blur_min ?? PARAM_DEFAULTS.blur_min,
        p.continuity_min ?? PARAM_DEFAULTS.continuity_min,
        p.skew_max ?? PARAM_DEFAULTS.skew_max,
        p.ghosting_max ?? PARAM_DEFAULTS.ghosting_max
      );
      syncToBackendDebounced();
      return;
    } catch (e) { /* fall through */ }
  }
  fetchQualityParams()
    .then(p => {
      setSliders(
        p.rec_score_min ?? PARAM_DEFAULTS.rec_score_min,
        p.blur_min ?? PARAM_DEFAULTS.blur_min,
        p.continuity_min ?? PARAM_DEFAULTS.continuity_min,
        p.skew_max ?? PARAM_DEFAULTS.skew_max,
        p.ghosting_max ?? PARAM_DEFAULTS.ghosting_max
      );
      saveLocal();
    })
    .catch(() => {
      setSliders(
        PARAM_DEFAULTS.rec_score_min,
        PARAM_DEFAULTS.blur_min,
        PARAM_DEFAULTS.continuity_min,
        PARAM_DEFAULTS.skew_max,
        PARAM_DEFAULTS.ghosting_max
      );
    });
}
