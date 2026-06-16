"""
burr_detector.py — 连通域毛刺验证模块
逐字符连通域分析，辅助验证模板差分发现的毛刺。

调用者：app.py → analyze_char_cc()
"""
import cv2
import numpy as np
import base64


# 含封闭内腔的字符（预期连通域数 = 2: 外轮廓 + 内腔）
_CLOSED_CHARS = set('B80OoQqR4A6D9gPd%&@')


def _np_to_b64(arr: np.ndarray) -> str:
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode('.png', arr)
    return f"data:image/png;base64,{base64.b64encode(buf).decode()}" if ok else ""


def analyze_char_cc(binary: np.ndarray, word_boxes: list,
                     txt: str = "") -> dict:
    """
    逐字符连通域毛刺检测

    参数:
        binary: 整行文字的二值图（白字黑底）
        word_boxes: 该行的词框 [[x1,y1,x2,y2], ...]
        txt: 对应文本字符串

    返回:
        score: 0.0~1.0（越低毛刺越多）
        detail: 描述
        burr_chars: 毛刺字符索引列表
        cc_images: 连通域着色图 base64 列表
    """
    empty = {'score': 1.0, 'detail': '连通域正常',
             'burr_chars': [], 'cc_images': []}
    if word_boxes is None or len(word_boxes) < 2:
        return empty

    h, w = binary.shape
    burr_chars = []
    cc_images = []
    scores = []
    total_labels, labels, stats, _ = cv2.connectedComponentsWithStats(
        binary, connectivity=8)

    for i, wb in enumerate(word_boxes):
        char = txt[i] if txt and i < len(txt) else '?'
        cx1 = max(0, int(wb[0]))
        cx2 = min(w, int(wb[2]))
        cy1 = max(0, int(wb[1]))
        cy2 = min(h, int(wb[3]))
        if cx2 <= cx1 + 2 or cy2 <= cy1 + 2:
            continue

        # 统计字符框内连通域
        seg_labels = labels[cy1:cy2, cx1:cx2]
        seg_areas = []
        for lbl in range(1, total_labels):
            count = np.sum(seg_labels == lbl)
            if count >= 2:
                seg_areas.append(count)

        expected = 2 if char in _CLOSED_CHARS else 1
        n_cc = len(seg_areas)
        tiny_cc = sum(1 for a in seg_areas if a <= 6)

        if n_cc >= expected + 3 or tiny_cc >= 3:
            burr_chars.append(i)
            scores.append(0.35)
        elif n_cc >= expected + 1 and tiny_cc >= 1:
            scores.append(0.55)
        else:
            scores.append(1.0)

        # 连通域着色图
        seg_bin = binary[cy1:cy2, cx1:cx2]
        vis = np.zeros((cy2 - cy1, cx2 - cx1, 3), dtype=np.uint8)
        for lbl in range(1, total_labels):
            mask = (seg_labels == lbl)
            if np.sum(mask) >= 2:
                color = np.random.randint(80, 255, 3, dtype=np.uint8)
                vis[mask] = color
        if np.count_nonzero(seg_bin) > 5:
            cc_images.append(_np_to_b64(
                cv2.cvtColor(vis.astype(np.uint8), cv2.COLOR_RGB2BGR)))

    if not scores:
        return empty

    score = round(min(scores), 2)
    detail = (f'{len(burr_chars)}个字符连通域异常(疑似毛刺)'
              if burr_chars else '连通域正常')

    return {'score': score, 'detail': detail,
            'burr_chars': burr_chars, 'cc_images': cc_images}
