"""
char_locator.py — 字符级定位与可视化模块
══════════════════════════════════════════════════════════════

调用者：app.py
  - get_word_boxes(page_result)              → (word_boxes, text_word) | (None, None)
  - draw_char_boxes(img, word_boxes, words)  → str  base64 JPEG 标注图

功能：
  1. 从 PaddleOCR page.json['res'] 提取 text_word_boxes（逐词框坐标）
     return_word_box=True 时 PaddleOCR 返回每个文本行的词/字符分割框
  2. 在图像上绘制逐词框 + OCR 识别文字，直观展示"哪个像素区域被识别为什么字"
     用 NotoSansCJK 字体支持中文标注，不同行用不同颜色区分

坐标约定：
  word_boxes 是全局图像坐标（非 ROI 内坐标）
  下游模块（template_matcher/burr_detector）需自行转为 ROI 内坐标
"""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import io, base64


def split_word_to_chars(binary_region: np.ndarray, word_text: str) -> list:
    """
    用垂直投影将词框二值区域拆分为单个字符位置。

    原理：激光打标字符间距固定且清晰，列投影的零值谷即为字符分界。

    参数:
        binary_region: 词框区域的二值图（白字=255，黑底=0，THRESH_BINARY_INV）
        word_text:     词文本（如 "Model"）

    返回:
        [(rel_x1, rel_x2, char), ...]  每个字符在区域内的相对 x 范围及对应字符
        拆分失败时返回 [(0, w, word_text)]
    """
    h, w = binary_region.shape
    n_chars = len(word_text)

    if w < 4 or h < 4 or n_chars <= 1:
        return [(0, w, word_text)]

    # 垂直投影 + 3px 平滑去噪
    proj = (binary_region > 0).sum(axis=0).astype(np.float32)
    if len(proj) > 3:
        proj = np.convolve(proj, np.ones(3) / 3, mode='same')

    max_proj = proj.max()
    if max_proj < 1:
        return [(0, w, word_text)]

    # 自适应间隙阈值：投影低于最大值 5% → 字符间隔
    gap_th = max(1.0, max_proj * 0.05)

    # 找连续有笔画段
    segs = []
    start = None
    for x in range(w):
        if proj[x] > gap_th and start is None:
            start = x
        elif proj[x] <= gap_th and start is not None:
            segs.append((start, x))
            start = None
    if start is not None:
        segs.append((start, w))

    if not segs:
        return [(0, w, word_text)]

    # 合并过窄段（< 2px 噪点碎片 → 并入左侧邻段）
    merged = []
    for s, e in segs:
        if e - s < 2 and merged:
            merged[-1] = (merged[-1][0], e)
        else:
            merged.append((s, e))
    segs = merged

    n_segs = len(segs)

    # ── 段数 vs 字符数匹配 ──
    if n_segs == n_chars:
        # 完美匹配：一一对应
        return [(s, e, word_text[i]) for i, (s, e) in enumerate(segs)]

    if n_segs > n_chars:
        # 段多于字符（如 'i' 的点被单独分出）→ 逐步合并最窄段
        segs = list(segs)  # mutable copy
        while len(segs) > n_chars:
            widths = [(e - s, i) for i, (s, e) in enumerate(segs)]
            widths.sort()
            _, mi = widths[0]  # 最窄段索引
            # 合并到较窄的邻段
            left_w = segs[mi - 1][1] - segs[mi - 1][0] if mi > 0 else float('inf')
            right_w = segs[mi + 1][1] - segs[mi + 1][0] if mi + 1 < len(segs) else float('inf')
            if mi > 0 and left_w <= right_w:
                segs[mi - 1] = (segs[mi - 1][0], segs[mi][1])
            elif mi + 1 < len(segs):
                segs[mi + 1] = (segs[mi][0], segs[mi + 1][1])
            segs.pop(mi)
        return [(s, e, word_text[i]) for i, (s, e) in enumerate(segs)]

    # n_segs < n_chars：段少于字符（有粘连字符）→ 均分最宽段
    segs = list(segs)
    while len(segs) < n_chars:
        widths = [(e - s, i) for i, (s, e) in enumerate(segs)]
        widths.sort(reverse=True)
        _, wi = widths[0]  # 最宽段索引
        s, e = segs[wi]
        mid = (s + e) // 2
        segs[wi] = (s, mid)
        segs.insert(wi + 1, (mid, e))

    return [(s, e, word_text[i]) for i, (s, e) in enumerate(segs)]


