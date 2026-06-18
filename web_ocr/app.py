"""
app.py — 镭雕字符质量检测系统 · FastAPI 路由层
══════════════════════════════════════════════════════════════

架构：
  index.html (前端) → app.py (路由分发)
                         ├─ ocr_engine.py      PaddleOCR 引擎单例
                         ├─ quality.py         模糊检测 + 统一预处理 + 过程图
                         ├─ char_locator.py    逐词框提取 + OCR 文字对比图
                         ├─ stroke_analyzer.py  笔画质量 6 维度（continuity/skew/ghosting/uniformity/coverage/offset）
                         ├─ burr_detector.py   连通域毛刺检测
                         └─ config.py          全局阈值集中管理

POST /detect 数据流（5 阶段）：
  1. 图片解码       cv2.imdecode → BGR 图像
  2. OCR 检测        PaddleOCR predict() → rec_boxes/polys/texts/scores
  3. 质量分析        逐文字框 7 维度评分（blur + 6笔画 + burr）
  4. 标注图生成      PaddleOCR 双面板 + 字符映射图
  5. JSON 序列化     → {results, quality_visuals, annotated, ...}

启动：
  python3 app.py           # uvicorn reload 自动生效
  http://localhost:5000     # 浏览器打开前端
"""

import os, time, json, cv2, numpy as np
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image

from config import (
    REC_SCORE_MIN, QUALITY_BLUR_MIN,
    STROKE_UNIFORMITY_MIN, STROKE_CONTINUITY_MIN, STROKE_COVERAGE_MIN,
    STROKE_SKEW_MAX_DEG, STROKE_GHOSTING_DENSITY_MAX, STROKE_OFFSET_RATIO_MAX,
)
from ocr_engine import get_ocr, draw_annotated, pil_to_b64
from char_locator import get_word_boxes, draw_ocr_overlay, render_ocr_template, draw_char_annotated
from orchestrator import run_inspection

app = FastAPI()

# ── 静态文件挂载 ──
# FastAPI 不会自动 serve 静态文件，需显式 mount。
# 前端 CSS/JS 拆分到 static/ 目录后，浏览器通过 /static/... 访问。
_HERE = os.path.dirname(os.path.abspath(__file__))
_static_dir = os.path.join(_HERE, 'static')
if os.path.isdir(_static_dir):
    app.mount("/static", StaticFiles(directory=_static_dir), name="static")

# ═══════════════════════════════════════════════════════════════
# 运行时参数持久化
# ────────────────────────────────
# 持久化策略（双重保障）：
#   1. 前端 localStorage    → 刷新页面不丢失
#   2. 后端 runtime_params.json → 服务重启不丢失
#   3. config.py 默认值     → 最终兜底
#
# 数据流：用户拖动滑块 → localStorage 保存 → 300ms 防抖 → POST /quality_params → _save_params()
#        服务启动 → _load_params() → runtime_params.json 优先 → config.py 默认值兜底
# ═══════════════════════════════════════════════════════════════
_PARAMS_FILE = os.path.join(_HERE, 'runtime_params.json')

