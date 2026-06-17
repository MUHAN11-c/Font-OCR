"""
ocr_engine.py — PaddleOCR 引擎封装 + 原版双面板标注图
══════════════════════════════════════════════════════════════

调用者：app.py
  - get_ocr()             → PaddleOCR 单例（全局复用，避免重复加载模型）
  - draw_annotated(...)   → PIL Image  PaddleOCR 原版双面板标注图
  - pil_to_b64(img)       → str        PIL Image → base64 data URL

PaddleOCR 管线（PP-OCRv6）：
  输入图片 → [❌ 文档方向分类] → [❌ 文档矫正 UVDoc] → [✅ 文字检测 DB]
          → [❌ 文字行方向分类] → [✅ 文字识别 CRNN] → 输出

镭雕场景 3 个必须关闭的配置（根因）：
  1. use_doc_orientation_classify=False — 标签方向固定，自动旋转可能误判 180°
  2. use_doc_unwarping=False — 浅底金属蚀刻图被 UVDoc 误判为扭曲文档，破坏字符
  3. use_textline_orientation=False — 标签文字方向固定，无需行方向分类

识别策略：
  TEXT_REC_SCORE_THRESH=0 — 引擎层不做字符级预过滤，由应用层 REC_SCORE_MIN 统一判断
  return_word_box=True — 返回逐词框坐标，供 template_matcher/burr_detector 使用
"""

import base64
import io
import random
import numpy as np
import cv2
from PIL import Image, ImageDraw
from paddleocr import PaddleOCR
from paddlex.inference.pipelines.ocr.result import draw_box_txt_fine
from paddlex.utils.fonts import SIMFANG_FONT

from config import (
    OCR_LANG, OCR_PRECISION,
    TEXT_DET_LIMIT_SIDE_LEN, TEXT_DET_THRESH, TEXT_DET_BOX_THRESH,
    TEXT_DET_UNCLIP_RATIO, TEXT_REC_SCORE_THRESH,
)

_ocr = None


def get_ocr():
    """
    获取 PP-OCRv6 单例（全局复用，避免重复加载模型）

    PaddleOCR 管线流程：
      输入图片 → [文档方向分类] → [文档矫正] → [文字检测 DB] → [文字方向分类] → [文字识别 CRNN] → 输出
      我们关闭了方向分类、文档矫正、文字行方向分类（镭雕字符不需要）

    参数详解：
      lang                     — 语言，'ch' 中英混合 / 'en' 纯英文
      precision                — 推理精度，'fp32' / 'fp16'
      ── 文字检测（DB 网络）──
      text_det_limit_side_len  — 图片边长限制（像素），超限自动等比缩放
      text_det_limit_type      — 限制方式：'max' 限制长边 / 'min' 限制短边
      text_det_thresh          — 文字区域像素置信度阈值，低于此值的像素不计为文字
      text_det_box_thresh      — 候选文字框置信度阈值，低于此值的框丢弃
      text_det_unclip_ratio    — 文字框扩张系数，越大框越向外扩展
      ── 文字识别（CRNN 网络）──
      text_rec_score_thresh    — 字符级识别阈值，CTC 解码时低于此值的字符丢弃
                                 ⚠ 浅底图必须设为 0，否则低对比度字符被丢弃导致整句截断
      ── 预处理开关（镭雕场景全部关闭）──
      use_doc_orientation_classify — 文档方向分类（自动检测 0°/90°/180°/270°）
                                     关闭原因：产品标签方向固定，自动旋转可能误判
      use_doc_unwarping            — 文档矫正（UVDoc 模型，修正弯曲/褶皱/透视）
                                     关闭原因：镭雕字符非文档，矫正会扭曲文字形状
                                     浅底金属蚀刻图被 UVDoc 误判为扭曲文档，反而破坏字符
      use_textline_orientation     — 文字行方向分类（判断文字是否倒置）
                                     关闭原因：标签文字方向固定
      ── 推理加速 ──
      use_tensorrt             — 是否使用 TensorRT 加速（需 NVIDIA TensorRT 环境）
    """
    global _ocr
    if _ocr is None:
        _ocr = PaddleOCR(
            # 模型基础
            lang=OCR_LANG,
            precision=OCR_PRECISION,
            # 文字检测（DB 网络）
            text_det_limit_side_len=TEXT_DET_LIMIT_SIDE_LEN,
            text_det_limit_type='max',
            text_det_thresh=TEXT_DET_THRESH,
            text_det_box_thresh=TEXT_DET_BOX_THRESH,
            text_det_unclip_ratio=TEXT_DET_UNCLIP_RATIO,
            # 文字识别（CRNN 网络）
            text_rec_score_thresh=TEXT_REC_SCORE_THRESH,
            # 预处理：镭雕场景全部关闭
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            # 推理加速
            use_tensorrt=False,
            # 字符级定位（Phase 1）
            return_word_box=True,
        )
    return _ocr


def draw_annotated(img: np.ndarray, polys: list, txts: list) -> Image.Image:
    """PaddleOCR 原版 _to_img() 风格（不做质量着色，纯检测标注）"""
    h, w = img.shape[:2]
    image_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    original = Image.fromarray(image_rgb)
    img_left = Image.fromarray(image_rgb)
    img_right = np.ones((h, w, 3), dtype=np.uint8) * 255
    random.seed(0)
    draw_left = ImageDraw.Draw(img_left)

    for poly, txt in zip(polys, txts):
        try:
            color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
            poly_arr = np.array(poly)
            pts = [(int(x), int(y)) for x, y in poly_arr.tolist()]
            if len(poly_arr) > 4:
                draw_left.polygon(pts, outline=color, width=8, fill=color)
            else:
                draw_left.polygon(pts, fill=color)

            img_right_text = draw_box_txt_fine((w, h), poly_arr, txt, SIMFANG_FONT.path)
            pts_cv = poly_arr.astype(np.int32).reshape((-1, 1, 2))
            cv2.polylines(img_right_text, [pts_cv], True, color, 1)
            img_right = cv2.bitwise_and(img_right, img_right_text)
        except Exception:
            continue

    img_left = Image.blend(original, img_left, 0.5)
    img_show = Image.new("RGB", (w * 2, h), (255, 255, 255))
    img_show.paste(img_left, (0, 0, w, h))
    img_show.paste(Image.fromarray(img_right), (w, 0, w * 2, h))
    return img_show


def pil_to_b64(img: Image.Image) -> str:
    """PIL Image → base64 data URL"""
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=90)
    return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}"