def get_word_boxes(page_result: dict) -> tuple:
    """
    从 PaddleOCR page.json['res'] 提取逐词框坐标和词文本

    return_word_box=True 时，PaddleOCR 返回:
      - text_word: list[list[str]]   每个文本行的词/字符列表
      - text_word_boxes: list[list[list[int]]]  对应的 [[x1,y1,x2,y2], ...]

    返回:
        (word_boxes, text_word) 或 (None, None)
        word_boxes: list[list[list[int]]]
        text_word: list[list[str]]
    """
    words = page_result.get('text_word')
    boxes = page_result.get('text_word_boxes')
    if not words or not boxes:
        return None, None
    if len(words) != len(boxes):
        return None, None
    return boxes, words


def _pil_to_b64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=90)
    return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}"


def draw_ocr_overlay(img: np.ndarray, polys: list, txts: list) -> str:
    """
    用 OCR 识别的文字在检测框位置渲染重建图（白底黑字，无框）。

    使用 DejaVu Sans Mono 字体（无衬线等宽，接近激光打标风格），
    位置基于 PaddleOCR 检测多边形。

    参数:
        img:   BGR 图像
        polys: 检测框多边形 [[[x1,y1],[x2,y2],[x3,y3],[x4,y4]], ...]
        txts:  对应文字列表

    返回:
        base64 JPEG
    """
    h, w = img.shape[:2]
    canvas = Image.new('RGB', (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    # 字体：优先 DejaVu Sans Mono（等宽无衬线，接近激光打标），
    #      缺失 CJK 时回退 NotoSansCJK
    try:
        font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
        font_cjk = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    except Exception:
        font_path = font_cjk = None

    for poly, txt in zip(polys, txts):
        if not txt or not txt.strip():
            continue
        try:
            poly_arr = np.array(poly)
            xs, ys = poly_arr[:, 0], poly_arr[:, 1]
            x1, y1 = int(np.min(xs)), int(np.min(ys))
            x2, y2 = int(np.max(xs)), int(np.max(ys))
            box_w, box_h = x2 - x1, y2 - y1

            if box_w <= 2 or box_h <= 2:
                continue

            # 检测文字是否含中文
            has_cjk = any('一' <= c <= '鿿' or '぀' <= c <= 'ヿ'
                         for c in txt)
            fp = font_cjk if has_cjk and font_cjk else font_path

            # 字号自适应
            font_size = max(8, int(box_h * 0.8))
            try:
                font = ImageFont.truetype(fp, font_size)
            except Exception:
                font = ImageFont.load_default()

            bbox = draw.textbbox((0, 0), txt, font=font)
            text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]

            if text_w == 0:
                continue

            # 若文字比框宽，缩小字号
            if text_w > box_w and font_size > 8:
                scale = box_w / max(1, text_w)
                new_size = max(8, int(font_size * scale * 0.9))
                try:
                    font = ImageFont.truetype(fp, new_size)
                    bbox = draw.textbbox((0, 0), txt, font=font)
                    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
                except Exception:
                    pass

            # 左对齐，垂直居中
            tx = x1 + 1
            ty = y1 + (box_h - text_h) // 2 - bbox[1]
            draw.text((tx, ty), txt, fill=(0, 0, 0), font=font)

            # 绘制检测框（灰色虚线边框）
            draw.rectangle([(x1, y1), (x2, y2)], outline=(180, 180, 180), width=1)
        except Exception:
            continue

    template_rgb = np.array(canvas)
    template_bgr = cv2.cvtColor(template_rgb, cv2.COLOR_RGB2BGR)
    # 转 base64
    image_rgb = cv2.cvtColor(template_bgr, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(image_rgb)
    return _pil_to_b64(pil_img)


def render_ocr_template(img_shape: tuple, polys: list,
                        txts: list) -> np.ndarray:
    """
    用 OCR 识别文字在检测框位置渲染模板图（与 draw_ocr_overlay 坐标一致）。

    参数:
        img_shape:  (h, w) 原图尺寸
        polys:      检测框多边形 [[[x1,y1],[x2,y2],[x3,y3],[x4,y4]], ...]
        txts:       对应文字列表 ['RAZ≡R', 'VIPERV4 PRO', ...]

    返回:
        BGR numpy 数组 (h, w, 3)，白底 + 黑色 OCR 文字
    """
    h, w = img_shape[:2]
    canvas = Image.new('RGB', (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    try:
        font_path = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    except Exception:
        font_path = None

    for poly, txt in zip(polys, txts):
        if not txt or not txt.strip():
            continue
        try:
            poly_arr = np.array(poly)
            xs, ys = poly_arr[:, 0], poly_arr[:, 1]
            x1, y1 = int(np.min(xs)), int(np.min(ys))
            x2, y2 = int(np.max(xs)), int(np.max(ys))
            box_w, box_h = x2 - x1, y2 - y1
            if box_w <= 2 or box_h <= 2:
                continue

            # 字号自适应（与 draw_ocr_overlay 一致）
            font_size = max(8, int(box_h * 0.8))
            try:
                font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
            except Exception:
                font = ImageFont.load_default()

            bbox = draw.textbbox((0, 0), txt, font=font)
            text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
            if text_w == 0:
                continue

            if text_w > box_w and font_size > 8:
                scale = box_w / max(1, text_w)
                new_size = max(8, int(font_size * scale * 0.9))
                try:
                    font = ImageFont.truetype(font_path, new_size) if font_path else ImageFont.load_default()
                    bbox = draw.textbbox((0, 0), txt, font=font)
                    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
                except Exception:
                    pass

            tx = x1 + 1
            ty = y1 + (box_h - text_h) // 2 - bbox[1]
            draw.text((tx, ty), txt, fill=(0, 0, 0), font=font)
        except Exception:
            continue

    template_rgb = np.array(canvas)
    template_bgr = cv2.cvtColor(template_rgb, cv2.COLOR_RGB2BGR)
    return template_bgr


def draw_word_box_overlay(img, word_boxes, words, polys=None, txts=None):
    """OCR模板图：行级文字 + word_box灰色边框。文字与draw_ocr_overlay完全一致。"""
    import io
    h, w = img.shape[:2]
    # 行级文字渲染
    if polys and txts:
        line_b64 = draw_ocr_overlay(img, polys, txts)
    else:
        line_b64 = draw_ocr_overlay(img, [[[0,0],[w,0],[w,h],[0,h]]], [''])
    # 叠加word_box边框
    b64_data = line_b64.split(',', 1)[1]
    pil_img = Image.open(io.BytesIO(base64.b64decode(b64_data))).convert('RGB')
    d = ImageDraw.Draw(pil_img)
    for wb in word_boxes:
        try:
            wx1, wy1, wx2, wy2 = int(wb[0]), int(wb[1]), int(wb[2]), int(wb[3])
            if wx2 - wx1 > 2 and wy2 - wy1 > 2:
                d.rectangle([(wx1, wy1), (wx2, wy2)], outline=(180, 180, 180), width=1)
        except: pass
    return _pil_to_b64(pil_img)

def _find_polygon_height(polys, y1, y2):
    """找包含该 y 范围的检测多边形高度"""
    for poly in polys:
        py = np.array(poly)[:, 1]
        p_min, p_max = int(py.min()), int(py.max())
        if p_min <= y1 <= p_max or p_min <= y2 <= p_max:
            return p_max - p_min
    return y2 - y1


def draw_char_boxes(img: np.ndarray, word_boxes: list, words: list) -> str:
    """
    在图像上绘制逐词框 + OCR 识别文字，直观显示映射效果

    参数:
        img: BGR 图像 (H, W, 3)
        word_boxes: list[list[list[int]]]  每个文本行的 [[x1,y1,x2,y2], ...]
        words: list[list[str]]  每个文本行的词/字符列表（PaddleOCR text_word）

    返回:
        base64 JPEG 标注图
    """
    h, w = img.shape[:2]
    image_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(image_rgb)
    draw = ImageDraw.Draw(pil_img)

    # 加载 CJK 字体（支持中文标注）
    try:
        font = ImageFont.truetype(
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            max(8, h // 45))
    except Exception:
        try:
            font = ImageFont.truetype(
                '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                max(10, h // 40))
        except Exception:
            font = ImageFont.load_default()

    colors = [
        (255, 50, 50), (50, 180, 50), (50, 120, 255),
        (200, 150, 0), (180, 50, 180), (0, 180, 180),
        (200, 100, 50), (100, 50, 200), (50, 200, 100),
        (200, 200, 50), (150, 100, 100), (100, 150, 100),
    ]

    for line_idx, (boxes, line_words) in enumerate(zip(word_boxes, words)):
        color = colors[line_idx % len(colors)]
        for wi, box in enumerate(boxes):
            x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
            # 画边框
            draw.rectangle([(x1, y1), (x2, y2)], outline=color, width=2)
            # 标注 OCR 识别文字（参与模板对比的文字）
            word = line_words[wi] if wi < len(line_words) else ''
            if word and word.strip():
                tx = x1
                ty = y2 + 1  # 框下方
                # 半透明背景标签
                tw = draw.textlength(word, font=font)
                draw.rectangle([(tx, ty), (tx + tw + 4, ty + 14)],
                               fill=(*color, 200) if len(color) == 3 else color)
                draw.text((tx + 2, ty), word, fill=(255, 255, 255), font=font)

        # 行号标注
        if boxes:
            first = boxes[0]
            draw.text((int(first[0]), int(first[1]) - 16),
                       f'L{line_idx+1}', fill=color, font=font)

    return _pil_to_b64(pil_img)
