"""
quality.py — 镭雕字符质量分析
调用者：app.py → analyze_blur(), analyze_broken(), analyze_incomplete(), gen_quality_visuals()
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
    在裁剪图上绘制缺陷位置标注

    标注规则:
      - 模糊(blur 不合格): 整图红色半透明蒙层 + 文字提示
      - 断字(broken 不合格): 红色竖条标注密度异常位置
      - 不全(incomplete 不合格): 黄色虚线框标注异常字符段
      - 全部合格: 绿色边框

    参数:
        roi_rgb: 裁剪区域 RGB 图
        roi_binary: 裁剪区域二值图（与 roi_rgb 同尺寸）
        quality: {'blur', 'blur_pass', 'broken', 'broken_pass', 'broken_positions',
                   'incomplete', 'incomplete_pass', 'abnormal_segments', 'fill_pct'}

    返回:
        标注后的 BGR 图（用于 encode 输出）
    """
    result = roi_rgb.copy()
    h, w = result.shape[:2]

    blur_fail = not quality.get('blur_pass', True)
    broken_fail = not quality.get('broken_pass', True)
    incomplete_fail = not quality.get('incomplete_pass', True)
    any_fail = blur_fail or broken_fail or incomplete_fail

    # ── 1. 模糊：红色半透明蒙层 ──
    if blur_fail:
        overlay = result.copy()
        cv2.rectangle(overlay, (0, 0), (w - 1, h - 1), (0, 0, 255), -1)
        result = cv2.addWeighted(result, 0.65, overlay, 0.35, 0)

    # ── 2. 断字：红色竖条标注密度异常位置 ──
    if broken_fail:
        broken_positions = quality.get('broken_positions', [])
        band_w = max(2, w // 40)
        for x_pos in broken_positions:
            cx = min(x_pos, w - 1)
            x1 = max(0, cx - band_w // 2)
            x2 = min(w, cx + band_w // 2 + 1)
            # 红色半透明竖条
            band = result[:, x1:x2].copy()
            band[:, :, 0] = 0       # B
            band[:, :, 1] = 0       # G
            band[:, :, 2] = 255     # R
            result[:, x1:x2] = cv2.addWeighted(result[:, x1:x2], 0.4, band, 0.6, 0)

    # ── 3. 不全：黄色虚线框标注异常字符段 ──
    if incomplete_fail:
        abnormal_segments = quality.get('abnormal_segments', [])
        for (sx1, sx2) in abnormal_segments:
            x1 = max(0, int(sx1))
            x2 = min(w - 1, int(sx2))
            # 黄色虚线矩形框（用实线 + 间隔模拟虚线）
            dash_len = max(2, min(6, (x2 - x1) // 4))
            for dy in range(0, h, dash_len * 2):
                y1 = dy
                y2 = min(h, dy + dash_len)
                cv2.rectangle(result, (x1, y1), (x2, y2), (0, 255, 255), 1)

    # ── 4. 边框：红=不合格，绿=合格 ──
    border_color = (0, 0, 255) if any_fail else (0, 200, 0)
    border_w = max(2, min(h, w) // 20)
    cv2.rectangle(result, (0, 0), (w - 1, h - 1), border_color, border_w)

    # ── 5. 不合格维度标注（英文缩略词，中文描述由 HTML 承担） ──
    if any_fail:
        labels = []
        if blur_fail:
            labels.append(f'BLUR({quality.get("blur", "-")})')
        if broken_fail:
            labels.append(f'BROKEN({quality.get("broken", "-")})')
        if incomplete_fail:
            labels.append(f'INCOMPLETE({quality.get("fill_pct", "-")})')
        label = ' | '.join(labels)

        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.3, min(h, w) / 250)
        thickness = 1
        (tw, th), _ = cv2.getTextSize(label, font, font_scale, thickness)
        cv2.rectangle(result, (0, h - th - 6), (tw + 8, h), (0, 0, 200), -1)
        cv2.putText(result, label, (4, h - 4), font, font_scale, (255, 255, 255), thickness)

    return result


def gen_quality_visuals(img: np.ndarray, gray: np.ndarray, box: dict,
                         quality: dict = None) -> dict:
    """
    生成中间过程图像 + 缺陷位置标注图

    返回:
        {
            'crop': base64,         裁剪图
            'laplacian': base64,    Laplacian 边缘热力图
            'binary': base64,       Otsu 二值图
            'components': base64,   连通域着色图
            'defect_marked': base64, 缺陷位置标注图（新增）
        }
    """
    roi = _tight_roi(img, box, margin=8)
    if roi is None:
        return {}
    roi_gray = _tight_roi(gray, box, margin=8)
    if roi_gray is None:
        return {}

    crop_b64 = _np_to_b64(cv2.cvtColor(roi, cv2.COLOR_BGR2RGB))
    lap = cv2.Laplacian(roi_gray, cv2.CV_64F)
    lap_abs = cv2.convertScaleAbs(lap)
    laplacian_b64 = _np_to_b64(cv2.applyColorMap(lap_abs, cv2.COLORMAP_HOT))

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(roi_gray)
    _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    binary_b64 = _np_to_b64(binary)

    # 连通域着色（基于原始二值图，不修改）
    n_labels, labels = cv2.connectedComponents(binary)
    comp_vis = np.zeros((roi.shape[0], roi.shape[1], 3), dtype=np.uint8)
    for lbl in range(1, n_labels):
        color = np.random.randint(50, 255, 3, dtype=np.uint8)
        comp_vis[labels == lbl] = color
    comp_b64 = _np_to_b64(cv2.cvtColor(comp_vis, cv2.COLOR_RGB2BGR))

    # ── 生成缺陷位置标注图 ──
    defect_marked_b64 = ""
    if quality:
        roi_rgb = cv2.cvtColor(roi, cv2.COLOR_BGR2RGB)
        bin_for_overlay = binary  # 同尺寸的二值图
        marked = draw_defect_overlay(roi_rgb, bin_for_overlay, quality)
        defect_marked_b64 = _np_to_b64(marked)

    return {
        'crop': crop_b64, 'laplacian': laplacian_b64,
        'binary': binary_b64, 'components': comp_b64,
        'defect_marked': defect_marked_b64,
    }
