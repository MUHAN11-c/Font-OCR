"""
preprocessor.py — 图像预处理（从 quality.py 提取）

提供：
  - binarize_gray(roi_gray)     → binary      边沿归一化+Otsu二值化
  - preprocess_roi(img, box)    → (rgb, gray, bin, offset)  统一预处理入口
"""

import cv2
import numpy as np


def binarize_gray(roi_gray: np.ndarray, border: int = 4) -> np.ndarray:
    h, w = roi_gray.shape
    if h <= border * 3 or w <= border * 3:
        _, binary = cv2.threshold(roi_gray, 0, 255,
                                   cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return binary

    bg_all = np.concatenate([
        roi_gray[:border, :].flatten(),
        roi_gray[-border:, :].flatten(),
        roi_gray[border:-border, :border].flatten(),
        roi_gray[border:-border, -border:].flatten(),
    ]).astype(np.float64)

    bg_median = np.median(bg_all)
    bg_mad = np.median(np.abs(bg_all - bg_median)) + 1e-6
    inliers = bg_all[np.abs(bg_all - bg_median) < 2.0 * bg_mad]
    bg_robust_mean = float(np.mean(inliers)) if len(inliers) > 10 else bg_median
    bg_robust_std = float(np.std(inliers)) if len(inliers) > 10 else bg_mad

    cm = border * 2
    center = (roi_gray[cm:-cm, cm:-cm]
              if h > cm * 2 and w > cm * 2
              else roi_gray[border:-border, border:-border])
    is_dark_text = float(np.mean(center)) < bg_robust_mean

    diff = roi_gray.astype(np.float64) - bg_robust_mean
    if is_dark_text:
        diff = -diff

    scale = 255.0 / max(1.0, bg_robust_std * 2.5)
    normalized = np.clip(diff * scale, 0, 255).astype(np.uint8)

    _, binary = cv2.threshold(normalized, 0, 255,
                               cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # 最小后处理：去椒盐噪点，保留字符缺陷特征
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
    n_labels, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=4)
    cleaned = np.zeros_like(binary)
    for lbl in range(1, n_labels):
        if stats[lbl, cv2.CC_STAT_AREA] > 3:
            cleaned[labels == lbl] = 255
    return cleaned


def preprocess_roi(img: np.ndarray, box: dict, margin: int = 4):
    x1, y1 = max(0, box['x']), max(0, box['y'])
    x2 = min(img.shape[1], x1 + box['w'])
    y2 = min(img.shape[0], y1 + box['h'])
    if x2 <= x1 or y2 <= y1:
        return None

    roi = img[y1:y2, x1:x2]
    if len(roi.shape) == 3:
        roi_gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    else:
        roi_gray = roi

    binary = binarize_gray(roi_gray)

    ys, xs = np.where(binary > 0)
    if len(xs) == 0:
        return None

    tx1 = max(0, xs.min() - margin)
    ty1 = max(0, ys.min() - margin)
    tx2 = min(binary.shape[1], xs.max() + margin)
    ty2 = min(binary.shape[0], ys.max() + margin)
    if tx2 <= tx1 or ty2 <= ty1:
        return None

    roi_rgb = roi[ty1:ty2, tx1:tx2]
    roi_gray_tight = roi_gray[ty1:ty2, tx1:tx2]
    binary_tight = binary[ty1:ty2, tx1:tx2]

    return (roi_rgb, roi_gray_tight, binary_tight, (tx1, ty1))
