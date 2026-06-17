"""
template_matcher.py — 标准字体模板渲染 + 像素差分模块
══════════════════════════════════════════════════════════════

调用者：app.py → analyze_template_quality(img, box, word_boxes)

算法流程（逐字符，6 步）：
  1. 裁剪 ROI → CLAHE + Otsu 二值化（白字黑底）
  2. 用 NotoSansCJK 字体渲染标准字符模板（PIL ImageDraw）
  3. 滑动对齐（扫描范围 ±字宽/4，以 IoU 最大为最佳偏移）
  4. 形态学容错（11×11 椭圆核膨胀 2 次，补偿字体差异）
  5. 像素差分：
     excess  = 实际有字 & 膨胀模板无字 → 多余像素（疑似毛刺）
     missing = 模板有字 & 膨胀实际无字 → 缺失像素（疑似不全）
  6. 差分可视化：R=多余, B=缺失, 灰=重合 → base64 PNG 嵌入响应

关键设计决策：
  - 字体 NotoSansCJK-Regular.ttc：覆盖 CJK 但 ≠ 激光打标字体，存在结构偏差
  - 大核膨胀（11×11×2）暴力容错：减少字体偏差假阳性，但可能掩盖微小真缺陷
  - 仅对英文字符差分：中文字体偏差过大，跳过模板对比
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import base64


# 字体：优先 CJK 无衬线体（支持中英文），fallback 纯 Latin
_FONT_CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
_FONT_LATIN = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'

_cjk_font_cache = {}  # size -> font


def _get_font(size: int) -> ImageFont.FreeTypeFont:
    # 优先 CJK 字体（支持中文+英文）
    key = ('cjk', size)
    if key in _cjk_font_cache:
        return _cjk_font_cache[key]
    try:
        font = ImageFont.truetype(_FONT_CJK, size)
        _cjk_font_cache[key] = font
        return font
    except Exception:
        pass
    # Fallback: Latin only
    try:
        font = ImageFont.truetype(_FONT_LATIN, size)
        _cjk_font_cache[key] = font
        return font
    except Exception:
        pass
    return ImageFont.load_default()


def _np_to_b64(arr: np.ndarray) -> str:
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode('.png', arr)
    return f"data:image/png;base64,{base64.b64encode(buf).decode()}" if ok else ""


def _tight_roi_binary(img, box, margin=2):
    """裁剪文字区域并返回 ROI + 二值图"""
    x1, y1 = max(0, box['x']), max(0, box['y'])
    x2 = min(img.shape[1], x1 + box['w'])
    y2 = min(img.shape[0], y1 + box['h'])
    if x2 <= x1 or y2 <= y1:
        return None, None
    roi = img[y1:y2, x1:x2]
    if len(roi.shape) == 3:
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    else:
        gray = roi
    gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    ys, xs = np.where(binary > 0)
    if len(xs) == 0:
        return None, None
    tx1 = max(0, xs.min() - margin)
    ty1 = max(0, ys.min() - margin)
    tx2 = min(binary.shape[1], xs.max() + margin)
    ty2 = min(binary.shape[0], ys.max() + margin)
    if tx2 <= tx1 or ty2 <= ty1:
        return None, None
    return roi[ty1:ty2, tx1:tx2], binary[ty1:ty2, tx1:tx2]


def render_char_template(char: str, target_h: int) -> np.ndarray:
    """渲染单个字符的标准二值模板（白字黑底）"""
    font = _get_font(target_h - 4)
    canvas = Image.new('L', (target_h * 2, target_h * 2), 0)
    draw = ImageDraw.Draw(canvas)
    bbox = draw.textbbox((0, 0), char, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if tw <= 0 or th <= 0:
        return None
    out = Image.new('L', (tw + 6, th + 6), 0)
    draw = ImageDraw.Draw(out)
    draw.text((3 - bbox[0], 3 - bbox[1]), char, fill=255, font=font)
    return np.array(out)


def match_and_diff(char_bin: np.ndarray, template: np.ndarray) -> dict:
    """对齐字符二值图与模板，计算差分"""
    ch, cw = char_bin.shape
    th, tw = template.shape
    scale = ch / max(1, th)
    new_w = max(cw, int(tw * scale))
    template_rs = cv2.resize(template, (new_w, ch), interpolation=cv2.INTER_NEAREST)

    # 滑动对齐
    best_offset = 0
    best_score = -1
    search_range = max(1, cw // 4)
    for dx in range(-search_range, search_range + 1, 2):
        t_region = np.zeros((ch, cw), dtype=np.uint8)
        tx1 = max(0, dx)
        tx2 = min(cw, dx + new_w)
        sx1 = max(0, -dx)
        sx2 = min(new_w, cw - dx)
        if tx2 <= tx1 or sx2 <= sx1:
            continue
        t_region[:, tx1:tx2] = template_rs[:, sx1:sx2]
        inter = np.sum((char_bin > 0) & (t_region > 0))
        union = np.sum((char_bin > 0) | (t_region > 0))
        score = inter / max(1, union)
        if score > best_score:
            best_score = score
            best_offset = dx

    # 对齐模板
    aligned = np.zeros((ch, cw), dtype=np.uint8)
    tx1 = max(0, best_offset)
    tx2 = min(cw, best_offset + new_w)
    sx1 = max(0, -best_offset)
    sx2 = min(new_w, cw - best_offset)
    if tx2 > tx1 and sx2 > sx1:
        aligned[:, tx1:tx2] = template_rs[:, sx1:sx2]

    # 形态学容错（大核补偿字体差异）
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    template_tol = cv2.dilate(aligned, kernel, iterations=2)
    actual_tol = cv2.dilate(char_bin, kernel, iterations=2)

    excess_mask = (char_bin > 0) & (template_tol == 0)
    missing_mask = (aligned > 0) & (actual_tol == 0)
    total_char = np.count_nonzero(char_bin)

    # 差分可视化：红=多余, 蓝=缺失, 灰=重合
    diff_img = np.zeros((ch, cw, 3), dtype=np.uint8)
    diff_img[:, :, 2] = np.where(excess_mask, 255, 0)  # R
    diff_img[:, :, 0] = np.where(missing_mask, 255, 0)  # B
    overlap = (char_bin > 0) & (template_tol > 0)
    diff_img[overlap] = [128, 128, 128]

    return {
        'excess': int(np.sum(excess_mask)),
        'missing': int(np.sum(missing_mask)),
        'total': int(total_char),
        'overlap': round(best_score, 3),
        'diff_image': _np_to_b64(diff_img),
    }


def analyze_template_quality(img: np.ndarray, box: dict,
                              word_boxes: list = None) -> dict:
    """模板差分质量分析（主入口）"""
    empty = {'score': 1.0, 'detail': '模板匹配正常',
             'excess_chars': [], 'missing_chars': [], 'diff_images': []}
    txt = box.get('text', '')
    if len(txt) < 1:
        return empty

    roi, roi_bin = _tight_roi_binary(img, box, margin=4)
    if roi is None:
        return empty

    # 将 word_boxes 从全局坐标转为 ROI 内坐标
    offset_x, offset_y = box['x'], box['y']
    if word_boxes and len(word_boxes) > 0:
        word_boxes = [[wb[0] - offset_x, wb[1] - offset_y,
                       wb[2] - offset_x, wb[3] - offset_y] for wb in word_boxes]
    else:
        h, w = roi_bin.shape
        n = max(1, len(txt))
        seg_w = w // n
        word_boxes = [[i * seg_w, 0, (i + 1) * seg_w, h] for i in range(n)]

    excess_count = 0
    missing_count = 0
    diff_images = []
    total_chars = 0
    char_scores = []

    for i, wb in enumerate(word_boxes):
        if i >= len(txt):
            break
        char = txt[i]
        if char.isspace():
            continue
        cx1, cy1 = max(0, int(wb[0])), max(0, int(wb[1]))
        cx2 = min(roi_bin.shape[1], int(wb[2]))
        cy2 = min(roi_bin.shape[0], int(wb[3]))
        if cx2 <= cx1 + 2 or cy2 <= cy1 + 2:
            continue
        char_bin = roi_bin[cy1:cy2, cx1:cx2]
        if np.count_nonzero(char_bin) < 5:
            continue

        template = render_char_template(char, char_bin.shape[0])
        if template is None or template.size == 0:
            continue

        diff = match_and_diff(char_bin, template)
        if diff['total'] < 3:
            continue

        total_chars += 1
        excess_pct = diff['excess'] / max(1, diff['total'])
        missing_pct = diff['missing'] / max(1, diff['total'])

        if excess_pct > 0.25:
            excess_count += 1
        if missing_pct > 0.35:
            missing_count += 1
        if diff['diff_image']:
            diff_images.append(diff['diff_image'])

        char_score = max(0.0, 1.0 - excess_pct * 0.5 - missing_pct * 1.2)
        char_scores.append(char_score)

    if total_chars == 0:
        return empty

    score = round(min(char_scores) if char_scores else 1.0, 2)
    parts = []
    if excess_count > 0:
        parts.append(f'{excess_count}个字符多余像素超标(毛刺)')
    if missing_count > 0:
        parts.append(f'{missing_count}个字符缺失像素超标(不全)')
    detail = '；'.join(parts) if parts else '模板匹配正常'

    return {'score': score, 'detail': detail,
            'excess_chars': list(range(excess_count)),
            'missing_chars': list(range(missing_count)),
            'diff_images': diff_images}
