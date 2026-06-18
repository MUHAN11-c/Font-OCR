"""
inspectors/burr.py — 毛刺检测（修复逐字符映射）

使用 char_regions（split_word_to_chars）替代错误的 word_boxes[i] 对应 txt[i]。
"""
import cv2
import numpy as np

from char_database import get_char_features
from char_locator import split_word_to_chars, build_char_regions


def analyze(binary: np.ndarray,
            word_boxes: list = None,
            text: str = "",
            char_regions: list = None) -> dict:
    empty = {'score': 1.0, 'detail': '连通域正常', 'burr_chars': []}

    if char_regions is None:
        if not word_boxes or len(word_boxes) < 1:
            return empty
        char_regions = build_char_regions(binary, word_boxes, text)

    if not char_regions:
        return empty

    h, w = binary.shape
    regions = char_regions

    total_labels, labels, stats, _ = cv2.connectedComponentsWithStats(
        binary, connectivity=8)

    burr_chars = []
    scores = []

    for x1, x2, ch, _gap in regions:
        cx1, cx2 = max(0, x1), min(w, x2)
        seg_labels = labels[:, cx1:cx2]
        seg_areas = []
        for lbl in range(1, total_labels):
            count = np.sum(seg_labels == lbl)
            if count >= 2:
                seg_areas.append(count)

        feats = get_char_features(ch)
        expected = 2 if feats['is_closed'] else 1
        n_cc = len(seg_areas)
        tiny_cc = sum(1 for a in seg_areas if a <= 6)

        if n_cc >= expected + 3 or tiny_cc >= 3:
            burr_chars.append(ch)
            scores.append(0.35)
        elif n_cc >= expected + 1 and tiny_cc >= 1:
            scores.append(0.55)
        else:
            scores.append(1.0)

    if not scores:
        return empty

    score = round(min(scores), 2)
    detail = (f'{len(burr_chars)}个字符连通域异常(疑似毛刺)'
              if burr_chars else '连通域正常')

    return {'score': score, 'detail': detail, 'burr_chars': burr_chars}
