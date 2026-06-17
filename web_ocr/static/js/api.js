/**
 * api.js — 后端接口封装
 * 统一管理所有后端请求，方便切换/测试
 */

/** GET /info — 获取设备信息（GPU型号、Paddle版本） */
export async function fetchInfo() {
  const res = await fetch('/info');
  return res.json();
}

/** GET /quality_params — 获取当前质量阈值 */
export async function fetchQualityParams() {
  const res = await fetch('/quality_params');
  return res.json();
}

/** POST /quality_params — 更新质量阈值，持久化到后端 */
export async function setQualityParams(params) {
  const res = await fetch('/quality_params', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  return res.json();
}

/** POST /detect — 上传图片执行 OCR + 质量分析 */
export async function detectImage(file) {
  const formData = new FormData();
  formData.append('image', file);
  const res = await fetch('/detect', { method: 'POST', body: formData });
  return res.json();
}
