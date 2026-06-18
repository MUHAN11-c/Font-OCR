"""
inspectors/clarity.py — 清晰度检测（Laplacian 方差）

从 quality.py 的 analyze_blur 提取。
"""
import cv2
import numpy as np


def analyze(gray: np.ndarray, box: dict) -> float:
    x1, y1 = max(0, box['x']), max(0, box['y'])
    x2 = min(gray.shape[1], x1 + box['w'])
    y2 = min(gray.shape[0], y1 + box['h'])
    if x2 <= x1 + 3 or y2 <= y1 + 3:
        return 0.0

    roi = gray[y1:y2, x1:x2]
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(roi)
    _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    ys, xs = np.where(binary > 0)
    if len(xs) < 5:
        return 0.0

    tx1 = max(0, xs.min() - 2)
    ty1 = max(0, ys.min() - 2)
    tx2 = min(binary.shape[1], xs.max() + 2)
    ty2 = min(binary.shape[0], ys.max() + 2)
    tight = roi[ty1:ty2, tx1:tx2]

    lap_var = cv2.Laplacian(tight, cv2.CV_64F).var()
    return round(min(1.0, max(0.0, lap_var / 500.0)), 2)
