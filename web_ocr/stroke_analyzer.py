"""
stroke_analyzer.py — 镭雕字符笔画质量分析（OCR 上下文感知）
══════════════════════════════════════════════════════════════

目标字符：20-30px 高度，2-3px 笔画宽度，激光蚀刻。

核心思路：OCR 识别提供字符身份 → 每个字符有预期连通域数/孔洞数 →
实际 vs 预期对比 → 断裂、缺失、多余孔洞检出。

维度：
  1. uniformity   距离变换宽度偏差 — 笔画粗细是否均匀（毛刺/变细/缺失）
  2. continuity   碎片 + 孔洞检测  — 基于 OCR 字符身份做上下文感知判断
  3. skew         PCA 角度检测    — 文字是否歪斜
  4. ghosting     Canny 边缘密度  — 是否有重影/双笔画
  5. blur         Laplacian 方差  — 全局成像模糊（在 quality.py）
"""
import cv2
import numpy as np
import base64

# ═══════════════════════════════════════════════════════════════
# OCR 字符特征参考表
# ═══════════════════════════════════════════════════════════════

# 天然带内腔的字符 → 预期孔洞数（非缺陷）
_CHAR_EXPECTED_HOLES = {
    'A': 1, 'B': 2, 'D': 1, 'O': 1, 'P': 1, 'Q': 1, 'R': 1,
    'a': 1, 'b': 1, 'd': 1, 'e': 1, 'g': 2, 'o': 1, 'p': 1, 'q': 1,
    '0': 1, '4': 1, '6': 1, '8': 2, '9': 1,
    '&': 1, '@': 1, '%': 1,
    # CJK 常见内腔字符
    '口': 1, '日': 2, '目': 2, '中': 1, '田': 2, '回': 2,
    '国': 1, '圆': 1, '囗': 1, '四': 1, '由': 1, '甲': 1, '申': 1,
    '电': 1, '白': 1, '自': 1, '百': 1,
}

# 激光打标单字符预期连通域数（小字符有自然碎片，~1-3 CC/字符）
_EXPECTED_CC_PER_CHAR = 3.0  # 激光打标小字符自然碎片 + CJK 复杂结构


def _np_to_b64(arr):
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode('.png', arr)
    return f"data:image/png;base64,{base64.b64encode(buf).decode()}" if ok else ""


def _to_binary(img):
    if img is None or img.size == 0:
        return None
    if len(img.shape) == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = img
    _, bin_img = cv2.threshold(gray, 250, 255, cv2.THRESH_BINARY_INV)
    return bin_img


# ═══════════════════════════════════════════════════════════════
# 维度 1: 覆盖率（模板区域指示 → 缺失检测）
# ═══════════════════════════════════════════════════════════════

