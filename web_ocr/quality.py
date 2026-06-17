"""
quality.py — 镭雕字符质量分析（保留 blur + 统一预处理 + 可视化）
══════════════════════════════════════════════════════════════

调用者：app.py
  - preprocess_roi(img, box)             → (roi_rgb, roi_gray, binary, (tx1,ty1))  统一预处理
  - analyze_blur(gray, box)              → float   清晰度评分
  - gen_quality_visuals(img, gray, box, quality) → dict  过程图 base64
  - draw_defect_overlay(roi_rgb, roi_bin, quality) → 缺陷标注图

笔画级缺陷检测（broken/incomplete/template/burr）已重构至 stroke_analyzer.py：
  analyze_stroke_quality(binary_roi, word_boxes, text) → 3 维度统一框架

预处理链（preprocess_roi 统一入口）：
  裁剪 ROI → CLAHE 增强 → Otsu 二值化（THRESH_BINARY_INV）→ 紧贴文字二次裁剪
  返回原始 RGB 图 + 灰度图 + 二值图 + 紧贴偏移量，避免各模块重复预处理。
"""
import base64, cv2, numpy as np


def _tight_roi(img: np.ndarray, box: dict, margin: int = 2):
    """从 PaddleOCR 检测框中裁剪紧贴文字内容的区域"""
    x1, y1 = max(0, box['x']), max(0, box['y'])
    x2 = min(img.shape[1], x1 + box['w'])
    y2 = min(img.shape[0], y1 + box['h'])
    if x2 <= x1 or y2 <= y1:
        return None
    roi = img[y1:y2, x1:x2]
    if len(roi.shape) == 3:
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    else:
        gray = roi
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    ys, xs = np.where(binary > 0)
    if len(xs) == 0:
        return None
    tx1 = max(0, xs.min() - margin)
    ty1 = max(0, ys.min() - margin)
    tx2 = min(binary.shape[1], xs.max() + margin)
    ty2 = min(binary.shape[0], ys.max() + margin)
    if tx2 <= tx1 or ty2 <= ty1:
        return None
    return roi[ty1:ty2, tx1:tx2]


