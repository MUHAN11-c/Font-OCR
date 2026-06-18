"""
inspectors/stroke.py — OCR 驱动逐字符笔画分析（核心模块）

合并 stroke_analyzer.py 的全部 6 维度，改为逐字符 OCR 驱动。
"""
import cv2
import numpy as np
import base64

from char_database import get_char_features
from char_locator import split_word_to_chars, build_char_regions


def _np_to_b64(arr):
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode('.png', arr)
    return f"data:image/png;base64,{base64.b64encode(buf).decode()}" if ok else ""


def _analyze_continuity_per_char(binary, char_regions):
    h, w = binary.shape
    if not char_regions:
        return {'score': 1.0, 'detail': '无字符区域', 'cc_count': 0, 'hole_count': 0}

    defect_chars = []
    scores_cc, scores_hole = [], []
    heatmap = np.full((h, w, 3), 128, dtype=np.uint8)

    for x1, x2, ch, gap_contaminated in char_regions:
        sx1, sx2 = max(0, x1), min(w, x2)
        if sx2 <= sx1:
            continue
        seg = binary[:, sx1:sx2]
        feats = get_char_features(ch)
        exp_cc = feats['expected_cc']
        exp_holes = feats['expected_holes']

        n_lbl, _, st, _ = cv2.connectedComponentsWithStats(seg.astype(np.uint8), connectivity=4)
        cc = sum(1 for i in range(1, n_lbl) if st[i, cv2.CC_STAT_AREA] >= 3)

        cnts, hier = cv2.findContours(seg.copy(), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        holes = 0
        if hier is not None:
            for j, hi in enumerate(hier[0]):
                if hi[3] >= 0 and cv2.contourArea(cnts[j]) >= 5:
                    holes += 1

        cc_ok = cc <= exp_cc * 3
        hole_ok = (holes - exp_holes) <= 2
        is_bad = (not cc_ok) or (not hole_ok) or gap_contaminated

        heatmap[:, sx1:sx2] = [0, 0, 255] if is_bad else [0, 200, 0]

        cc_score = min(1.0, exp_cc * 3 / max(1, cc)) if cc > 0 else 1.0
        hole_score = 1.0 if hole_ok else max(0.2, 1.0 - (holes - exp_holes) * 0.1)

        scores_cc.append(cc_score)
        scores_hole.append(hole_score)

        if is_bad:
            parts = []
            if gap_contaminated:
                parts.append('污染')
            if not cc_ok:
                parts.append(f'cc{cc}/{exp_cc}')
            if not hole_ok:
                parts.append(f'h{holes}/{exp_holes}')
            defect_chars.append(f'{ch}({",".join(parts)})')

    n_total = len(char_regions)
    n_defect = len(defect_chars)

    if n_defect == 0:
        score = 1.0
        detail = f'{n_total}字符正常'
    elif n_defect <= n_total * 0.15:
        score = round(max(0.5, 1.0 - n_defect / n_total * 3), 2)
        detail = f'{n_defect}/{n_total}字符异常:{",".join(defect_chars[:4])}'
    elif n_defect <= n_total * 0.30:
        score = round(max(0.2, 1.0 - n_defect / n_total * 2.5), 2)
        detail = f'{n_defect}/{n_total}字符异常'
    else:
        score = 0.1
        detail = f'{n_defect}/{n_total}字符严重异常'

    return {
        'score': score, 'detail': detail,
        'cc_count': n_total, 'hole_count': n_defect,
        'heatmap': _np_to_b64(heatmap) if n_defect > 0 else '',
    }


def _analyze_uniformity(binary):
    fg = binary > 0
    n_fg = np.count_nonzero(fg)
    if n_fg < 10:
        return {'score': 1.0, 'heatmap': '', 'median_width': 0, 'detail': '笔画过小'}

    dist = cv2.distanceTransform(binary, cv2.DIST_L2, 5)
    widths = 2.0 * dist[fg]
    median_w = float(np.median(widths))
    if median_w < 0.5:
        return {'score': 1.0, 'heatmap': '', 'median_width': 0, 'detail': '笔画极细'}

    p5, p95 = np.percentile(widths, [5, 95])
    valid = (widths >= p5) & (widths <= p95)
    valid_widths = widths[valid]
    valid_median = float(np.median(valid_widths)) if len(valid_widths) > 0 else median_w

    tol = max(1.5, valid_median * 1.0)
    deviations = np.abs(widths - valid_median)
    anomaly = deviations > tol
    anomaly_ratio = np.count_nonzero(anomaly) / max(1, n_fg)
    score = round(max(0.0, 1.0 - anomaly_ratio * 2.0), 2)

    h, w = binary.shape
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

    return {
        'score': score, 'heatmap': _np_to_b64(heatmap),
        'median_width': round(valid_median, 1), 'detail': detail,
    }


def _analyze_skew(binary):
    ys, xs = np.where(binary > 0)
    n = len(xs)
    if n < 20:
        return {'score': 1.0, 'detail': '文字过小', 'angle_deg': 0}

    coords = np.column_stack([xs.astype(np.float64), ys.astype(np.float64)])
    mean = coords.mean(axis=0)
    centered = coords - mean
    cov = np.cov(centered.T)
    eigenvalues, eigenvectors = np.linalg.eigh(cov)
    principal_vec = eigenvectors[:, -1]
    angle_rad = np.arctan2(principal_vec[1], principal_vec[0])
    angle_deg = abs(np.degrees(angle_rad))
    angle_deg = angle_deg % 180
    if angle_deg > 90:
        angle_deg = 180 - angle_deg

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


def _analyze_ghosting(binary):
    fg = binary > 0
    n_fg = np.count_nonzero(fg)
    if n_fg < 20:
        return {'score': 1.0, 'detail': '文字过小'}

    edges = cv2.Canny(binary, 20, 60)
    n_edge = np.count_nonzero(edges > 0)
    edge_density = n_edge / max(1, n_fg)

    if edge_density <= 2.0:
        score = 1.0
        detail = f'无重影(密度{edge_density:.1f})'
    elif edge_density <= 2.5:
        score = round(max(0.4, 1.0 - (edge_density - 2.0) * 1.2), 2)
        detail = f'疑似重影(密度{edge_density:.1f})'
    else:
        score = round(max(0.1, 1.0 - (edge_density - 2.0) * 0.6), 2)
        detail = f'明显重影(密度{edge_density:.1f})'

    return {'score': score, 'detail': detail, 'edge_density': round(edge_density, 2)}


def _analyze_coverage(actual_bin, template_bin):
    # 若传入的是 BGR 彩色图 → 转为二值图（白字黑底）
    if len(template_bin.shape) == 3:
        tpl_gray = cv2.cvtColor(template_bin, cv2.COLOR_BGR2GRAY)
        _, template_bin = cv2.threshold(tpl_gray, 250, 255, cv2.THRESH_BINARY_INV)
    h, w = actual_bin.shape
    tpl_fg = template_bin > 0
    n_tpl = np.count_nonzero(tpl_fg)
    if n_tpl < 5:
        return {'score': 1.0, 'coverage_map': '', 'coverage_ratio': 0, 'detail': '模板过小'}

    actual_in_tpl = (actual_bin > 0) & tpl_fg
    coverage_ratio = np.count_nonzero(actual_in_tpl) / max(1, n_tpl)

    dist = cv2.distanceTransform(actual_bin, cv2.DIST_L2, 5)
    fg_vals = dist[actual_bin > 0]
    med_w = float(np.median(2.0 * fg_vals)) if np.count_nonzero(actual_bin > 0) > 0 else 2.0
    cell = max(5, int(med_w * 4))

    rows, cols = max(1, h // cell), max(1, w // cell)
    ch, cw = h // rows, w // cols
    missing_cells = total_cells = 0
    heatmap = np.full((h, w, 3), 128, dtype=np.uint8)

    for r in range(rows):
        for c in range(cols):
            y1_, y2_ = r * ch, min(h, (r + 1) * ch)
            x1_, x2_ = c * cw, min(w, (c + 1) * cw)
            ct = tpl_fg[y1_:y2_, x1_:x2_]
            n_t = np.count_nonzero(ct)
            if n_t < 3:
                continue
            total_cells += 1
            n_a = np.count_nonzero((actual_bin[y1_:y2_, x1_:x2_] > 0) & ct)
            cov = n_a / max(1, n_t)
            if cov < 0.02:
                missing_cells += 1
                heatmap[y1_:y2_, x1_:x2_] = [0, 0, 255]
            elif cov < 0.10:
                heatmap[y1_:y2_, x1_:x2_] = [0, 165, 255]
            else:
                heatmap[y1_:y2_, x1_:x2_] = [0, 200, 0]

    if total_cells == 0:
        return {'score': 1.0, 'coverage_map': '', 'coverage_ratio': round(coverage_ratio, 3),
                'detail': '无有效网格'}

    miss_ratio = missing_cells / total_cells
    score = round(max(0.0, 1.0 - miss_ratio * 3.0), 2)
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

    return {
        'score': score, 'coverage_map': _np_to_b64(heatmap),
        'coverage_ratio': round(coverage_ratio, 3), 'detail': detail,
    }


def _analyze_offset(actual_bin, template_bin=None):
    # 若传入的是 BGR 彩色图 → 转为二值图
    if template_bin is not None and len(template_bin.shape) == 3:
        tpl_gray = cv2.cvtColor(template_bin, cv2.COLOR_BGR2GRAY)
        _, template_bin = cv2.threshold(tpl_gray, 250, 255, cv2.THRESH_BINARY_INV)
    if template_bin is None or np.count_nonzero(template_bin) < 5:
        return {'score': 1.0, 'detail': '无模板参考', 'offset_px': 0, 'offset_ratio': 0}

    ay, ax = np.where(actual_bin > 0)
    if len(ax) < 5:
        return {'score': 1.0, 'detail': '文字过小', 'offset_px': 0, 'offset_ratio': 0}
    acx, acy = float(ax.mean()), float(ay.mean())

    ty, tx = np.where(template_bin > 0)
    tcx, tcy = float(tx.mean()), float(ty.mean())

    offset_px = np.sqrt((acx - tcx) ** 2 + (acy - tcy) ** 2)
    char_h = max(ay.max() - ay.min(), 1.0)
    offset_ratio = offset_px / char_h

    if offset_ratio <= 0.15:
        score = 1.0
        detail = f'位置正常({offset_ratio:.0%})'
    elif offset_ratio <= 0.30:
        score = round(max(0.4, 1.0 - (offset_ratio - 0.15) * 3), 2)
        detail = f'轻微偏位({offset_ratio:.0%})'
    else:
        score = round(max(0.1, 1.0 - (offset_ratio - 0.15) * 1.5), 2)
        detail = f'明显偏位({offset_ratio:.0%})'

    return {
        'score': score, 'detail': detail,
        'offset_px': round(offset_px, 1), 'offset_ratio': round(offset_ratio, 3),
    }


def analyze(binary: np.ndarray,
            word_boxes: list = None,
            text: str = "",
            template_roi: np.ndarray = None,
            char_regions: list = None) -> dict:
    if np.count_nonzero(binary) < 10:
        return _empty_result('文字过小')

    if char_regions is None:
        char_regions = build_char_regions(binary, word_boxes, text)
    continuity = _analyze_continuity_per_char(binary, char_regions)
    uniformity = _analyze_uniformity(binary)
    skew = _analyze_skew(binary)
    ghosting = _analyze_ghosting(binary)

    if template_roi is not None:
        coverage = _analyze_coverage(binary, template_roi)
        offset = _analyze_offset(binary, template_roi)
    else:
        coverage = {'score': 1.0, 'detail': '无模板参考', 'coverage_map': '', 'coverage_ratio': 1.0}
        offset = {'score': 1.0, 'detail': '无模板参考', 'offset_px': 0, 'offset_ratio': 0}

    return _build_result(continuity, skew, ghosting, uniformity, coverage, offset)


def _empty_result(detail: str) -> dict:
    return {
        'score': 1.0,
        'continuity_score': 1.0, 'skew_score': 1.0, 'ghosting_score': 1.0,
        'uniformity_score': 1.0, 'coverage_score': 1.0, 'offset_score': 1.0,
        'detail': detail,
        'continuity_map': '', 'angle_deg': 0, 'edge_density': 0,
        'median_width': 0, 'coverage_ratio': 1.0, 'offset_ratio': 0,
        'uniformity_heatmap': '', 'coverage_map': '',
    }


def _build_result(continuity, skew, ghosting, uniformity, coverage, offset):
    scores = [continuity['score'], skew['score'], ghosting['score'],
              uniformity['score'], coverage['score'], offset['score']]
    details = [d for d in [
        continuity.get('detail', ''), skew.get('detail', ''),
        ghosting.get('detail', ''), uniformity.get('detail', ''),
        coverage.get('detail', ''), offset.get('detail', ''),
    ] if d]

    return {
        'score': round(min(scores), 2),
        'continuity_score': continuity['score'],
        'skew_score': skew['score'],
        'ghosting_score': ghosting['score'],
        'uniformity_score': uniformity['score'],
        'coverage_score': coverage['score'],
        'offset_score': offset['score'],
        'detail': '；'.join(details),
        'continuity_map': continuity.get('heatmap', ''),
        'angle_deg': skew.get('angle_deg', 0),
        'edge_density': ghosting.get('edge_density', 0),
        'median_width': uniformity.get('median_width', 0),
        'coverage_ratio': coverage.get('coverage_ratio', 1.0),
        'offset_ratio': offset.get('offset_ratio', 0),
        'uniformity_heatmap': uniformity.get('heatmap', ''),
        'coverage_map': coverage.get('coverage_map', ''),
    }