def _load_params():
    """
    加载运行时参数。
    优先级：runtime_params.json > config.py 默认值
    返回 dict：{blur_min, broken_min, incomplete_min, rec_score_min, template_min, burr_min}
    """
    if os.path.exists(_PARAMS_FILE):
        try:
            with open(_PARAMS_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            pass  # JSON 损坏或格式错误 → 回退到默认值
    return {
        'blur_min': QUALITY_BLUR_MIN,
        'rec_score_min': REC_SCORE_MIN,
        'uniformity_min': STROKE_UNIFORMITY_MIN,
        'continuity_min': STROKE_CONTINUITY_MIN,
        'coverage_min': STROKE_COVERAGE_MIN,
        'skew_max': STROKE_SKEW_MAX_DEG,
        'ghosting_max': STROKE_GHOSTING_DENSITY_MAX,
        'offset_max': STROKE_OFFSET_RATIO_MAX,
    }

def _save_params():
    """将当前参数写入 runtime_params.json，实现服务重启后恢复"""
    with open(_PARAMS_FILE, 'w') as f:
        json.dump(_runtime_params, f)

_runtime_params = _load_params()


# ═══════════════════════════════════════════════════════════════
# 基础端点
# ═══════════════════════════════════════════════════════════════

@app.get("/", response_class=HTMLResponse)
def index():
    """
    返回前端页面。
    使用 def（非 async）——open().read() 是同步 I/O，FastAPI 自动丢线程池，
    """
    with open(os.path.join(_HERE, "index.html"), encoding="utf-8") as f:
        return f.read()


@app.get("/info")
async def info():
    """
    设备信息查询。
    返回 PaddlePaddle 版本 + 当前推理设备（gpu:0 / cpu），
    前端页面加载时调用，显示在顶栏。
    """
    import paddle
    info = {"paddle_version": paddle.__version__}
    try:
        info["device"] = paddle.device.get_device()
    except Exception:
        info["device"] = "cpu"
    return info


# ═══════════════════════════════════════════════════════════════
# 参数管理端点
# ────────────────────────────────
# 前端 ↔ 后端双向持久化：
#   GET  /quality_params  → 前端读取当前阈值
#   POST /quality_params  → 前端保存用户调节后的阈值
# ═══════════════════════════════════════════════════════════════

@app.get("/quality_params")
async def get_quality_params():
    """返回当前所有运行时参数，前端加载时调用"""
    return _runtime_params


@app.post("/quality_params")
async def set_quality_params(data: dict):
    """
    更新运行时参数。
    前端滑块 300ms 防抖后调用，同时写 runtime_params.json 持久化。
    只更新传入的字段（部分更新），未传入的字段保持不变。
    """
    global _runtime_params
    if 'blur_min' in data:
        _runtime_params['blur_min'] = float(data['blur_min'])
    if 'rec_score_min' in data:
        _runtime_params['rec_score_min'] = float(data['rec_score_min'])
    if 'uniformity_min' in data:
        _runtime_params['uniformity_min'] = float(data['uniformity_min'])
    if 'continuity_min' in data:
        _runtime_params['continuity_min'] = float(data['continuity_min'])
    if 'coverage_min' in data:
        _runtime_params['coverage_min'] = float(data['coverage_min'])
    if 'skew_max' in data:
        _runtime_params['skew_max'] = float(data['skew_max'])
    if 'ghosting_max' in data:
        _runtime_params['ghosting_max'] = float(data['ghosting_max'])
    if 'offset_max' in data:
        _runtime_params['offset_max'] = float(data['offset_max'])
    _save_params()
    return _runtime_params


@app.post("/detect")
def detect(image: UploadFile = File(...)):
    """
    核心检测端点：上传图片 → OCR + 5维质量分析 → JSON 结果

    使用 def（非 async）：PaddleOCR / OpenCV 均不支持 await，
    FastAPI 自动将整个函数放入外部线程池执行，不阻塞 event loop。
    参考 FastAPI 官方文档：https://fastapi.tiangolo.com/async/

    数据流（5 阶段）：
      Stage 1. 图片解码
      Stage 2. PaddleOCR 检测识别 → rec_boxes/polys/texts/scores + word_boxes
      Stage 3. 5维质量分析（逐文字框）→ blur/broken/incomplete/template/burr
      Stage 4. 可视化生成 → 标注图 + 字符映射图 + 过程图
      Stage 5. JSON 序列化返回

    返回结构：
      {
        results: [{x, y, w, h, text, confidence, quality: {blur, broken, ...}}],
        quality_visuals: [{text, quality, visuals: {crop, laplacian, binary, ...}}],
        annotated: "data:image/jpeg;base64,...",    // PaddleOCR 双面板标注图
        char_boxes_image: "data:image/jpeg;...",     // 逐词框字符映射图
        pass_count / fail_count / count / size / time
      }
    """
    # ═══════════════════════════════════════════════════════
    # Stage 1: 图片解码
    # ═══════════════════════════════════════════════════════
    raw = image.file.read()
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return JSONResponse({"error": "无法解析图片"}, status_code=400)

    oh, ow = img.shape[:2]
    ocr = get_ocr()

    # ═══════════════════════════════════════════════════════
    # Stage 2: PaddleOCR 检测 + 识别
    # ─────────────────────────────────────────
    # ocr.predict() 返回生成器，一次调用完成：
    #   - 文字检测（DB 网络）→ rec_boxes, rec_polys
    #   - 文字识别（CRNN 网络）→ rec_texts, rec_scores
    #   - 文档预处理 → doc_preprocessor_res.output_img
    #   - 逐词框（return_word_box=True）→ text_word_boxes
    # ═══════════════════════════════════════════════════════
    t0 = time.time()
    results, vis_polys, vis_txts = [], [], []
    pass_count = fail_count = 0

    try:
        for page in ocr.predict(img):
            data = page.json['res']
            boxes = data.get('rec_boxes', [])
            polys = data.get('rec_polys', [])
            texts = data.get('rec_texts', [])
            scores = data.get('rec_scores', [])

            # 应用层置信度过滤：整句平均置信度 < rec_score_min → 丢弃
            # （引擎层 TEXT_REC_SCORE_THRESH=0，不做预过滤，避免浅底图截断）
            rec_min = _runtime_params.get('rec_score_min', REC_SCORE_MIN)
            for i, box in enumerate(boxes):
                if scores[i] < rec_min:
                    continue
                results.append({
                    'x': int(box[0]), 'y': int(box[1]),
                    'w': int(box[2]-box[0]), 'h': int(box[3]-box[1]),
                    'text': texts[i] if i < len(texts) else '',
                    'confidence': round(float(scores[i]), 2),
                })
                if i < len(polys):
                    vis_polys.append(polys[i])
                    vis_txts.append(texts[i] if i < len(texts) else '')

            # 预处理后的图像（对齐标注图的坐标空间）
            pre_img = page['doc_preprocessor_res']['output_img']
            gray = cv2.cvtColor(pre_img, cv2.COLOR_BGR2GRAY)
            oh, ow = pre_img.shape[:2]

            # 提取逐词框坐标 + 词文本（供 template_matcher / burr_detector 使用）
            word_boxes_all, text_word_all = get_word_boxes(data)
            # 提取 OCR 原生单字符四边形坐标（PaddleOCR 3.x text_word_region）
            char_polys_all = page.get('text_word_region', [])
            break

        # 提取逐词框（字符级位置，供模板渲染和笔画分析使用）
        wb_for_results = []
        words_for_draw = []
        char_polys_for_results = []
        if word_boxes_all:
            wb_for_results = [word_boxes_all[idx] for idx in range(len(word_boxes_all))
                              if idx < len(scores) and scores[idx] >= rec_min]
            words_for_draw = [text_word_all[idx] for idx in range(len(text_word_all))
                              if idx < len(scores) and scores[idx] >= rec_min]
        if char_polys_all:
            char_polys_for_results = [char_polys_all[idx] for idx in range(len(char_polys_all))
                                      if idx < len(scores) and scores[idx] >= rec_min]

        # OCR 模板图：用 PaddleOCR 原版渲染（与检测标注右半边一致）
        ocr_overlay_b64 = ""
        ocr_template = None  # numpy BGR，白底黑字，与 pre_img 同尺寸
        if vis_polys and vis_txts:
            ocr_overlay_b64 = draw_ocr_overlay(pre_img, vis_polys, vis_txts, char_polys_for_results, words_for_draw)
            ocr_template = render_ocr_template(pre_img.shape, vis_polys, vis_txts) if vis_polys else None

        # Stage 3+4: 质量分析 + 过程图生成（委托 orchestrator）
        inspection = run_inspection(
            pre_img, gray, results, ocr_template,
            wb_for_results, words_for_draw, char_polys_for_results, _runtime_params)
        pass_count = inspection['pass_count']
        fail_count = inspection['fail_count']
        quality_visuals = inspection['quality_visuals']
        char_qualities = inspection.get('char_qualities', [])

        # PaddleOCR 原版行级双面板标注图（左：检测框，右：文字标注）
        vis_b64 = ""
        if vis_polys:
            vis_b64 = pil_to_b64(draw_annotated(pre_img, vis_polys, vis_txts))
        else:
            vis_b64 = pil_to_b64(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))

        # 官方风格字符级双面板标注图（左：字符框，右：逐字符文字）
        char_vis_b64 = ""
        if char_polys_for_results and words_for_draw:
            char_vis_b64 = pil_to_b64(
                draw_char_annotated(pre_img, char_polys_for_results, words_for_draw))
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

    # ═══════════════════════════════════════════════════════
    # Stage 5: JSON 序列化返回
    # ═══════════════════════════════════════════════════════
    return {
        'results': results, 'count': len(results),
        'pass_count': pass_count, 'fail_count': fail_count,
        'quality_params': dict(_runtime_params),
        'quality_visuals': quality_visuals,
        'size': [ow, oh], 'annotated': vis_b64,
        'char_annotated': char_vis_b64, 'ocr_overlay': ocr_overlay_b64,
        'char_results': char_qualities, 'char_count': len(char_qualities),
        'char_qualities': char_qualities,
        'time': round(time.time() - t0, 2),
    }


if __name__ == '__main__':
    import uvicorn
    uvicorn.run("app:app", host='0.0.0.0', port=5000, reload=True)
