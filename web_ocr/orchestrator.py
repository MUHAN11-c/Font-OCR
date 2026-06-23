"""
orchestrator.py — 检测编排引擎（从 app.py 提取）

逐文字框 7 维度质量分析的主循环。
"""
import cv2
import numpy as np

from preprocessor import preprocess_roi
from inspectors import clarity, stroke, burr
from visualizer import gen_process_images, _np_to_b64
from char_locator import build_char_regions, build_char_regions_from_ocr
from char_database import get_char_features


def run_inspection(img, gray, ocr_results, ocr_template,
                   wb_for_results, words_for_draw,
                   char_polys_for_results, runtime_params,
                   ctc_char_regions=None) -> dict:
    pass_count = fail_count = 0
    quality_visuals = []
    char_qualities = []  # 字符级质量（逐词）

    blur_min = runtime_params['blur_min']
    continuity_min = runtime_params.get('continuity_min', 0.30)
    coverage_min = runtime_params.get('coverage_min', 0.40)
    skew_max = runtime_params.get('skew_max', 3.0)
    ghosting_max = runtime_params.get('ghosting_max', 2.5)
    offset_max = runtime_params.get('offset_max', 0.30)
    uniformity_min = runtime_params.get('uniformity_min', 0.60)

    for idx, r in enumerate(ocr_results):
        blur_score = clarity.analyze(gray, r)

        pre_result = preprocess_roi(img, r, margin=4)
        if pre_result is None:
            r['quality'] = _empty_quality(blur_score, blur_min)
            fail_count += 1
            continue

        roi_rgb, roi_gray_tight, roi_bin, (tx1, ty1) = pre_result

        template_roi = None
        if ocr_template is not None:
            x1_r, y1_r = r['x'], r['y']
            x2_r = min(ocr_template.shape[1], x1_r + r['w'])
            y2_r = min(ocr_template.shape[0], y1_r + r['h'])
            if x2_r > x1_r and y2_r > y1_r:
                template_full = ocr_template[y1_r:y2_r, x1_r:x2_r]
                bh, bw = roi_bin.shape
                template_roi = template_full[ty1:ty1 + bh, tx1:tx1 + bw]

        wb_global = wb_for_results[idx] if wb_for_results and idx < len(wb_for_results) else None
        words_line = words_for_draw[idx] if words_for_draw and idx < len(words_for_draw) else None
        wb_roi = None
        if wb_global:
            wb_roi = [[int(b[0]) - r['x'], int(b[1]) - r['y'],
                       int(b[2]) - r['x'], int(b[3]) - r['y']]
                      for b in wb_global]

        # 构建逐字符区域
        # 优先：CTC+分水岭（OCR种子指导CV分割，覆盖率93-97%）
        # 其次：垂直投影拆分
        # 回退：OCR原生单字符框
        char_regions = None
        char_polys_line = char_polys_for_results[idx] if char_polys_for_results and idx < len(char_polys_for_results) else None

        if ctc_char_regions is not None:
            # CTC+分水岭预计算区域（app.py 传入）
            # 筛选属于当前行 (r) 的字符
            x1_r, y1_r = r['x'], r['y']
            x2_r_img = min(img.shape[1], x1_r + r['w'])
            y2_r_img = min(img.shape[0], y1_r + r['h'])
            line_regions = [
                (cx1 - x1_r, cx2 - x1_r, ch, False)
                for cx1, cy1, cx2, cy2, ch in ctc_char_regions
                if abs(cy1 - y1_r) < 8 and cx1 >= x1_r - 2 and cx2 <= x2_r_img + 2
            ]
            if line_regions:
                char_regions = line_regions

        if not char_regions and wb_roi:
            # build_char_regions 需要完整 ROI 尺寸的 gray/binary 图像
            # wb_roi 是 ROI 内坐标, 局部分割需按此坐标索引灰度图
            x1_r, y1_r = r['x'], r['y']
            x2_r = min(img.shape[1], x1_r + r['w'])
            y2_r = min(img.shape[0], y1_r + r['h'])
            roi_gray_full = cv2.cvtColor(img[y1_r:y2_r, x1_r:x2_r], cv2.COLOR_BGR2GRAY)
            _, roi_bin_full = cv2.threshold(
                cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8)).apply(roi_gray_full),
                0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            char_regions = build_char_regions(roi_bin_full, wb_roi, r['text'],
                                              gray_img=roi_gray_full)
        if not char_regions and char_polys_line:
            char_regions = build_char_regions_from_ocr(
                char_polys_line, r['text'], r['x'], r['y'])

        # 坐标系对齐：char_regions 是 ROI 内坐标 → 转为 tight-crop 坐标
        if char_regions:
            shifted = []
            for x1, x2, ch, gap in char_regions:
                sx1 = max(0, x1 - tx1)
                sx2 = max(1, x2 - tx1)
                if sx2 > sx1:
                    shifted.append((sx1, sx2, ch, gap))
            char_regions = shifted

        stroke_result = stroke.analyze(roi_bin, wb_roi, r['text'], template_roi,
                                        char_regions=char_regions)
        burr_result = burr.analyze(roi_bin, wb_roi, r['text'],
                                    char_regions=char_regions) \
            if char_regions else {'score': 1.0, 'detail': '无字符区域', 'burr_chars': []}

        r['quality'] = {
            'blur': blur_score,
            'blur_pass': bool(blur_score >= blur_min),
            'continuity_score': stroke_result['continuity_score'],
            'continuity_pass': bool(stroke_result['continuity_score'] >= continuity_min),
            'skew_score': stroke_result['skew_score'],
            'skew_pass': bool(stroke_result.get('angle_deg', 0) <= skew_max),
            'ghosting_score': stroke_result['ghosting_score'],
            'ghosting_pass': bool(stroke_result.get('edge_density', 0) <= ghosting_max),
            'uniformity_score': stroke_result['uniformity_score'],
            'uniformity_pass': bool(stroke_result['uniformity_score'] >= uniformity_min),
            'coverage_score': stroke_result['coverage_score'],
            'coverage_pass': bool(stroke_result.get('coverage_ratio', 1.0) >= coverage_min),
            'offset_score': stroke_result['offset_score'],
            'offset_pass': bool(stroke_result.get('offset_ratio', 0) <= offset_max),
            'burr_score': burr_result['score'],
            'burr_pass': bool(burr_result['score'] >= 0.45),
            'detail': stroke_result['detail'],
            'angle_deg': stroke_result.get('angle_deg', 0),
            'edge_density': stroke_result.get('edge_density', 0),
            'median_width': stroke_result.get('median_width', 0),
            'coverage_ratio': stroke_result.get('coverage_ratio', 1.0),
            'offset_ratio': stroke_result.get('offset_ratio', 0),
            'burr_chars': burr_result.get('burr_chars', []),
            'continuity_map': stroke_result.get('continuity_map', ''),
            'uniformity_heatmap': stroke_result.get('uniformity_heatmap', ''),
            'coverage_map': stroke_result.get('coverage_map', ''),
        }

        all_pass = (r['quality']['blur_pass'] and
                    r['quality']['continuity_pass'] and
                    r['quality']['skew_pass'] and
                    r['quality']['ghosting_pass'] and
                    r['quality']['uniformity_pass'] and
                    r['quality']['coverage_pass'] and
                    r['quality']['offset_pass'] and
                    r['quality']['burr_pass'])
        if all_pass:
            pass_count += 1
        else:
            fail_count += 1

        # ── 逐字符质量分析 ──
        if char_regions:
            for cx1, cx2, ch, gap_contaminated in char_regions:
                seg = roi_bin[:, cx1:cx2]
                n_fg = np.count_nonzero(seg)
                if n_fg < 5:
                    char_qualities.append({
                        'char': ch, 'line': idx + 1,
                        'quality': {'cc_ok': True, 'hole_ok': True, 'gap_ok': True},
                        'thumb': '', 'detail': '正常',
                    })
                    continue
                feats = get_char_features(ch)
                exp_cc = feats['expected_cc']
                exp_holes = feats['expected_holes']
                # CC 计数
                n_lbl, labels, st, _ = cv2.connectedComponentsWithStats(
                    seg.astype(np.uint8), connectivity=4)
                cc = sum(1 for i in range(1, n_lbl)
                        if st[i, cv2.CC_STAT_AREA] >= 3)
                # 孔洞检测
                cnts, hier = cv2.findContours(seg.copy(), cv2.RETR_CCOMP,
                                               cv2.CHAIN_APPROX_SIMPLE)
                holes = 0
                if hier is not None:
                    for j, hi in enumerate(hier[0]):
                        if hi[3] >= 0 and cv2.contourArea(cnts[j]) >= 5:
                            holes += 1
                cc_ok = cc <= feats['expected_cc'] * 3
                hole_ok = (holes - feats['expected_holes']) <= 2
                gap_ok = not gap_contaminated
                bad_reasons = []
                if not cc_ok: bad_reasons.append(f'碎片({cc}/{feats["expected_cc"]})')
                if not hole_ok: bad_reasons.append(f'孔洞({holes}/{feats["expected_holes"]})')
                if not gap_ok: bad_reasons.append('间隙污染')
                detail = ','.join(bad_reasons) if bad_reasons else '正常'
                # ── 过程图（仅异常字符生成详细图） ──
                thumb = ''; cc_vis = ''; edge_vis = ''
                all_ok = cc_ok and hole_ok and gap_ok
                if n_fg > 5:
                    h_seg, w_seg = seg.shape
                    scale = min(1.0, 40.0 / max(h_seg, 1))
                    tw = max(4, int(w_seg * scale))
                    th = max(4, int(h_seg * scale))
                    small = cv2.resize(seg, (tw, th))
                    thumb = _np_to_b64(small)

                    if not all_ok:
                        # CC 着色图：不同连通域不同颜色
                        cc_vis = _char_cc_visual(labels, n_lbl, st)
                        # 边缘图：Canny 显示笔画结构
                        if w_seg > 3 and h_seg > 3:
                            e = cv2.Canny(seg, 20, 60)
                            e_small = cv2.resize(e, (tw, th))
                            # 彩色边缘：边缘=红，笔画=灰
                            ev = np.zeros((th, tw, 3), dtype=np.uint8)
                            ev[:] = [240, 240, 240]
                            ev[e_small > 0] = [50, 50, 220]
                            ev_small_bin = cv2.resize(seg, (tw, th))
                            ev[ev_small_bin > 0] = [200, 200, 200]
                            edge_vis = _np_to_b64(ev)

                char_qualities.append({
                    'char': ch, 'line': idx + 1,
                    'quality': {
                        'cc_ok': cc_ok, 'hole_ok': hole_ok, 'gap_ok': gap_ok,
                        'cc': cc, 'expected_cc': exp_cc,
                        'holes': holes, 'expected_holes': exp_holes,
                    },
                    'thumb': thumb, 'cc_vis': cc_vis, 'edge_vis': edge_vis,
                    'detail': detail,
                })

        visuals = gen_process_images(roi_rgb, roi_gray_tight, r['quality'],
                                     template_roi)
        quality_visuals.append({
            'index': len(quality_visuals),
            'text': r['text'],
            'quality': r['quality'],
            'visuals': visuals,
        })

    return {
        'pass_count': pass_count,
        'fail_count': fail_count,
        'quality_visuals': quality_visuals,
        'char_qualities': char_qualities,
    }


