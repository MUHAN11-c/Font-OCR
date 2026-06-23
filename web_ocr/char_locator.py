"""
char_locator.py — 字符级定位与可视化模块
══════════════════════════════════════════════════════════════

调用者：app.py
  - get_word_boxes(page_result)              → (word_boxes, text_word) | (None, None)
  - split_word_to_chars(binary, text)       → list 垂直投影拆分为单字符位置
  - draw_ocr_overlay(img, polys, txts)      → str  base64 JPEG OCR文字对比图（行级文字+随机色检测框）
  - render_ocr_template(img_shape, polys, txts) → np.ndarray BGR OCR模板图（白底黑字）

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
import io, base64, random

# PaddleOCR 官方字符渲染工具
from paddlex.inference.pipelines.ocr.result import draw_box_txt_fine
from paddlex.utils.fonts import SIMFANG_FONT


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


def build_char_regions(binary, word_boxes, text, gray_img=None):
    h, w = binary.shape
    regions = []
    if not word_boxes or not text:
        return regions

    if isinstance(word_boxes, list) and len(word_boxes) > 0:
        first = word_boxes[0]
        if isinstance(first, (int, float)):
            flat_boxes = [word_boxes]
            flat_words = [str(text)]
        elif isinstance(first, list) and len(first) == 4 and isinstance(first[0], (int, float)):
            flat_boxes = word_boxes
            flat_words = text if isinstance(text, list) else [text]
        elif isinstance(first, list) and isinstance(first[0], list):
            flat_boxes = []
            flat_words = []
            words_list = text if isinstance(text, list) else [[text]]
            for wb_list, w_list in zip(word_boxes, words_list):
                if not isinstance(w_list, list):
                    w_list = [w_list]
                for wb, w in zip(wb_list, w_list):
                    flat_boxes.append(wb)
                    flat_words.append(str(w))
        else:
            return regions
    else:
        return regions

    for wb, word in zip(flat_boxes, flat_words):
        x1, y1 = max(0, int(wb[0])), max(0, int(wb[1]))
        x2 = min(w, int(wb[2]))
        y2 = min(h, int(wb[3]))
        bw = x2 - x1
        n = len(word)
        if bw < 3 or n == 0:
            continue

        if n == 1:
            # 单字词（CJK/标点）：词框 = 字符位置
            cx1, cx2 = x1, x2
            gap_px = 0
            if regions:
                prev_end = regions[-1][1]
                gx1, gx2 = max(0, prev_end), min(w, cx1)
                if gx2 > gx1:
                    gap_px = np.count_nonzero(binary[:, gx1:gx2])
            regions.append((cx1, cx2, word, gap_px > 40))
        else:
            # 多字词（英文单词）：优先用局部灰度投影精确分割
            if gray_img is not None and n > 1:
                y1_g, y2_g = max(0, y1), min(gray_img.shape[0], y2)
                x1_g, x2_g = max(0, x1), min(gray_img.shape[1], x2)
                if x2_g > x1_g and y2_g > y1_g:
                    word_gray = gray_img[y1_g:y2_g, x1_g:x2_g]
                    char_splits = split_word_chars_local_proj(word_gray, word)
                    for cx1, cx2, ch in char_splits:
                        cx1, cx2 = x1 + cx1, x1 + cx2
                        gap_px = 0
                        if regions:
                            prev_end = regions[-1][1]
                            gx1, gx2 = max(0, prev_end), min(w, cx1)
                            if gx2 > gx1:
                                gap_px = np.count_nonzero(binary[:, gx1:gx2])
                        regions.append((max(0, cx1), min(w, cx2), ch, gap_px > 40))
                    continue

            # 回退：按字符数比例均分 + 二值投影微调
            for i, ch in enumerate(word):
                cx1 = x1 + int(bw * i / n)
                cx2 = x1 + int(bw * (i + 1) / n) if i < n - 1 else x2
                # 在均分点 ±char_w/4 范围找二值投影谷底微调
                if i < n - 1 and cx2 - cx1 > 4:
                    char_w = bw / n
                    sr = max(1, int(char_w / 4))
                    best_x = cx2
                    best_val = np.count_nonzero(binary[y1:y2, cx2-1:cx2+2])
                    for sx in range(max(cx1+2, cx2-sr), min(x2-2, cx2+sr)):
                        v = np.count_nonzero(binary[y1:y2, sx-1:sx+2])
                        if v < best_val:
                            best_val = v
                            best_x = sx
                    if best_val < np.count_nonzero(binary[y1:y2, cx2-2:cx2+3]) * 0.5:
                        cx2 = best_x
                gap_px = 0
                if regions:
                    prev_end = regions[-1][1]
                    gx1, gx2 = max(0, prev_end), min(w, cx1)
                    if gx2 > gx1:
                        gap_px = np.count_nonzero(binary[:, gx1:gx2])
                regions.append((max(0, cx1), min(w, cx2), ch, gap_px > 40))
    return regions


def build_char_regions_from_ocr(char_polys_line: list, text: str,
                                 offset_x: int = 0, offset_y: int = 0) -> list:
    """
    将 OCR 原生单字符多边形转为逐字符区域列表。

    char_polys_line: 单行的字符多边形 [[[x1,y1],[x2,y2],[x3,y3],[x4,y4]], ...]
    text:           对应行的 OCR 识别文本
    offset_x/y:     转为 ROI 内坐标的偏移量

    返回: [(x1, x2, ch, gap_contaminated), ...]
    """
    if not char_polys_line:
        return []
    regions = []
    for j, cp in enumerate(char_polys_line):
        try:
            poly = np.array(cp)
            cx1 = int(poly[:, 0].min()) - offset_x
            cx2 = int(poly[:, 0].max()) - offset_x
            ch = text[j] if j < len(text) else '?'
            regions.append((cx1, cx2, ch, False))
        except Exception:
            continue
    return regions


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


def draw_ocr_overlay(img: np.ndarray, polys: list, txts: list,
                    char_polys: list = None,
                    char_words: list = None) -> str:
    h, w = img.shape[:2]
    canvas = Image.new('RGB', (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    try:
        font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
        font_cjk = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    except Exception:
        font_path = font_cjk = None

    # ── 模式一：有单字符数据 → 官方 draw_box_txt_fine 渲染 ──
    if char_polys and char_words:
        COLORS_BGR = [(50,50,220),(50,160,50),(220,100,50),(0,130,200),
                      (180,50,160),(160,160,0),(40,80,200),(200,40,80)]
        # 累计画布，bitwise_and 叠加每个字符的文字
        vis_acc = np.ones((h, w, 3), dtype=np.uint8) * 255
        vis_boxes = np.ones((h, w, 3), dtype=np.uint8) * 255  # 框单独画，避免被and覆盖
        for line_idx in range(len(char_polys)):
            cp_line = char_polys[line_idx]
            cw_line = char_words[line_idx] if line_idx < len(char_words) else None
            if not cp_line or not cw_line:
                continue
            color = COLORS_BGR[line_idx % len(COLORS_BGR)]
            for j, cp in enumerate(cp_line):
                try:
                    cp_arr = np.array(cp, dtype=np.int32)
                    cxs = cp_arr[:, 0]; cys = cp_arr[:, 1]
                    if np.max(cxs) - np.min(cxs) < 2 or np.max(cys) - np.min(cys) < 2:
                        continue
                    # 官方方法：透视变换将文字贴合四边形
                    word = cw_line[j] if j < len(cw_line) else ''
                    if word:
                        char_img = draw_box_txt_fine(
                            (w, h), cp_arr, word, SIMFANG_FONT.path)
                        vis_acc = cv2.bitwise_and(vis_acc, char_img)
                    # 在框图层画四边形边框
                    pts = cp_arr.reshape((-1, 1, 2))
                    cv2.polylines(vis_boxes, [pts], True, color, 2)
                except Exception:
                    continue
        # 合并文字层和框层
        vis_np = cv2.bitwise_and(vis_acc, vis_boxes)
        vis_rgb = cv2.cvtColor(vis_np, cv2.COLOR_BGR2RGB)
        canvas = Image.fromarray(vis_rgb)
    else:
        # ── 模式二：无单字符数据 → 行级文字 + 行框（回退） ──
        for line_idx, (poly, txt) in enumerate(zip(polys, txts)):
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

                has_cjk = any('一' <= c <= '鿿' for c in txt)
                fp = font_cjk if has_cjk and font_cjk else font_path

                font_size = max(8, int(box_h * 0.8))
                try:
                    font = ImageFont.truetype(fp, font_size)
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
                        font = ImageFont.truetype(fp, new_size)
                        bbox = draw.textbbox((0, 0), txt, font=font)
                        text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
                    except Exception:
                        pass

                tx = x1 + 1
                ty = y1 + (box_h - text_h) // 2 - bbox[1]
                draw.text((tx, ty), txt, fill=(0, 0, 0), font=font)

                rand_color = (random.randint(30, 220), random.randint(30, 220), random.randint(30, 220))
                draw.rectangle([(x1, y1), (x2, y2)], outline=rand_color, width=1)
            except Exception:
                continue

    template_rgb = np.array(canvas)
    template_bgr = cv2.cvtColor(template_rgb, cv2.COLOR_RGB2BGR)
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


def draw_char_annotated(img: np.ndarray, char_polys: list,
                        char_words: list) -> Image.Image:
    """
    PaddleOCR 官方风格字符级双面板标注图。

    左面板：原图 + 逐字符四边形半透明填充
    右面板：白底 + draw_box_txt_fine 透视变换文字 + 四边形边框

    与 draw_annotated (行级) 保持一致的视觉风格。
    """
    from PIL import Image, ImageDraw
    import random as _random

    h, w = img.shape[:2]
    image_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    original = Image.fromarray(image_rgb)
    img_left = Image.fromarray(image_rgb)
    img_right = np.ones((h, w, 3), dtype=np.uint8) * 255
    _random.seed(0)
    draw_left = ImageDraw.Draw(img_left)

    # 每行一个色系，逐词同系不同色
    LINE_COLORS = [
        [(220,50,50),(240,100,80),(200,30,30),(250,130,100),(180,20,20)],
        [(50,160,50),(80,200,80),(30,130,30),(100,220,100),(20,120,20)],
        [(50,100,220),(80,140,250),(30,70,200),(100,160,255),(20,60,180)],
        [(200,130,0),(240,170,50),(170,100,0),(250,190,80),(160,90,0)],
        [(160,50,180),(200,80,210),(130,30,150),(220,100,230),(120,20,140)],
        [(0,160,160),(40,200,200),(0,130,130),(60,220,220),(0,120,120)],
    ]

    for line_idx in range(len(char_polys)):
        cp_line = char_polys[line_idx]
        cw_line = char_words[line_idx] if line_idx < len(char_words) else None
        if not cp_line or not cw_line:
            continue
        palette = LINE_COLORS[line_idx % len(LINE_COLORS)]

        for j, cp in enumerate(cp_line):
            try:
                cp_arr = np.array(cp, dtype=np.int32)
                cxs = cp_arr[:, 0]; cys = cp_arr[:, 1]
                if np.max(cxs) - np.min(cxs) < 2 or np.max(cys) - np.min(cys) < 2:
                    continue

                color = palette[j % len(palette)]
                color_bgr = (color[2], color[1], color[0])  # RGB→BGR

                # 左面板：四边形填充 + 细边框（小块也能看清）
                pts = [(int(x), int(y)) for x, y in cp_arr.tolist()]
                draw_left.polygon(pts, fill=color, outline=(
                    max(0, color[0]-60), max(0, color[1]-60), max(0, color[2]-60)))

                # 右面板：官方 draw_box_txt_fine + 四边形边框
                word = cw_line[j] if j < len(cw_line) else ''
                if word:
                    img_right_text = draw_box_txt_fine(
                        (w, h), cp_arr, word, SIMFANG_FONT.path)
                    pts_cv = cp_arr.reshape((-1, 1, 2))
                    cv2.polylines(img_right_text, [pts_cv], True, color_bgr, 1)
                    img_right = cv2.bitwise_and(img_right, img_right_text)
            except Exception:
                continue

    # 左面板半透明叠加
    img_left = Image.blend(original, img_left, 0.5)
    # 双面板拼合
    img_show = Image.new("RGB", (w * 2, h), (255, 255, 255))
    img_show.paste(img_left, (0, 0, w, h))
    img_show.paste(Image.fromarray(img_right), (w, 0, w * 2, h))
    return img_show



def extract_chars_ctc_watershed(page, pre_img, ocr_pipeline,
                               rec_polys=None, char_margin=0) -> list:
    """
    CTC 种子 + 射线搜索 → 最小逐字符框。

    算法（方案 A — 射线搜索）：
    1. CTC 识别模型给出每个字符的水平中心位置（种子点）
    2. 双阈值二值化 + 自适应核闭运算 → 高质量二值图
    3. 从每个种子点向左右做射线搜索，遇到连续空白列即停止
    4. 连通域验证：在搜索区域内找实际前景最左/最右像素
    5. 投影谷底约束：相邻字符边界不超过投影谷底，防止重叠
    6. y 坐标插值 → 全局坐标输出

    特点：自适应图像大小、收敛到最小紧贴框、不切笔画。
    """
    data = page.json['res']
    boxes = data.get('rec_boxes', [])
    texts = data.get('rec_texts', [])
    rec_model = ocr_pipeline.text_rec_model

    from scipy.ndimage import gaussian_filter1d

    all_chars = []

    for line_idx, (box, text) in enumerate(zip(boxes, texts)):
        x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
        line_h, line_w = y2 - y1, x2 - x1
        line_img = pre_img[y1:y2, x1:x2]
        line_gray = cv2.cvtColor(line_img, cv2.COLOR_BGR2GRAY)

        if line_img.size == 0 or line_w < 4:
            continue

        # ── 1. CTC 种子点 ──
        seeds = []
        try:
            rec_r = list(rec_model([line_img], return_word_box=True))
            if rec_r:
                _, word_info = rec_r[0]["rec_text"]
                col_num, wl, wcl, sl = word_info
                if col_num > 0:
                    cell = line_w / col_num
                    for word, wc, st in zip(wl, wcl, sl):
                        for ch, col in zip(word, wc):
                            cx = int((col + 0.5) * cell)
                            seeds.append((cx, ch))
        except Exception:
            continue

        n = len(seeds)
        if n < 2:
            continue

        # ── 2. 二值图（双阈值 + 自适应核闭运算） ──
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        line_eq = clahe.apply(line_gray)
        _, bin1 = cv2.threshold(line_eq, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        win_sz = max(3, min(99, (line_w // 4) | 1))
        bin2 = cv2.adaptiveThreshold(line_gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                      cv2.THRESH_BINARY_INV, win_sz, 4)
        binary = cv2.bitwise_or(bin1, bin2)

        char_spacing = line_w / n
        kw = max(2, int(char_spacing / 12))
        kh = max(2, line_h // 10)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kw, kh))
        binary_closed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

        # ── 3. 投影谷底（用于约束相邻字符不重叠） ──
        gray_inv = 255.0 - line_gray.astype(np.float64)
        top_g = gray_inv[:max(1, line_h // 3), :].mean(axis=0)
        bot_g = gray_inv[2 * line_h // 3:, :].mean(axis=0)
        edge_g_arr = np.abs(cv2.Sobel(line_gray, cv2.CV_64F, 1, 0, ksize=3)).mean(axis=0)
        for arr in [top_g, bot_g, edge_g_arr]:
            arr[:] = gaussian_filter1d(arr, sigma=max(0.8, line_w / 200))
            if arr.max() > arr.min():
                arr[:] = (arr - arr.min()) / (arr.max() - arr.min())
        gap_signal = (1.0 - top_g) * 0.4 + (1.0 - bot_g) * 0.4 + (1.0 - edge_g_arr) * 0.2
        col_fg = (top_g + bot_g) / 2.0

        # 投影谷底边界（硬约束，防止框重叠）
        proj_bounds = [0]
        for i in range(n - 1):
            lo = seeds[i][0] + max(2, (seeds[i+1][0] - seeds[i][0]) // 4)
            hi = seeds[i+1][0] - max(2, (seeds[i+1][0] - seeds[i][0]) // 4)
            if lo < hi:
                gap_x = lo + int(np.argmax(gap_signal[lo:hi]))
            else:
                gap_x = (seeds[i][0] + seeds[i+1][0]) // 2
            proj_bounds.append(gap_x)
        proj_bounds.append(line_w)

        # ── 4. 射线搜索：从种子点向左右找字符边界 ──
        # 自适应间隙阈值
        if char_spacing < 20:
            gap_thresh = 2
        elif char_spacing > 40:
            gap_thresh = max(2, int(char_spacing / 5))
        else:
            gap_thresh = max(2, int(char_spacing / 6))
        max_search = max(5, int(char_spacing * 0.6))

        # ── 字符类型分类函数 ──
        import unicodedata
        def _char_cat(ch):
            if not ch: return ''
            if '一' <= ch <= '鿿' or unicodedata.east_asian_width(ch) in ('W', 'F'):
                return 'cjk'
            if ch in './,[]:;-()':
                return 'punct'
            if ch.isdigit():
                return 'digit'
            if ch.isalpha():
                return 'alpha'
            return ''

        line_chars = []
        for i, (cx, ch) in enumerate(seeds):
            cat = _char_cat(ch)

            # ── 4a. 字符类型偏置（从2轮手动调整迭代学习）──
            bias_l, bias_r = 0, 0
            if cat == 'cjk':
                bias_l, bias_r = -2, 2
            elif cat == 'punct':
                bias_l, bias_r = -3, -5
            elif cat == 'alpha':
                bias_l, bias_r = -4, -3
            elif cat == 'digit':
                bias_l, bias_r = -2, -3

            # 投影约束（适度放宽，供偏置空间）
            expand = max(2, int(char_spacing * 0.25))
            left_limit = max(0, proj_bounds[i] - expand)
            right_limit = min(line_w, proj_bounds[i + 1] + expand)

            # 向左射线搜索（从 cx+bias_l 开始）
            search_left = cx + bias_l
            blank_run = 0
            for x in range(cx + bias_l, max(0, cx - max_search) - 1, -1):
                if not binary_closed[:, x].any():
                    blank_run += 1
                    if blank_run >= gap_thresh:
                        search_left = x + blank_run
                        break
                else:
                    blank_run = 0
            else:
                search_left = max(0, cx + bias_l - max_search)

            # 向右射线搜索（从 cx+bias_r 开始）
            search_right = cx + bias_r
            blank_run = 0
            for x in range(cx + bias_r, min(line_w, cx + max_search)):
                if not binary_closed[:, x].any():
                    blank_run += 1
                    if blank_run >= gap_thresh:
                        search_right = x - blank_run + 1
                        break
                else:
                    blank_run = 0
            else:
                search_right = min(line_w, cx + bias_r + max_search)

            # ── 5. 连通域精确定界 ──
            region = binary_closed[:, max(0, search_left):min(line_w, search_right)]
            if region.size > 0:
                col_has = (region > 0).any(axis=0)
                fg_cols = np.where(col_has)[0]
                if len(fg_cols) > 0:
                    left = search_left + int(fg_cols[0])
                    right = search_left + int(fg_cols[-1]) + 1
                else:
                    left, right = search_left, search_right
            else:
                left, right = left_limit, right_limit

            # 约束：不超出投影谷底
            left = max(left_limit, left)
            right = min(right_limit, right)

            # 最小宽度
            if right - left < 2:
                right = min(line_w, left + 2)

            # ── 6. y 坐标插值 + 全局坐标 ──
            if rec_polys is not None and line_idx < len(rec_polys):
                poly = np.array(rec_polys[line_idx])
                tl, tr = poly[0], poly[1]
                bl, br = poly[3], poly[2]
                t = (left + right) / 2 / line_w if line_w > 0 else 0.5
                ty1 = int(tl[1] + (tr[1] - tl[1]) * t)
                by1 = int(bl[1] + (br[1] - bl[1]) * t)
                cy1 = min(ty1, by1)
                cy2 = max(ty1, by1)
            else:
                cy1, cy2 = y1, y2

            if ch.strip():
                line_chars.append((x1 + left, cy1, x1 + right, cy2, ch))

        all_chars.extend(line_chars)

    return all_chars

def split_word_chars_local_proj(gray_roi: np.ndarray, word_text: str) -> list:
    """
    利用字符顶部/底部的无粘连区域做局部分割。

    激光蚀刻字符在笔画中间(h/3~2h/3)可能粘连，但顶部(0~h/3)和
    底部(2h/3~h)区域字符间有清晰间隙。用这两个区域做投影可精确分割。

    参数:
        gray_roi:  词区域的灰度图（原图，非二值化）
        word_text: 词文本（如 "Model"）

    返回:
        [(rel_x1, rel_x2, char), ...]  每个字符在区域内的相对 x 范围
    """
    h, w = gray_roi.shape
    n = len(word_text)
    if n <= 1 or w < 6 or h < 8:
        return [(0, w, word_text)]

    bg_val = float(np.median(gray_roi[:3, :]))

    # 顶部 1/3 + 底部 1/3 (避开中间粘连区)
    top = gray_roi[:max(1, h // 3), :]
    bot = gray_roi[2 * h // 3:, :]
    top_proj = np.clip(bg_val - top.astype(np.float64), 0, None).sum(axis=0)
    bot_proj = np.clip(bg_val - bot.astype(np.float64), 0, None).sum(axis=0)
    combined = top_proj + bot_proj

    if len(combined) > 3:
        combined = np.convolve(combined, np.ones(3) / 3, mode='same')

    # 均分初始 → 在局部投影谷底搜索精确边界
    search_r = max(2, int(w / n / 3))
    splits = []
    for i in range(1, n):
        init_x = int(w * i / n)
        lo, hi = max(1, init_x - search_r), min(w - 1, init_x + search_r)
        splits.append(lo + int(np.argmin(combined[lo:hi])))

    # 最小宽度约束
    min_w = max(2, int(w / n / 3))
    prev = 0
    refined = []
    for s in splits:
        if s - prev < min_w:
            s = prev + min_w
        refined.append(min(s, w - min_w * (n - len(refined) - 1)))
        prev = refined[-1]

    regions = []
    prev = 0
    for i, s in enumerate(refined):
        if i < n - 1:
            regions.append((prev, s, word_text[i]))
            prev = s
    regions.append((prev, w, word_text[n - 1]))
    return regions

