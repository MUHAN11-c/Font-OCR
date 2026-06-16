"""
app.py — FastAPI 路由
调用：ocr_engine（OCR+绘图）, quality（质量分析）, config（参数）
启动：python3 app.py
"""

import os, time, json, cv2, numpy as np
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from PIL import Image

from config import (
    REC_SCORE_MIN, QUALITY_BLUR_MIN, QUALITY_BROKEN_MIN, QUALITY_INCOMPLETE_MIN,
    QUALITY_TEMPLATE_MIN, QUALITY_BURR_MIN,
)
from ocr_engine import get_ocr, draw_annotated, pil_to_b64
from quality import analyze_blur, analyze_broken, analyze_incomplete, gen_quality_visuals
from char_locator import get_word_boxes, draw_char_boxes
from template_matcher import analyze_template_quality
from burr_detector import analyze_char_cc

app = FastAPI()

# ── 运行时参数持久化文件 ──
_HERE = os.path.dirname(os.path.abspath(__file__))
_PARAMS_FILE = os.path.join(_HERE, 'runtime_params.json')

def _load_params():
    """从 JSON 文件加载参数，文件不存在则用 config.py 默认值"""
    if os.path.exists(_PARAMS_FILE):
        try:
            with open(_PARAMS_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            pass
    return {
        'blur_min': QUALITY_BLUR_MIN,
        'broken_min': QUALITY_BROKEN_MIN,
        'incomplete_min': QUALITY_INCOMPLETE_MIN,
        'rec_score_min': REC_SCORE_MIN,
        'template_min': QUALITY_TEMPLATE_MIN,
        'burr_min': QUALITY_BURR_MIN,
    }

def _save_params():
    """保存参数到 JSON 文件"""
    with open(_PARAMS_FILE, 'w') as f:
        json.dump(_runtime_params, f)

_runtime_params = _load_params()


@app.get("/", response_class=HTMLResponse)
async def index():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "index.html"), encoding="utf-8") as f:
        return f.read()


@app.get("/info")
async def info():
    import paddle
    info = {"paddle_version": paddle.__version__}
    try:
        info["device"] = paddle.device.get_device()
    except Exception:
        info["device"] = "cpu"
    return info


@app.get("/quality_params")
async def get_quality_params():
    return _runtime_params


@app.post("/quality_params")
async def set_quality_params(data: dict):
    global _runtime_params
    if 'blur_min' in data:
        _runtime_params['blur_min'] = float(data['blur_min'])
    if 'broken_min' in data:
        _runtime_params['broken_min'] = float(data['broken_min'])
    if 'incomplete_min' in data:
        _runtime_params['incomplete_min'] = float(data['incomplete_min'])
    if 'rec_score_min' in data:
        _runtime_params['rec_score_min'] = float(data['rec_score_min'])
    if 'template_min' in data:
        _runtime_params['template_min'] = float(data['template_min'])
    if 'burr_min' in data:
        _runtime_params['burr_min'] = float(data['burr_min'])
    _save_params()  # 持久化到文件
    return _runtime_params


