/**
 * main.js — 应用入口：初始化 + 核心检测流程编排
 * ══════════════════════════════════════════════════════════════
 *
 * 模块职责：
 *   1. 页面加载时初始化设备信息、参数面板、上传交互
 *   2. 编排核心检测流程：上传 → OCR → 质量分析 → 渲染
 *
 * 数据流：
 *   DOMContentLoaded → fetchInfo (设备信息)
 *                   → initParams (参数面板 + localStorage)
 *                   → initUpload(run) (拖拽/选择图片)
 *   用户选择文件 → run(file):
 *     1. FileReader 预览原图
 *     2. detectImage(file) → POST /detect
 *     3. setQualityData(data) → 存储到 render 模块
 *     4. renderResults(data) → 渲染表格 + 卡片 + 过程图
 *
 * 全局函数（HTML inline onclick 需要挂到 window）：
 *   window._onRowToggle, window.toggleAll, window.toggleSection, window.toggleQualityView
 */

import { fetchInfo, detectImage } from './api.js';
import { initParams } from './params.js';
import { initUpload } from './upload.js';
import {
  setQualityData, renderResults, renderAdjustPanel,
  onRowToggle, toggleAll, toggleSection, toggleQualityView,
} from './render.js';

// ── 暴露全局回调（render.js 中 inline onclick 需要） ──
window._onRowToggle = onRowToggle;
window.toggleAll = toggleAll;
window.toggleSection = toggleSection;
window.toggleQualityView = toggleQualityView;

// ── DOM 快捷引用 ──
const $ = id => document.getElementById(id);

// ── 页面加载 ──
document.addEventListener('DOMContentLoaded', () => {
  // 设备信息
  fetchInfo()
    .then(info => {
      $('devBadge').textContent =
        info.device.toUpperCase() + ' | Paddle ' + info.paddle_version;
    })
    .catch(() => {
      $('devBadge').textContent = '设备信息加载失败';
    });

  // 参数面板
  initParams();

  // 上传交互 → 触发 run()
  initUpload(run);
});

/**
 * 核心流程: 上传图片 → 调用 /detect → 渲染结果
 */
async function run(file) {
  // 校验文件类型
  if (!file.type.startsWith('image/')) {
    showErr('请上传图片文件');
    return;
  }

  // 预览原图
  const reader = new FileReader();
  reader.onload = e => { $('origImg').src = e.target.result; };
  reader.readAsDataURL(file);

  // 显示加载
  $('result').style.display = 'none';
  $('error').classList.remove('show');
  $('spinner').classList.add('show');

  try {
    const data = await detectImage(file);

    if (data.error) {
      showErr(data.error);
      return;
    }

    // 存储质量数据供 render 模块使用
    setQualityData(data);

    // 渲染结果
    renderResults(data);

    // 字符框微调面板
    renderAdjustPanel(data);

  } catch (e) {
    showErr('检测失败: ' + e.message);
  } finally {
    $('spinner').classList.remove('show');
  }
}

function showErr(msg) {
  const el = $('error');
  el.textContent = msg;
  el.classList.add('show');
  $('spinner').classList.remove('show');
}