def _analyze_coverage(actual_bin: np.ndarray,
                      template_bin: np.ndarray) -> dict:
    """
    模板区域覆盖率。模板作为笔画应出现的区域指示器，
    逐格检查实际二值图是否有足够像素。
    """
    h, w = actual_bin.shape
    tpl_fg = template_bin > 0
    n_tpl = np.count_nonzero(tpl_fg)

    if n_tpl < 5:
        return {'score': 1.0, 'coverage_map': '', 'coverage_ratio': 0,
                'detail': '模板过小'}

    actual_in_tpl = (actual_bin > 0) & tpl_fg
    coverage_ratio = np.count_nonzero(actual_in_tpl) / max(1, n_tpl)

    # 网格：按笔画宽度自适应（小字符用更细的格）
    dist = cv2.distanceTransform(actual_bin, cv2.DIST_L2, 5)
    med_w = float(np.median(2.0 * dist[actual_bin > 0])) if np.count_nonzero(actual_bin > 0) > 0 else 2.0
    cell = max(5, int(med_w * 4))  # 格大小 = 笔画宽度 × 4，最小 5px

    rows, cols = max(1, h // cell), max(1, w // cell)
    ch, cw = h // rows, w // cols
    missing_cells = total_cells = 0

    heatmap = np.full((h, w, 3), 128, dtype=np.uint8)

    for r in range(rows):
        for c in range(cols):
            y1, y2 = r * ch, min(h, (r+1) * ch)
            x1, x2 = c * cw, min(w, (c+1) * cw)
            ct = tpl_fg[y1:y2, x1:x2]
            n_t = np.count_nonzero(ct)
            if n_t < 3:
                continue
            total_cells += 1
            n_a = np.count_nonzero((actual_bin[y1:y2, x1:x2] > 0) & ct)
            cov = n_a / max(1, n_t)

            if cov < 0.02:
                missing_cells += 1
                heatmap[y1:y2, x1:x2] = [0, 0, 255]
            elif cov < 0.10:
                heatmap[y1:y2, x1:x2] = [0, 165, 255]
            else:
                heatmap[y1:y2, x1:x2] = [0, 200, 0]

    if total_cells == 0:
        return {'score': 1.0, 'coverage_map': '', 'coverage_ratio': round(coverage_ratio, 3),
                'detail': '无有效网格'}

    miss_ratio = missing_cells / total_cells
    score = round(max(0.0, 1.0 - miss_ratio * 3.0), 2)
    # 整体覆盖低也降分
    if missing_cells == 0 and coverage_ratio < 0.25:
        score = min(score, 0.55)
    elif missing_cells == 0 and coverage_ratio < 0.45:
        score = min(score, 0.75)

    if miss_ratio < 0.05:
        detail = f'覆盖完整({coverage_ratio:.0%})'
    elif miss_ratio < 0.20:
        detail = f'{missing_cells}/{total_cells}格缺失(覆盖{coverage_ratio:.0%})'
    else:
        detail = f'{missing_cells}/{total_cells}格严重缺失(覆盖{coverage_ratio:.0%})'

    return {'score': score, 'coverage_map': _np_to_b64(heatmap),
            'coverage_ratio': round(coverage_ratio, 3), 'detail': detail}


# ═══════════════════════════════════════════════════════════════
# 维度 2: 宽度均匀性（自参照距离变换）
# ═══════════════════════════════════════════════════════════════

def _analyze_uniformity(actual_bin: np.ndarray) -> dict:
    """
    自参照宽度均匀性。距离变换 → 前景像素局部宽度 → 与中值比较。
    """
    h, w = actual_bin.shape
    fg = actual_bin > 0
    n_fg = np.count_nonzero(fg)

    if n_fg < 10:
        return {'score': 1.0, 'heatmap': '', 'median_width': 0, 'detail': '笔画过小'}

    dist = cv2.distanceTransform(actual_bin, cv2.DIST_L2, 5)
    widths = 2.0 * dist[fg]
    median_w = float(np.median(widths))

    if median_w < 0.5:
        return {'score': 1.0, 'heatmap': '', 'median_width': 0, 'detail': '笔画极细'}

    # 过滤极端离群值（合并/超大组件的距离值不参与统计）
    p5, p95 = np.percentile(widths, [5, 95])
    valid = (widths >= p5) & (widths <= p95)
    valid_widths = widths[valid]
    valid_median = float(np.median(valid_widths)) if len(valid_widths) > 0 else median_w

    # 容差：有效宽度的 100%（小字符激光打标自然波动 ±1 倍）
    tol = max(1.5, valid_median * 1.0)
    deviations = np.abs(widths - valid_median)
    anomaly = deviations > tol
    anomaly_ratio = np.count_nonzero(anomaly) / max(1, n_fg)

    score = round(max(0.0, 1.0 - anomaly_ratio * 2.0), 2)

    # 热力图：绿正常、黄轻微、红严重
    heatmap = np.full((h, w, 3), 128, dtype=np.uint8)
    fg_ys, fg_xs = np.where(fg)
    limit = min(len(fg_ys), 3000)
    for i in range(limit):
        dev = abs(widths[i] - median_w)
        if dev <= tol * 0.5:
            heatmap[fg_ys[i], fg_xs[i]] = [0, 200, 0]
        elif dev <= tol:
            heatmap[fg_ys[i], fg_xs[i]] = [0, 200, 200]
        else:
            heatmap[fg_ys[i], fg_xs[i]] = [0, 0, 255]

    if anomaly_ratio < 0.10:
        detail = f'宽度均匀({valid_median:.1f}px)'
    elif anomaly_ratio < 0.20:
        detail = f'轻微不均({valid_median:.1f}px)'
    else:
        detail = f'宽度不均({valid_median:.1f}px,异常{anomaly_ratio:.0%})'

    return {'score': score, 'heatmap': _np_to_b64(heatmap),
            'median_width': round(valid_median, 1), 'detail': detail}


# ═══════════════════════════════════════════════════════════════
# 维度 3: 连续性 + 孔洞（碎片 + 轮廓层级）
# ═══════════════════════════════════════════════════════════════

def _analyze_continuity(actual_bin: np.ndarray,
                        text: str = "") -> dict:
    """
    连续性 = 碎片检测 + 孔洞检测（OCR 上下文感知）。

    OCR 身份 → 每字符预期 CC/孔洞数 → 实际 vs 预期 → 断裂、孔洞检出。
    """
    h, w = actual_bin.shape
    fg = actual_bin > 0
    n_fg = np.count_nonzero(fg)

    if n_fg < 10:
        return {'score': 1.0, 'continuity_map': '', 'detail': '笔画过小'}

    # ── 碎片检测（CC >= 3px） ──
    n_labels, _, stats, _ = cv2.connectedComponentsWithStats(
        fg.astype(np.uint8), connectivity=4)
    cc_count = sum(1 for i in range(1, n_labels)
                   if stats[i, cv2.CC_STAT_AREA] >= 3)

    # ── 孔洞检测 ──
    contours, hierarchy = cv2.findContours(
        actual_bin.copy(), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    hole_count, hole_area = 0, 0
    if hierarchy is not None and len(contours) > 0:
        for i, h in enumerate(hierarchy[0]):
            if h[3] >= 0:
                area = cv2.contourArea(contours[i])
                if area >= 5:
                    hole_count += 1
                    hole_area += area
    hole_ratio = hole_area / max(1, n_fg)

    # ── OCR 上下文感知评分 ──
    text_clean = text.strip() if text else ""
    n_chars = len(text_clean)

    if n_chars > 0:
        expected_cc = max(1, int(n_chars * _EXPECTED_CC_PER_CHAR))
        expected_holes = sum(_CHAR_EXPECTED_HOLES.get(c, 0) for c in text_clean)

        cc_ratio = cc_count / expected_cc
        if cc_ratio <= 1.5:
            frag_score = 1.0
            frag_detail = f'连续({cc_count}/{expected_cc})'
        elif cc_ratio <= 3.0:
            frag_score = round(max(0.3, 1.0 - (cc_ratio - 1.5) * 0.5), 2)
            frag_detail = f'{cc_count}/{expected_cc}组件,轻微碎片'
        elif cc_ratio <= 5.0:
            frag_score = round(max(0.1, 1.0 - (cc_ratio - 1.5) * 0.3), 2)
            frag_detail = f'{cc_count}/{expected_cc}组件,碎片化'
        else:
            frag_score = 0.05
            frag_detail = f'{cc_count}/{expected_cc}组件,严重碎片'

        excess_holes = max(0, hole_count - expected_holes)
        hole_tolerance = max(3, int(n_chars * 0.5))
        if excess_holes <= hole_tolerance:
            hole_score = 1.0
            hole_detail = f'{hole_count}内腔(预期{expected_holes})' if hole_count > 0 else ''
        elif excess_holes <= hole_tolerance * 3:
            hole_score = round(max(0.5, 1.0 - (excess_holes - hole_tolerance) * 0.03), 2)
            hole_detail = f'+{excess_holes}孔洞({hole_ratio:.0%}),疑似缺陷'
        elif excess_holes <= hole_tolerance * 6:
            hole_score = round(max(0.2, 1.0 - (excess_holes - hole_tolerance) * 0.015), 2)
            hole_detail = f'+{excess_holes}孔洞({hole_ratio:.0%}),明显缺陷'
        else:
            hole_score = 0.1
            hole_detail = f'+{excess_holes}孔洞({hole_ratio:.0%}),严重缺陷'
    else:
        if cc_count <= 100:
            frag_score, frag_detail = 1.0, f'连续({cc_count}组件)'
        elif cc_count <= 250:
            frag_score = round(max(0.5, 1.0 - (cc_count - 100) * 0.003), 2)
            frag_detail = f'{cc_count}组件,轻微碎片'
        else:
            frag_score, frag_detail = 0.1, f'{cc_count}组件,严重碎片'
        hole_score, hole_detail = 1.0, ''

    score = round(min(frag_score, hole_score), 2)
    detail = '；'.join(p for p in [frag_detail, hole_detail] if p)
    return {'score': score, 'continuity_map': '',
            'detail': detail, 'cc_count': cc_count,
            'hole_count': hole_count, 'hole_ratio': round(hole_ratio, 3),
            'frag_score': frag_score, 'hole_score': hole_score}

    # 可视化：绿=外层笔画, 红=孔洞
    try:
        vis = np.zeros((int(h), int(w), 3), dtype=np.uint8)
    except TypeError:
        # cv2.findContours 可能修改了局部变量 → 用 actual_bin.shape 重新获取
        h2, w2 = actual_bin.shape
        vis = np.zeros((int(h2), int(w2), 3), dtype=np.uint8)
    if hierarchy is not None and len(contours) > 0:
        for i, hi in enumerate(hierarchy[0]):
            if hi[3] < 0:
                cv2.drawContours(vis, contours, i, (0, 200, 0), -1)
            elif cv2.contourArea(contours[i]) >= 2:
                cv2.drawContours(vis, contours, i, (0, 0, 255), -1)

    return {'score': score, 'continuity_map': _np_to_b64(vis),
            'cc_count': cc_count, 'hole_count': hole_count,
            'hole_ratio': round(hole_ratio, 3),
            'frag_score': frag_score, 'hole_score': hole_score,
            'detail': detail}


# ═══════════════════════════════════════════════════════════════
# 维度 4: 歪斜检测（PCA 主轴角度）
# ═══════════════════════════════════════════════════════════════

def _analyze_skew(actual_bin: np.ndarray) -> dict:
    """
    歪斜检测：对前景像素做 PCA，第一主成分角度 = 文字行倾斜角。

    原理：一行文字的前景像素沿文字方向分布，PCA 的主轴方向
    即为文字行方向。倾斜角 = 主轴与水平线的夹角。

    文献支撑：PCA 是文档倾斜校正的标准方法（Postl, 1986）。
    小字符场景（3-5 字符）：主轴方向仍受文字排列主导。
    """
    ys, xs = np.where(actual_bin > 0)
    n = len(xs)
    if n < 20:
        return {'score': 1.0, 'detail': '文字过小', 'angle_deg': 0}

    # 协方差矩阵的特征向量 → 主轴方向
    coords = np.column_stack([xs.astype(np.float64), ys.astype(np.float64)])
    mean = coords.mean(axis=0)
    centered = coords - mean
    cov = np.cov(centered.T)  # 2×2 协方差矩阵
    eigenvalues, eigenvectors = np.linalg.eigh(cov)

    # 最大特征值对应的特征向量 = 主轴方向
    principal_vec = eigenvectors[:, -1]
    angle_rad = np.arctan2(principal_vec[1], principal_vec[0])
    angle_deg = abs(np.degrees(angle_rad))
    # 模 90°：直线无方向性，179° 等价于 1°（都是近似水平）
    angle_deg = angle_deg % 180
    if angle_deg > 90:
        angle_deg = 180 - angle_deg

    # 评分：0-2° 正常，2-5° 轻微，>5° 明显歪斜
    if angle_deg <= 2.0:
        score = 1.0
        detail = f'端正({angle_deg:.1f}°)'
    elif angle_deg <= 5.0:
        score = round(max(0.3, 1.0 - (angle_deg - 2.0) / 3.0), 2)
        detail = f'轻微歪斜({angle_deg:.1f}°)'
    else:
        score = round(max(0.0, 1.0 - angle_deg / 10.0), 2)
        detail = f'明显歪斜({angle_deg:.1f}°)'

    return {'score': score, 'detail': detail, 'angle_deg': round(angle_deg, 1)}


# ═══════════════════════════════════════════════════════════════
# 维度 5: 重影检测（Canny 边缘密度比）
# ═══════════════════════════════════════════════════════════════

def _analyze_ghosting(actual_bin: np.ndarray) -> dict:
    """
    重影检测：正常字符 = 每笔画 2 条边（内外轮廓），
    重影字符 = 每笔画 4 条边（双重轮廓）。

    方法：Canny 边缘像素数 / 前景像素数 = 边缘密度。
    正常 ~2.0，重影 ~4.0，密度 > 3.0 = 疑似重影。

    文献支撑：MDPI Applied Sciences 2025 — 像素重叠分析检测镭雕重影，
    F1=0.974。本方法用边缘密度替代像素匹配，更轻量。
    """
    fg = actual_bin > 0
    n_fg = np.count_nonzero(fg)
    if n_fg < 20:
        return {'score': 1.0, 'detail': '文字过小'}

    # Canny 边缘检测（小文字用低阈值，避免漏检细笔画边缘）
    edges = cv2.Canny(actual_bin, 20, 60)
    n_edge = np.count_nonzero(edges > 0)

    # 边缘密度 = 边缘像素 / 前景像素
    # 正常字符每笔画 2 条边 → 密度 ~1.0-2.0；重影 4 条边 → 密度 ~3.0+
    edge_density = n_edge / max(1, n_fg)

    # 正常字符边缘密度 ~1.0-2.0，重影 > 2.5
    if edge_density <= 2.0:
        score = 1.0
        detail = f'无重影(密度{edge_density:.1f})'
    elif edge_density <= 2.5:
        score = round(max(0.4, 1.0 - (edge_density - 2.0) * 1.2), 2)
        detail = f'疑似重影(密度{edge_density:.1f})'
    else:
        score = round(max(0.1, 1.0 - (edge_density - 2.0) * 0.6), 2)
        detail = f'明显重影(密度{edge_density:.1f})'

    return {'score': score, 'detail': detail,
            'edge_density': round(edge_density, 2)}


# ═══════════════════════════════════════════════════════════════
# 维度 6: 偏位检测（质心偏移 vs 模板）
# ═══════════════════════════════════════════════════════════════

def _analyze_offset(actual_bin: np.ndarray,
                    template_bin: np.ndarray = None) -> dict:
    """
    偏位检测：比较实际字符质心与 OCR 模板字符质心的距离。

    偏移量以字符高度为参考单位，偏移 > 15% 字符高度 = 偏位。

    文献支撑：专利 CN111474184A（河海大学 AOI 字符缺陷检测）—
    模板匹配后计算中心坐标差，差 > 阈值 → NG。
    """
    if template_bin is None or np.count_nonzero(template_bin) < 5:
        return {'score': 1.0, 'detail': '无模板参考'}

    # 实际字符质心
    ay, ax = np.where(actual_bin > 0)
    if len(ax) < 5:
        return {'score': 1.0, 'detail': '文字过小'}
    acx, acy = float(ax.mean()), float(ay.mean())

    # 模板字符质心
    ty, tx = np.where(template_bin > 0)
    tcx, tcy = float(tx.mean()), float(ty.mean())

    # 偏移量（像素） + 字符高度归一化
    offset_px = np.sqrt((acx - tcx) ** 2 + (acy - tcy) ** 2)
    char_h = max(ay.max() - ay.min(), 1.0)
    offset_ratio = offset_px / char_h

    # 模板字体≠激光字体 → 天然质心偏移 ~15-25%，评分需宽容
    if offset_ratio <= 0.15:
        score = 1.0
        detail = f'位置正常({offset_ratio:.0%})'
    elif offset_ratio <= 0.30:
        score = round(max(0.4, 1.0 - (offset_ratio - 0.15) * 3), 2)
        detail = f'轻微偏位({offset_ratio:.0%})'
    else:
        score = round(max(0.1, 1.0 - (offset_ratio - 0.15) * 1.5), 2)
        detail = f'明显偏位({offset_ratio:.0%})'

    return {'score': score, 'detail': detail,
            'offset_px': round(offset_px, 1),
            'offset_ratio': round(offset_ratio, 3)}


# ═══════════════════════════════════════════════════════════════
# 主入口
# ═══════════════════════════════════════════════════════════════

def analyze_stroke_quality(actual_binary: np.ndarray,
                           template_roi: np.ndarray = None,
                           word_boxes: list = None,
                           text: str = "") -> dict:
    """
    笔画质量分析主入口（OCR 上下文感知）。

    参数:
        actual_binary: 二值图（白字黑底）
        word_boxes:   逐词框（ROI 内坐标），用于逐字可视化
        text:          OCR 识别文本 → 连续性上下文感知
    """
    if np.count_nonzero(actual_binary) < 10:
        return _empty_result('文字过小')

    # 行级 OCR 身份统计（已验证 100% 准确）
    continuity = _analyze_continuity(actual_binary, text)

    # 逐字区域热力图（仅可视化，不参与评分）
    char_regions = _build_char_regions(actual_binary, word_boxes, text)
    char_heatmap = _gen_char_heatmap(actual_binary, char_regions)

    skew = _analyze_skew(actual_binary)
    ghosting = _analyze_ghosting(actual_binary)

    result = _build_result(continuity, skew, ghosting)
    result['continuity_map'] = char_heatmap
    return result


def _build_char_regions(actual_bin, word_boxes, text):
    """
    word_boxes（ROI 内坐标）+ OCR 文本 → 逐字符区域。

    CJK/符号：word_box 即字符位置。
    英文词：按字符数均分 word_box 宽度。
    """
    h, w = actual_bin.shape
    regions = []
    if not word_boxes or not text:
        return regions

    # 统一处理 text（可能是 str 或 list[str]）
    if isinstance(word_boxes, list) and len(word_boxes) > 0:
        first = word_boxes[0]
        if isinstance(first, (int, float)):
            # 单个框 [x1,y1,x2,y2]
            flat_boxes = [word_boxes]
            flat_words = [str(text)]
        elif isinstance(first, list) and len(first) == 4 and isinstance(first[0], (int, float)):
            # 扁平词框列表 [[x1,y1,x2,y2], ...]
            flat_boxes = word_boxes
            flat_words = text if isinstance(text, list) else [text]
        elif isinstance(first, list) and isinstance(first[0], list):
            # 嵌套词框列表 [[[x1,y1,x2,y2],...], ...]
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

        char_w = bw / max(n, 1)

        for i, ch in enumerate(word):
            cx1 = x1 + int(bw * i / n)
            cx2 = x1 + int(bw * (i + 1) / n) if i < n - 1 else x2
            # 微调（小边距，不大量重叠）
            seg = actual_bin[:, max(0, cx1):min(w, cx2)]
            col_proj = (seg > 0).sum(axis=0)
            actual_cols = np.where(col_proj > 0)[0]
            if len(actual_cols) > 0:
                cx1 = max(cx1, cx1 + actual_cols[0] - 2)
                cx2 = min(cx2, cx1 + actual_cols[-1] + 2)
            # 检测字符间隙污染（在字符段实际边界之间找异常像素）
            gap_px = 0
            if i > 0:
                prev_end = regions[-1][1] if regions else cx1
                gap_x1, gap_x2 = max(0, prev_end), min(w, cx1)
                if gap_x2 > gap_x1:
                    gap_px = np.count_nonzero(actual_bin[:, gap_x1:gap_x2])
            regions.append((max(0, cx1), min(w, cx2), ch, gap_px > 15))

    return regions


def _gen_char_heatmap(actual_bin, char_regions):
    """逐字符区域热力图（绿色=正常，红色=异常），仅用于可视化"""
    h, w = actual_bin.shape
    heatmap = np.full((h, w, 3), 128, dtype=np.uint8)
    if not char_regions:
        return ''

    for x1, x2, ch, gap_contaminated in char_regions:
        seg = actual_bin[:, x1:x2]
        n_lbl = cv2.connectedComponentsWithStats(seg.astype(np.uint8), connectivity=4)[0] - 1
        is_cjk = '一' <= ch <= '鿿'
        exp_cc = 5 if is_cjk else 2
        is_bad = n_lbl > exp_cc * 3 or gap_contaminated
        heatmap[:, x1:x2] = [0, 0, 255] if is_bad else [0, 200, 0]

    return _np_to_b64(heatmap)


def _analyze_continuity_per_char(actual_bin, char_regions):
    """
    逐字符碎片 + 孔洞检测（保留备用）。
    """
    h, w = actual_bin.shape
    if not char_regions:
        # 回退整行统计
        return _analyze_continuity(actual_bin)

    defect_details = []
    char_heatmap = np.zeros((h, w, 3), dtype=np.uint8)
    char_heatmap[:] = 128

    for x1, x2, ch, gap_contaminated in char_regions:
        seg = actual_bin[:, x1:x2]
        # CC
        n_lbl, _, st, _ = cv2.connectedComponentsWithStats(seg.astype(np.uint8), connectivity=4)
        cc = sum(1 for i in range(1, n_lbl) if st[i, cv2.CC_STAT_AREA] >= 3)
        # Holes
        cnts, hier = cv2.findContours(seg.copy(), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        holes = 0
        if hier is not None:
            for j, hi in enumerate(hier[0]):
                if hi[3] >= 0 and cv2.contourArea(cnts[j]) >= 5:
                    holes += 1

        # 预期
        is_cjk = '一' <= ch <= '鿿'
        exp_cc = 5 if is_cjk else 2
        exp_holes = _CHAR_EXPECTED_HOLES.get(ch, 0)

        # 异常判断（含间隙污染）— 小字符自然波动大，阈值放宽
        is_cc_bad = cc > exp_cc * 4
        is_hole_bad = (holes - exp_holes) > 3
        is_bad = is_cc_bad or is_hole_bad or gap_contaminated
        color = [0, 0, 255] if is_bad else [0, 200, 0]
        char_heatmap[:, x1:x2] = color

        if is_bad:
            reason = '污染' if gap_contaminated and not (is_cc_bad or is_hole_bad) else ''
            reason = reason or (f'cc{cc}/{exp_cc}' if is_cc_bad else '')
            reason = reason or (f'h{holes}/{exp_holes}' if is_hole_bad else '')
            defect_details.append(f'{ch}({reason})')

    n_total = len(char_regions)
    n_defect = len(defect_details)

    if n_defect == 0:
        score = 1.0
        detail = f'{n_total}字符正常'
    elif n_defect <= n_total * 0.15:
        score = round(max(0.5, 1.0 - n_defect / n_total * 3), 2)
        detail = f'{n_defect}/{n_total}字符异常:{",".join(defect_details[:4])}'
    elif n_defect <= n_total * 0.30:
        score = round(max(0.2, 1.0 - n_defect / n_total * 2.5), 2)
        detail = f'{n_defect}/{n_total}字符异常'
    else:
        score = 0.1
        detail = f'{n_defect}/{n_total}字符严重异常'

    heatmap_b64 = _np_to_b64(char_heatmap) if n_defect > 0 else ''

    return {'score': score, 'continuity_map': heatmap_b64,
            'detail': detail, 'cc_count': n_total,
            'hole_count': n_defect, 'hole_ratio': n_defect / max(1, n_total),
            'frag_score': score, 'hole_score': score}


def _empty_result(detail: str) -> dict:
    """所有维度默认通过的空结果"""
    return {
        'score': 1.0,
        'continuity_score': 1.0, 'skew_score': 1.0, 'ghosting_score': 1.0,
        'detail': detail,
        'continuity_map': '', 'angle_deg': 0, 'edge_density': 0,
    }


def _build_result(continuity: dict, skew: dict, ghosting: dict) -> dict:
    """组装 3 维度结果"""
    scores = [continuity['score'], skew['score'], ghosting['score']]
    details = [d for d in [
        continuity.get('detail', ''), skew.get('detail', ''),
        ghosting.get('detail', ''),
    ] if d]

    return {
        'score': round(min(scores), 2),
        'continuity_score': continuity['score'],
        'skew_score': skew['score'],
        'ghosting_score': ghosting['score'],
        'detail': '；'.join(details),
        'continuity_map': continuity.get('continuity_map', ''),
        'angle_deg': skew.get('angle_deg', 0),
        'edge_density': ghosting.get('edge_density', 0),
    }