@app.post("/detect")
async def detect(image: UploadFile = File(...)):
    # ── 1. 解码图片 ──
    raw = await image.read()
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return JSONResponse({"error": "无法解析图片"}, status_code=400)

    oh, ow = img.shape[:2]
    ocr = get_ocr()

    # ── 2. OCR 检测 ──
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

            pre_img = page['doc_preprocessor_res']['output_img']
            gray = cv2.cvtColor(pre_img, cv2.COLOR_BGR2GRAY)
            oh, ow = pre_img.shape[:2]

            # Phase 1: 提取逐词框 + 词文本
            word_boxes_all, text_word_all = get_word_boxes(data)
            break

        # Phase 1: 生成字符映射标注图（显示参与模板对比的OCR文字）
        char_boxes_b64 = ""
        wb_for_results = []
        words_for_draw = []
        if word_boxes_all:
            wb_for_results = [word_boxes_all[idx] for idx in range(len(word_boxes_all))
                              if idx < len(scores) and scores[idx] >= rec_min]
            words_for_draw = [text_word_all[idx] for idx in range(len(text_word_all))
                              if idx < len(scores) and scores[idx] >= rec_min]
            if wb_for_results:
                char_boxes_b64 = draw_char_boxes(pre_img, wb_for_results, words_for_draw)

        # ── 3. 质量分析 ──
        blur_min = _runtime_params['blur_min']
        broken_min = _runtime_params['broken_min']
        incomplete_min = _runtime_params['incomplete_min']
        template_min = _runtime_params.get('template_min', QUALITY_TEMPLATE_MIN)
        burr_min = _runtime_params.get('burr_min', QUALITY_BURR_MIN)
        quality_visuals = []

        for idx, r in enumerate(results):
            blur = analyze_blur(gray, r)
            broken_result = analyze_broken(pre_img, r)
            incomplete_result = analyze_incomplete(pre_img, r)

            parts = [broken_result.get('detail', ''), incomplete_result.get('detail', '')]

            # Phase 2/3: 新增模板差分 + 连通域毛刺检测
            wb_global = wb_for_results[idx] if wb_for_results and idx < len(wb_for_results) else None
            template_result = analyze_template_quality(pre_img, r, wb_global)

            # 生成二值图给 burr_detector（坐标转为ROI内）
            x1, y1 = max(0, r['x']), max(0, r['y'])
            x2 = min(pre_img.shape[1], x1 + r['w'])
            y2 = min(pre_img.shape[0], y1 + r['h'])
            wb_local = None
            roi_bin = None
            if x2 > x1 and y2 > y1 and wb_global:
                roi_gray = cv2.cvtColor(pre_img[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
                roi_gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(roi_gray)
                _, roi_bin = cv2.threshold(roi_gray, 0, 255,
                                            cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
                # word_boxes 转为 ROI 内坐标
                wb_local = [[b[0]-x1, b[1]-y1, b[2]-x1, b[3]-y1] for b in wb_global]
            burr_result = analyze_char_cc(
                roi_bin, wb_local, r['text']) if roi_bin is not None and wb_local else {'score': 1.0, 'detail': '', 'burr_chars': [], 'cc_images': []}

            r['quality'] = {
                'blur': blur,
                'broken': broken_result['score'],
                'incomplete': incomplete_result['score'],
                'template': template_result['score'],
                'burr': burr_result['score'],
                'blur_pass': bool(blur >= blur_min),
                'broken_pass': bool(broken_result['score'] >= broken_min),
                'incomplete_pass': bool(incomplete_result['score'] >= incomplete_min),
                'template_pass': bool(template_result['score'] >= template_min),
                'burr_pass': bool(burr_result['score'] >= burr_min),
                'detail': '；'.join(p for p in parts if p),
                'fill_pct': incomplete_result.get('fill_pct', 0),
                # 缺陷位置信息
                'broken_positions': broken_result.get('broken_positions', []),
                'abnormal_segments': incomplete_result.get('abnormal_segments', []),
                # 模板差分详情
                'template_detail': template_result.get('detail', ''),
                'diff_images': template_result.get('diff_images', []),
                # 连通域详情
                'burr_detail': burr_result.get('detail', ''),
                'cc_images': burr_result.get('cc_images', []),
            }
            all_pass = (r['quality']['blur_pass'] and r['quality']['broken_pass'] and
                        r['quality']['incomplete_pass'] and
                        r['quality']['template_pass'] and r['quality']['burr_pass'])
            if all_pass:
                pass_count += 1
            else:
                fail_count += 1
            # 所有项都生成中间过程图像（传入 quality 以生成缺陷标注图）
            visuals = gen_quality_visuals(pre_img, gray, r, r['quality'])
            quality_visuals.append({
                'index': len(quality_visuals),
                'text': r['text'],
                'quality': r['quality'],
                'visuals': visuals,
            })

        # ── 4. 标注图（PaddleOCR 原版风格，不干扰检测结果） ──
        vis_b64 = ""
        if vis_polys:
            vis_b64 = pil_to_b64(draw_annotated(pre_img, vis_polys, vis_txts))
        else:
            vis_b64 = pil_to_b64(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

    # ── 5. 返回 ──
    return {
        'results': results, 'count': len(results),
        'pass_count': pass_count, 'fail_count': fail_count,
        'quality_params': dict(_runtime_params),
        'quality_visuals': quality_visuals,
        'size': [ow, oh], 'annotated': vis_b64,
        'char_boxes_image': char_boxes_b64,
        'time': round(time.time() - t0, 2),
    }


if __name__ == '__main__':
    import uvicorn
    uvicorn.run("app:app", host='0.0.0.0', port=5000, reload=True)