def _binarize_gray(roi_gray: np.ndarray, border: int = 4) -> np.ndarray:
    """
    边沿背景归一化 + Otsu（统一算法，适配所有材质）。

    原理：OCR 检测框比文字大 → 框边沿 = 纯背景 → 采样边沿像素 →
    鲁棒统计（中位数 + MAD 修剪剔除镭射异常污染）→ 局部背景归一化。

    镭雕字符物理特征一致 → 归一化后统一为"亮字深底"→ Otsu 可靠工作。
    """
    h, w = roi_gray.shape
    if h <= border * 3 or w <= border * 3:
        _, binary = cv2.threshold(roi_gray, 0, 255,
                                   cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return binary

    # 1. 边沿背景采样
    bg_all = np.concatenate([
        roi_gray[:border, :].flatten(),
        roi_gray[-border:, :].flatten(),
        roi_gray[border:-border, :border].flatten(),
        roi_gray[border:-border, -border:].flatten(),
    ]).astype(np.float64)

    # 2. 鲁棒统计：中位数 + MAD 修剪（剔除镭射多笔/噪点污染边沿）
    bg_median = np.median(bg_all)
    bg_mad = np.median(np.abs(bg_all - bg_median)) + 1e-6
    inliers = bg_all[np.abs(bg_all - bg_median) < 2.0 * bg_mad]
    bg_robust_mean = float(np.mean(inliers)) if len(inliers) > 10 else bg_median
    bg_robust_std = float(np.std(inliers)) if len(inliers) > 10 else bg_mad

    # 3. 文字极性：中心 vs 边沿背景
    cm = border * 2
    center = (roi_gray[cm:-cm, cm:-cm]
              if h > cm * 2 and w > cm * 2
              else roi_gray[border:-border, border:-border])
    is_dark_text = float(np.mean(center)) < bg_robust_mean

    # 4. 差异 + 极性统一（文字 → 正值，背景 → 0）
    diff = roi_gray.astype(np.float64) - bg_robust_mean
    if is_dark_text:
        diff = -diff

    # 5. 固定缩放：背景 std × 2.5 = 255（浅底文字对比度低，需更敏感）
    scale = 255.0 / max(1.0, bg_robust_std * 2.5)
    normalized = np.clip(diff * scale, 0, 255).astype(np.uint8)

    # 6. Otsu（归一化后文字/背景分离度一致，Otsu 可靠）
    _, binary = cv2.threshold(normalized, 0, 255,
                               cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # 7. 最小后处理：仅去椒盐噪点，保字符缺陷特征
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
    n_labels, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=4)
    cleaned = np.zeros_like(binary)
    for lbl in range(1, n_labels):
        if stats[lbl, cv2.CC_STAT_AREA] > 3:
            cleaned[labels == lbl] = 255
    return cleaned


def preprocess_roi(img: np.ndarray, box: dict, margin: int = 4) -> tuple:
    """
    统一预处理入口：裁剪 ROI → 自适应二值化 → 紧贴文字二次裁剪

    参数:
        img:    BGR 图像（pre_img 空间）
        box:    PaddleOCR 检测框 {'x','y','w','h'}
        margin: 紧贴裁剪边距（分析用 4px，可视化用 8px）

    返回:
        (roi_rgb, roi_gray, binary_roi, (tx1, ty1))
        如果文字区域无效，返回 None
    """
    x1, y1 = max(0, box['x']), max(0, box['y'])
    x2 = min(img.shape[1], x1 + box['w'])
    y2 = min(img.shape[0], y1 + box['h'])
    if x2 <= x1 or y2 <= y1:
        return None

    # 第一次裁剪：PaddleOCR 检测框区域
    roi = img[y1:y2, x1:x2]
    if len(roi.shape) == 3:
        roi_gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    else:
        roi_gray = roi

    # 自适应二值化
    binary = _binarize_gray(roi_gray)

    # 找白色像素边界
    ys, xs = np.where(binary > 0)
    if len(xs) == 0:
        return None

    # 第二次裁剪：紧贴文字内容（加 margin）
    tx1 = max(0, xs.min() - margin)
    ty1 = max(0, ys.min() - margin)
    tx2 = min(binary.shape[1], xs.max() + margin)
    ty2 = min(binary.shape[0], ys.max() + margin)
    if tx2 <= tx1 or ty2 <= ty1:
        return None

    roi_rgb = roi[ty1:ty2, tx1:tx2]           # 紧贴裁剪的彩色图
    roi_gray_tight = roi_gray[ty1:ty2, tx1:tx2]  # 紧贴裁剪的灰度图
    binary_tight = binary[ty1:ty2, tx1:tx2]      # 紧贴裁剪的二值图

    return (roi_rgb, roi_gray_tight, binary_tight, (tx1, ty1))


def analyze_blur(gray: np.ndarray, box: dict) -> float:
    """清晰度：Laplacian 方差（紧贴文字裁剪）"""
    roi = _tight_roi(gray, box)
    if roi is None:
        return 0.0
    if len(roi.shape) == 3:
        roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    lap_var = cv2.Laplacian(roi, cv2.CV_64F).var()
    return round(min(1.0, max(0.0, lap_var / 500.0)), 2)


def analyze_broken(img: np.ndarray, box: dict) -> dict:
    """
    断字检测：逐字符内部密度分析

    核心思路:
      1. 先做垂直投影，找到字符边界（投影=0 的列为字符分隔符）
      2. 在每个字符内部做密度扫描，查找笔画断裂
      3. 字符间的自然间隙（空格、标点、斜杠等）不参与分析

    这样就不会把「/」「:」「[]」等标点造成的间隙误判为断字。

    返回:
        score: 0.0~1.0（越高越完整）
        detail: 文字描述
        broken_positions: [x1, x2, ...] 缺陷 x 坐标列表，供可视化标注
    """
    roi = _tight_roi(img, box)
    empty = {'score': 1.0, 'detail': '笔画密度均匀', 'broken_positions': []}
    if roi is None:
        return empty
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    h, w = binary.shape
    if w < 8:
        return empty

    # ── 1. 列投影 + 找字符边界 ──
    col_proj = (binary > 0).sum(axis=0).astype(np.float32)  # 每列白色像素数
    col_proj_norm = col_proj / max(1, h)                     # 归一化到 0~1

    # 找到连续有笔画的"字符段"
    char_segments = []   # [(x_start, x_end), ...]
    in_char = False
    seg_start = 0
    min_char_w = 3       # 最小字符宽度（像素），过滤噪点
    for x in range(w):
        if col_proj[x] > 0 and not in_char:
            in_char = True
            seg_start = x
        elif col_proj[x] == 0 and in_char:
            in_char = False
            if x - seg_start >= min_char_w:
                char_segments.append((seg_start, x))
    if in_char and w - seg_start >= min_char_w:
        char_segments.append((seg_start, w))

    if len(char_segments) < 2:
        return empty

    # 计算中位字符段宽度，跳过过窄的段（标点符号等）
    seg_widths = [ce - cs for (cs, ce) in char_segments]
    med_seg_w = np.median(seg_widths)
    narrow_threshold = max(3, med_seg_w * 0.35)  # 宽度不足中位数35%的视为标点

    # ── 2. 在每个字符段内部扫描密度异常 ──
    win_w = max(3, min(12, w // 35))  # 小窗口，精确定位
    step = max(1, win_w // 2)
    broken_positions = []

    for (cs, ce) in char_segments:
        seg_w = ce - cs
        if seg_w < narrow_threshold:
            continue  # 太窄：标点符号( [-/:等)，天然密度不均匀
        if seg_w < win_w * 2:
            continue  # 不足以做有效的窗口扫描
        seg_densities = []
        seg_positions = []
        for sx in range(cs, ce - win_w + 1, step):
            win = binary[:, sx:sx + win_w]
            seg_densities.append(np.count_nonzero(win) / (h * win_w))
            seg_positions.append(sx)

        if len(seg_densities) < 3:
            continue

        seg_med = np.median(seg_densities)
        if seg_med < 0.01:
            continue

        # 用字符段自己的统计特征，而非整行混合
        seg_mad = max(0.008, np.median([abs(d - seg_med) for d in seg_densities]))

        # 密度显著低于段内中位数且非零 = 笔画断裂
        # 排除首尾窗口（字符边缘自然密度下降）
        n = len(seg_densities)
        edge_skip = max(1, n // 6)  # 跳过首尾各 1/6 的窗口
        for i, d in enumerate(seg_densities):
            if i < edge_skip or i >= n - edge_skip:
                continue  # 边缘窗口，不算断裂
            if 0 < d < seg_med - 6 * seg_mad:
                broken_positions.append(seg_positions[i])

    n_broken = len(broken_positions)
    if n_broken == 0:
        return empty
    elif n_broken <= 2:
        score = round(max(0.0, 1.0 - n_broken * 0.15), 2)
        return {'score': score, 'detail': f'{n_broken}处笔画异常，疑似笔画断裂',
                'broken_positions': broken_positions}
    else:
        score = round(max(0.0, 1.0 - n_broken * 0.08), 2)
        return {'score': score, 'detail': f'{n_broken}处笔画异常，疑似多处断裂',
                'broken_positions': broken_positions}


def analyze_incomplete(img: np.ndarray, box: dict) -> dict:
    """
    不全检测：整体填充率 + 逐字符段边缘异常检测

    返回:
        score: 0.0~1.0（越高越完整）
        detail: 文字描述
        fill_pct: 白色像素填充率
        abnormal_segments: [(x1, x2), ...] 异常字符段的 x 范围，供可视化标注
    """
    roi = _tight_roi(img, box)
    empty = {'score': 1.0, 'detail': '正常', 'fill_pct': 0, 'abnormal_segments': []}
    if roi is None:
        return empty
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    h, w = binary.shape
    if w < 8 or h < 4:
        return empty

    total_px = binary.size
    white_px = np.count_nonzero(binary)
    fill_pct = white_px / max(1, total_px)

    # 逐字符段分析
    txt = box.get('text', '')
    n_chars = max(3, len(txt))
    seg_w = w / n_chars
    reasons = []
    score = 1.0
    abnormal_segments = []

    # 填充率评分（点阵文字天然偏低）
    if fill_pct < 0.10:
        score = min(score, round(fill_pct / 0.2, 2))
        reasons.append(f'点阵填充率极低({fill_pct:.0%}),疑似大面积缺失')
    elif fill_pct < 0.15:
        score = min(score, round(0.5 + (fill_pct - 0.10) / 0.1, 2))
        reasons.append(f'点阵填充率偏低({fill_pct:.0%}),可能存在缺失')

    # 逐段检测密度异常段
    overall_density = fill_pct
    for seg_i in range(n_chars):
        sx1 = int(seg_i * seg_w)
        sx2 = int((seg_i + 1) * seg_w) if seg_i < n_chars - 1 else w
        seg = binary[:, sx1:sx2]
        seg_density = np.count_nonzero(seg) / max(1, seg.size)
        # 段密度明显低于整体平均（不足整体的30%），标记为异常
        if seg_density < overall_density * 0.3 and overall_density > 0.02:
            abnormal_segments.append((sx1, sx2))

    if abnormal_segments and not reasons:
        score = min(score, 0.65)
        reasons.append(f'{len(abnormal_segments)}段填充异常(远低于整体密度)')

    # ── 毛刺检测：连通域聚类 → 逐字符自参照 ──
    # 把相近的连通域聚为字符簇，再比较各簇的连通域数量
    n_labels, _, comp_stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    if n_labels > 3:
        # 收集有效组件（面积 >= 2px），按 x 坐标排序
        comps = []
        for lbl in range(1, n_labels):
            area = comp_stats[lbl, cv2.CC_STAT_AREA]
            if area >= 2:
                cx = comp_stats[lbl, cv2.CC_STAT_LEFT] + comp_stats[lbl, cv2.CC_STAT_WIDTH] // 2
                comps.append((lbl, cx, area))
        comps.sort(key=lambda c: c[1])

        if len(comps) >= 5:
            # 计算组件间距的中位数，用于判定字符边界
            gaps = [comps[i][1] - comps[i-1][1] for i in range(1, len(comps))]
            med_gap = np.median(gaps) if gaps else 5
            # 间距 > 中位数*2 → 字符间边界（字符内间距通常 < 字符间间距）
            cluster_th = max(med_gap * 2.0, 8)

            # 聚类连通域为字符簇
            clusters = []  # [[(lbl, cx, area), ...], ...]
            cur = [comps[0]]
            for i in range(1, len(comps)):
                gap = comps[i][1] - comps[i-1][1]
                if gap <= cluster_th:
                    cur.append(comps[i])
                else:
                    clusters.append(cur)
                    cur = [comps[i]]
            clusters.append(cur)

            if len(clusters) >= 4:
                # 每簇的组件数
                cluster_counts = [len(c) for c in clusters]
                med_cnt = np.median(cluster_counts)
                mad_cnt = max(1.0, np.median([abs(c - med_cnt) for c in cluster_counts]))

                burr_clusters = []
                for i, cnt in enumerate(cluster_counts):
                    if cnt >= med_cnt + 3 * mad_cnt and cnt >= 4:
                        # 找到该簇的 x 范围
                        xs = [c[1] for c in clusters[i]]
                        burr_clusters.append((min(xs) - 2, max(xs) + 2))

                if burr_clusters:
                    score = min(score, max(0.30, 0.55 - len(burr_clusters) * 0.12))
                    reasons.append(f'{len(burr_clusters)}个字符毛刺异常(组件数明显多于其他字符)')
                    for (x1, x2) in burr_clusters:
                        abnormal_segments.append((int(x1), int(x2)))

    detail = '；'.join(reasons) if reasons else f'正常(填充{fill_pct:.0%})'
    return {'score': min(1.0, score), 'detail': detail, 'fill_pct': round(fill_pct, 2),
            'abnormal_segments': abnormal_segments}


def _np_to_b64(arr: np.ndarray) -> str:
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode('.png', arr)
    return f"data:image/png;base64,{base64.b64encode(buf).decode()}" if ok else ""


def draw_defect_overlay(roi_rgb: np.ndarray, roi_binary: np.ndarray,
                         quality: dict) -> np.ndarray:
    """
    在裁剪图上绘制缺陷位置标注（blur + continuity）

    标注规则:
      - 模糊(blur 不合格): 整图红色半透明蒙层
      - 全部合格: 绿色边框

    参数:
        roi_rgb:   裁剪区域 RGB 图
        roi_binary: 裁剪区域二值图（与 roi_rgb 同尺寸）
        quality:   {'blur', 'blur_pass', 'uniformity_score', 'uniformity_pass',
                     'continuity_score', 'continuity_pass',
                     'skew_score', 'skew_pass'}

    返回:
        标注后的 BGR 图（用于 encode 输出）

    注意：笔画级缺陷的详细标注（均匀性热力图/连续性断裂点/覆盖图）
    由 stroke_analyzer.py 生成，前端直接展示对应的过程图。
    """
    result = roi_rgb.copy()
    h, w = result.shape[:2]

    blur_fail = not quality.get('blur_pass', True)
    continuity_fail = not quality.get('continuity_pass', True)
    any_fail = blur_fail or continuity_fail

    # ── 1. 模糊：红色半透明蒙层 ──
    if blur_fail:
        overlay = result.copy()
        cv2.rectangle(overlay, (0, 0), (w - 1, h - 1), (0, 0, 255), -1)
        result = cv2.addWeighted(result, 0.65, overlay, 0.35, 0)

    # ── 2. 边框：红=不合格，绿=合格 ──
    border_color = (0, 0, 255) if any_fail else (0, 200, 0)
    border_w = max(2, min(h, w) // 20)
    cv2.rectangle(result, (0, 0), (w - 1, h - 1), border_color, border_w)

    # ── 3. 不合格维度标注（英文缩略词，中文描述由 HTML 承担） ──
    if any_fail:
        labels = []
        if blur_fail:
            labels.append(f'BLUR({quality.get("blur", "-")})')
        if continuity_fail:
            labels.append(f'FRAG/HOLE({quality.get("continuity_score", "-")})')
        label = ' | '.join(labels)

        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.3, min(h, w) / 250)
        thickness = 1
        (tw, th), _ = cv2.getTextSize(label, font, font_scale, thickness)
        cv2.rectangle(result, (0, h - th - 6), (tw + 8, h), (0, 0, 200), -1)
        cv2.putText(result, label, (4, h - 4), font, font_scale, (255, 255, 255), thickness)

    return result


def _stack_compare(top_img: np.ndarray, bottom_img: np.ndarray,
                    top_label: str, bottom_label: str) -> np.ndarray:
    """将两张图竖向拼接为上下对比图，红分隔线 + 绿标签"""
    h, w = top_img.shape[:2]
    # 统一尺寸
    if bottom_img.shape[:2] != (h, w):
        bottom_img = cv2.resize(bottom_img, (w, h))

    # 确保都是 BGR 3 通道
    def to_bgr(img):
        if len(img.shape) == 2:
            return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        return img if img.shape[2] == 3 else img[:, :, :3]

    top = to_bgr(top_img)
    bot = to_bgr(bottom_img)

    result = np.zeros((h * 2, w, 3), dtype=np.uint8)
    result[:h] = top
    result[h:] = bot
    # 红分隔线
    cv2.line(result, (0, h), (w, h), (0, 0, 255), 2)
    # 绿标签
    fs = max(0.3, h / 120)
    cv2.putText(result, top_label, (4, int(h * 0.08)),
                cv2.FONT_HERSHEY_SIMPLEX, fs, (0, 255, 0), 1)
    cv2.putText(result, bottom_label, (4, h + int(h * 0.08)),
                cv2.FONT_HERSHEY_SIMPLEX, fs, (0, 255, 0), 1)
    return result


def gen_quality_visuals(roi_rgb: np.ndarray, roi_gray: np.ndarray,
                         quality: dict = None,
                         template_roi: np.ndarray = None,
                         word_boxes: list = None,
                         words: list = None) -> dict:
    """
    生成质量分析过程图——全部上下对比格式 + 逐词对比

    过程图流水线：
      ① compare_crop      原图 / OCR模板         — 目视对比
      ② 中值滤波去噪      灰度图 / medianBlur
      ③ CLAHE增强         去噪图 / CLAHE增强
      ④ 二值化对比        原图二值 / 模板二值
      ⑤ 逐词对比          逐词轮廓对齐
      ⑥ 缺陷标注          诊断结论

    参数:
        roi_rgb:      紧贴裁剪后的原始彩色 ROI (BGR)，来自 preprocess_roi
        roi_gray:     紧贴裁剪后的灰度 ROI
        quality:      质量评分 dict
        template_roi: 同位置裁剪的 OCR 模板图（已对齐尺寸）
        word_boxes:   逐词框（ROI 内坐标）
        words:        逐词文本
    """
    h_roi, w_roi = roi_rgb.shape[:2]

    # 模板图（已由 app.py 按同一 preprocess_roi 边界裁剪好，尺寸应一致）
    if template_roi is not None and template_roi.size > 0:
        if template_roi.shape[:2] == (h_roi, w_roi):
            tpl_aligned = template_roi
        else:
            tpl_aligned = cv2.resize(template_roi, (w_roi, h_roi))
    else:
        tpl_aligned = None

    # ── 预处理链（与 _binarize_gray 一致） ──
    bin_actual = _binarize_gray(roi_gray)

    # 过程图用：轻度滤波后的灰度图
    denoised = cv2.medianBlur(roi_gray, 3)
    clahe_obj = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    enhanced = clahe_obj.apply(denoised)

    # 模板二值化
    bin_tpl = None
    if tpl_aligned is not None:
        tpl_gray = cv2.cvtColor(tpl_aligned, cv2.COLOR_BGR2GRAY)
        _, bin_tpl = cv2.threshold(tpl_gray, 250, 255, cv2.THRESH_BINARY_INV)

    # ── ① 原图 vs OCR模板 ──
    compare_crop_b64 = ""
    if tpl_aligned is not None:
        compare_crop_b64 = _np_to_b64(
            _stack_compare(roi_rgb, tpl_aligned, 'ORIGINAL', 'OCR TEMPLATE'))

    # ── ② 去噪前后对比 ──
    denoise_b64 = _np_to_b64(
        _stack_compare(roi_gray, denoised, 'GRAY (ORIGINAL)', 'MEDIAN BLUR (3x3)'))

    # ── ③ CLAHE 增强前后对比 ──
    clahe_b64 = _np_to_b64(
        _stack_compare(denoised, enhanced, 'DENOISED', 'CLAHE (8x8, clip=1.5)'))

    # ── ④ 二值化对比（原图 vs 模板） ──
    compare_binary_b64 = ""
    if bin_tpl is not None:
        compare_binary_b64 = _np_to_b64(
            _stack_compare(bin_actual, bin_tpl,
                           'BINARY (EDGE NORM)', 'BINARY (TEMPLATE)'))

    # ── ⑤ 缺陷标注 ──
    defect_marked_b64 = ""
    if quality:
        roi_marked = cv2.cvtColor(roi_rgb, cv2.COLOR_BGR2RGB)
        marked = draw_defect_overlay(roi_marked, bin_actual, quality)
        defect_marked_b64 = _np_to_b64(marked)

    return {
        'compare_crop': compare_crop_b64,
        'denoise': denoise_b64,
        'clahe': clahe_b64,
        'compare_binary': compare_binary_b64,
        'defect_marked': defect_marked_b64,
    }


def _gen_per_char_grid(roi: np.ndarray, template_roi: np.ndarray,
                        word_boxes: list, words: list) -> str:
    """
    逐词拆分对比网格（轮廓定位对齐）。

    对每个词框独立找实际轮廓边界，上下拼接（上=原图，下=模板），
    不依赖 PaddleOCR 框的精确位置。
    """
    h_roi, w_roi = roi.shape[:2]
    # 原图二值（复用统一预处理）
    if len(roi.shape) == 3:
        roi_gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    else:
        roi_gray = roi
    bin_actual = _binarize_gray(roi_gray)
    # 模板二值
    if len(template_roi.shape) == 3:
        tpl_gray = cv2.cvtColor(template_roi, cv2.COLOR_BGR2GRAY)
    else:
        tpl_gray = template_roi
    _, bin_tpl = cv2.threshold(tpl_gray, 250, 255, cv2.THRESH_BINARY_INV)

    def _find_contour_bbox(binary, x1, y1, x2, y2, margin=2):
        """在指定区域内找前景像素的真实轮廓边界"""
        region = binary[y1:y2, x1:x2]
        ys, xs = np.where(region > 0)
        if len(xs) < 3:
            return None
        rx1 = max(x1, x1 + xs.min() - margin)
        ry1 = max(y1, y1 + ys.min() - margin)
        rx2 = min(x1 + region.shape[1], x1 + xs.max() + margin)
        ry2 = min(y1 + region.shape[0], y1 + ys.max() + margin)
        return (rx1, ry1, rx2, ry2)

    char_strips = []
    char_labels = []

    for wb, word in zip(word_boxes, words):
        if not word or not word.strip():
            continue
        x1, y1, x2, y2 = (max(0, int(wb[0])), max(0, int(wb[1])),
                           min(w_roi, int(wb[2])), min(h_roi, int(wb[3])))
        if x2 - x1 <= 2 or y2 - y1 <= 2:
            continue

        # 找实际词框的真实轮廓边界
        bbox_a = _find_contour_bbox(bin_actual, x1, y1, x2, y2)
        if bbox_a is None:
            continue
        ax1, ay1, ax2, ay2 = bbox_a

        # 找模板词框的真实轮廓边界
        bbox_t = _find_contour_bbox(bin_tpl, x1, y1, x2, y2)
        if bbox_t is None:
            continue
        tx1, ty1, tx2, ty2 = bbox_t

        # 裁剪
        crop_a = bin_actual[ay1:ay2, ax1:ax2]
        crop_t = bin_tpl[ty1:ty2, tx1:tx2]

        # 统一画布尺寸（取双方最大宽高 + 边距）
        max_w = max(crop_a.shape[1], crop_t.shape[1]) + 4
        max_h = max(crop_a.shape[0], crop_t.shape[0]) + 4

        # 居中放入画布
        def center_pad(img_arr, mw, mh):
            out = np.zeros((mh, mw), dtype=np.uint8)
            ox = (mw - img_arr.shape[1]) // 2
            oy = (mh - img_arr.shape[0]) // 2
            out[oy:oy + img_arr.shape[0], ox:ox + img_arr.shape[1]] = img_arr
            return out

        pad_a = center_pad(crop_a, max_w, max_h)
        pad_t = center_pad(crop_t, max_w, max_h)

        # 上下拼接：上=原图，下=模板
        strip = np.zeros((max_h * 2, max_w, 3), dtype=np.uint8)
        strip[:max_h, :, :] = cv2.cvtColor(pad_a, cv2.COLOR_GRAY2BGR)
        strip[max_h:, :, :] = cv2.cvtColor(pad_t, cv2.COLOR_GRAY2BGR)
        cv2.line(strip, (0, max_h), (max_w, max_h), (0, 0, 255), 1)

        char_strips.append(strip)
        char_labels.append(word)

    if not char_strips:
        return ""

    max_strip_h = max(s.shape[0] for s in char_strips) + 14
    grid_w = sum(s.shape[1] + 4 for s in char_strips) + 4
    grid = np.ones((max_strip_h, grid_w, 3), dtype=np.uint8) * 255

    cx = 2
    for strip, label in zip(char_strips, char_labels):
        sh, sw = strip.shape[:2]
        cv2.putText(grid, label, (cx + sw // 2 - 6, 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 200), 1)
        grid[14:14 + sh, cx:cx + sw] = strip
        cx += sw + 4

    return _np_to_b64(grid)
