"""
char_locator.py — 字符级定位模块
从 PaddleOCR return_word_box=True 结果中提取逐字符/词框坐标，
并生成可视化标注图（显示 OCR 识别的文字映射到图像位置）。

调用者：app.py → get_word_boxes(), draw_char_boxes()
"""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import io, base64


def get_word_boxes(page_result: dict) -> tuple:
    """
    从 PaddleOCR page.json['res'] 提取逐词框坐标和词文本

    return_word_box=True 时，PaddleOCR 返回:
      - text_word: list[list[str]]   每个文本行的词/字符列表
      - text_word_boxes: list[list[list[int]]]  对应的 [[x1,y1,x2,y2], ...]

    返回:
        (word_boxes, text_word) 或 (None, None)
        word_boxes: list[list[list[int]]]
        text_word: list[list[str]]
    """
    words = page_result.get('text_word')
    boxes = page_result.get('text_word_boxes')
    if not words or not boxes:
        return None, None
    if len(words) != len(boxes):
        return None, None
    return boxes, words


def _pil_to_b64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=90)
    return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}"


def draw_char_boxes(img: np.ndarray, word_boxes: list, words: list) -> str:
    """
    在图像上绘制逐词框 + OCR 识别文字，直观显示映射效果

    参数:
        img: BGR 图像 (H, W, 3)
        word_boxes: list[list[list[int]]]  每个文本行的 [[x1,y1,x2,y2], ...]
        words: list[list[str]]  每个文本行的词/字符列表（PaddleOCR text_word）

    返回:
        base64 JPEG 标注图
    """
    h, w = img.shape[:2]
    image_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(image_rgb)
    draw = ImageDraw.Draw(pil_img)

    # 加载 CJK 字体（支持中文标注）
    try:
        font = ImageFont.truetype(
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            max(8, h // 45))
    except Exception:
        try:
            font = ImageFont.truetype(
                '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                max(10, h // 40))
        except Exception:
            font = ImageFont.load_default()

    colors = [
        (255, 50, 50), (50, 180, 50), (50, 120, 255),
        (200, 150, 0), (180, 50, 180), (0, 180, 180),
        (200, 100, 50), (100, 50, 200), (50, 200, 100),
        (200, 200, 50), (150, 100, 100), (100, 150, 100),
    ]

    for line_idx, (boxes, line_words) in enumerate(zip(word_boxes, words)):
        color = colors[line_idx % len(colors)]
        for wi, box in enumerate(boxes):
            x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
            # 画边框
            draw.rectangle([(x1, y1), (x2, y2)], outline=color, width=2)
            # 标注 OCR 识别文字（参与模板对比的文字）
            word = line_words[wi] if wi < len(line_words) else ''
            if word and word.strip():
                tx = x1
                ty = y2 + 1  # 框下方
                # 半透明背景标签
                tw = draw.textlength(word, font=font)
                draw.rectangle([(tx, ty), (tx + tw + 4, ty + 14)],
                               fill=(*color, 200) if len(color) == 3 else color)
                draw.text((tx + 2, ty), word, fill=(255, 255, 255), font=font)

        # 行号标注
        if boxes:
            first = boxes[0]
            draw.text((int(first[0]), int(first[1]) - 16),
                       f'L{line_idx+1}', fill=color, font=font)

    return _pil_to_b64(pil_img)
