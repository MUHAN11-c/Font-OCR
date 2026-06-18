"""
visualizer.py — 统一可视化（从 quality.py 提取）

提供过程图对比生成。
"""
import cv2
import numpy as np
import base64

from preprocessor import binarize_gray


def _np_to_b64(arr):
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode('.png', arr)
    return f"data:image/png;base64,{base64.b64encode(buf).decode()}" if ok else ""


def _stack_compare(a, b, label_a, label_b):
    if len(a.shape) == 2:
        a = cv2.cvtColor(a, cv2.COLOR_GRAY2BGR)
    if len(b.shape) == 2:
        b = cv2.cvtColor(b, cv2.COLOR_GRAY2BGR)
    ha, wa = a.shape[:2]
    hb, wb = b.shape[:2]
    max_h = max(ha, hb)
    max_w = max(wa, wb)
    panel = np.ones((max_h + 20, max_w * 2 + 4, 3), dtype=np.uint8) * 240
    panel[0:ha, 0:wa] = a
    panel[0:hb, max_w + 4:max_w + 4 + wb] = b
    cv2.putText(panel, label_a, (2, max_h + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 0), 1)
    cv2.putText(panel, label_b, (max_w + 6, max_h + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 0), 1)
    return panel


def gen_process_images(roi_rgb, roi_gray, quality, template_roi=None):
    h_roi, w_roi = roi_rgb.shape[:2]

    if template_roi is not None and template_roi.size > 0:
        if template_roi.shape[:2] == (h_roi, w_roi):
            tpl_aligned = template_roi
        else:
            tpl_aligned = cv2.resize(template_roi, (w_roi, h_roi))
    else:
        tpl_aligned = None

    bin_actual = binarize_gray(roi_gray)
    denoised = cv2.medianBlur(roi_gray, 3)
    clahe_obj = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    enhanced = clahe_obj.apply(denoised)

    bin_tpl = None
    if tpl_aligned is not None:
        tpl_gray = cv2.cvtColor(tpl_aligned, cv2.COLOR_BGR2GRAY)
        _, bin_tpl = cv2.threshold(tpl_gray, 250, 255, cv2.THRESH_BINARY_INV)

    compare_crop_b64 = ""
    if tpl_aligned is not None:
        compare_crop_b64 = _np_to_b64(
            _stack_compare(roi_rgb, tpl_aligned, 'ORIGINAL', 'OCR TEMPLATE'))

    denoise_b64 = _np_to_b64(
        _stack_compare(roi_gray, denoised, 'GRAY (ORIGINAL)', 'MEDIAN BLUR (3x3)'))

    clahe_b64 = _np_to_b64(
        _stack_compare(denoised, enhanced, 'DENOISED', 'CLAHE (8x8, clip=1.5)'))

    compare_binary_b64 = ""
    if bin_tpl is not None:
        compare_binary_b64 = _np_to_b64(
            _stack_compare(bin_actual, bin_tpl,
                           'BINARY (EDGE NORM)', 'BINARY (TEMPLATE)'))

    defect_marked_b64 = ""
    if quality:
        roi_marked = cv2.cvtColor(roi_rgb, cv2.COLOR_BGR2RGB)
        marked = _draw_defect_overlay(roi_marked, bin_actual, quality)
        defect_marked_b64 = _np_to_b64(marked)

    return {
        'compare_crop': compare_crop_b64,
        'denoise': denoise_b64,
        'clahe': clahe_b64,
        'compare_binary': compare_binary_b64,
        'defect_marked': defect_marked_b64,
    }


def _draw_defect_overlay(roi_rgb, binary, quality):
    overlay = roi_rgb.copy()
    h, w = overlay.shape[:2]

    continuity = quality.get('continuity_score', 1.0)
    if continuity < 0.5:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        edges = cv2.Canny(binary, 30, 90)
        edges_dilated = cv2.dilate(edges, kernel)
        overlay[edges_dilated > 0] = [255, 0, 0]

    if quality.get('skew_pass', True) is False:
        angle = quality.get('angle_deg', 0)
        cv2.putText(overlay, f'SKEW:{angle:.1f}deg', (4, h - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)

    if quality.get('ghosting_pass', True) is False:
        cv2.putText(overlay, 'GHOSTING', (4, 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)

    return overlay