def _char_cc_visual(labels, n_lbl, st):
    """字符连通域着色图：黑底 + 不同 CC 不同颜色"""
    h, w = labels.shape
    vis = np.zeros((h, w, 3), dtype=np.uint8)
    color_map = [(200,50,50),(50,160,50),(50,100,220),(200,150,0),
                 (160,50,180),(0,160,160),(200,100,50),(100,50,200)]
    for lbl in range(1, n_lbl):
        if st[lbl, cv2.CC_STAT_AREA] >= 2:
            c = color_map[lbl % len(color_map)]
            vis[labels == lbl] = c
    scale = min(1.0, 40.0 / max(h, 1))
    tw = max(4, int(w * scale))
    th = max(4, int(h * scale))
    return _np_to_b64(cv2.resize(vis, (tw, th)))


def _empty_quality(blur_score, blur_min):
    return {
        'blur': blur_score, 'blur_pass': bool(blur_score >= blur_min),
        'continuity_score': 1.0, 'continuity_pass': True,
        'skew_score': 1.0, 'skew_pass': True,
        'ghosting_score': 1.0, 'ghosting_pass': True,
        'uniformity_score': 1.0, 'uniformity_pass': True,
        'coverage_score': 1.0, 'coverage_pass': True,
        'offset_score': 1.0, 'offset_pass': True,
        'burr_score': 1.0, 'burr_pass': True,
        'detail': '无法裁剪文字区域',
        'angle_deg': 0, 'edge_density': 0,
        'median_width': 0, 'coverage_ratio': 1.0, 'offset_ratio': 0,
        'burr_chars': [],
        'continuity_map': '', 'uniformity_heatmap': '', 'coverage_map': '',
    }
