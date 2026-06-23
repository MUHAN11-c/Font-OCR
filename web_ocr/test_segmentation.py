"""
test_segmentation.py — 字符分割三方案对比测试

用法:
    cd web_ocr
    python3 test_segmentation.py [image_path]

输出:
    outputs/seg_test/
      ├── line1_comparison.jpg    # 三方法并排对比
      ├── line1_A_射线搜索.jpg
      ├── line1_B_宽度正则化.jpg
      └── line1_C_动态规划.jpg
"""

import sys
import os
import cv2
import numpy as np
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ocr_engine import get_ocr
from char_segmentation import (
    method_a_cc_ray,
    method_b_width_regularized,
    method_c_dp_global,
    draw_comparison,
)
from char_locator import extract_chars_ctc_watershed


def draw_single_method(line_gray, seeds, boundaries, title):
    """绘制单方法的字符框标注图"""
    h, w = line_gray.shape
    total_h = h + 80
    canvas = np.ones((total_h, w, 3), dtype=np.uint8) * 255
    canvas[0:h, 0:w] = cv2.cvtColor(line_gray, cv2.COLOR_GRAY2BGR)

    for ci, (left, right) in enumerate(boundaries):
        x1, x2 = max(0, int(left)), min(w, int(right))
        cv2.rectangle(canvas, (x1, h + 10), (x2, h + 70), (50, 140, 50), 2)
        if x2 - x1 > 6 and ci < len(seeds):
            tx = x1 + max(1, (x2 - x1) // 2 - 3)
            cv2.putText(canvas, seeds[ci][1], (tx, h + 45),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
    cv2.putText(canvas, title, (5, h + 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    return canvas


def main():
    if len(sys.argv) > 1:
        img_path = sys.argv[1]
    else:
        candidates = [
            '/home/mu/Desktop/laser_mark_inspection/images/68c67b183f1c6bc8660a79cc9a08839e.png',
            '/home/mu/Desktop/laser_mark_inspection/images/46945c5141dbd9676f6b071992e98a6c.png',
        ]
        img_path = next((c for c in candidates if os.path.exists(c)), None)
        if img_path is None:
            print("未找到测试图片，请指定路径")
            sys.exit(1)

    print(f"测试图片: {img_path}")

    out_dir = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'seg_test')
    os.makedirs(out_dir, exist_ok=True)

    img = cv2.imread(img_path)
    if img is None:
        print(f"无法读取: {img_path}")
        sys.exit(1)
    print(f"尺寸: {img.shape[1]}x{img.shape[0]}")

    print("初始化 PaddleOCR...")
    ocr = get_ocr()

    print("OCR 检测...")
    t0 = time.time()
    for page in ocr.predict(img):
        data = page.json['res']
        boxes = data.get('rec_boxes', [])
        polys = data.get('rec_polys', [])
        texts = data.get('rec_texts', [])
        pre_img = page['doc_preprocessor_res']['output_img']
        break
    print(f"OCR 完成 ({time.time() - t0:.1f}s), {len(boxes)} 行")

    rec_model = ocr.paddlex_pipeline.text_rec_model

    for line_idx, (box, text) in enumerate(zip(boxes, texts)):
        x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
        line_img = pre_img[y1:y2, x1:x2]
        line_gray = cv2.cvtColor(line_img, cv2.COLOR_BGR2GRAY)
        line_h, line_w = line_gray.shape
        print(f"\n── 第 {line_idx + 1} 行: '{text}' ({line_w}x{line_h}) ──")

        # CTC 种子
        seeds = []
        try:
            rec_r = list(rec_model([line_img], return_word_box=True))
            if rec_r:
                _, word_info = rec_r[0]["rec_text"]
                col_num, wl, wcl, sl = word_info
                if col_num > 0:
                    cell = line_w / col_num
                    for word, wc, st in zip(wl, wcl, sl):
                        for ch, col in zip(word, wc):
                            cx = int((col + 0.5) * cell)
                            seeds.append((cx, ch))
        except Exception as e:
            print(f"  CTC 失败: {e}")
            continue

        if len(seeds) < 2:
            print(f"  字符数不足 ({len(seeds)}), 跳过")
            continue

        print(f"  种子: {len(seeds)} 个 → {''.join(s[1] for s in seeds)}")

        # ── 运行四种方案 ──
        results = {}

        # 原始方法
        t1 = time.time()
        try:
            orig_chars = extract_chars_ctc_watershed(page, pre_img, ocr.paddlex_pipeline,
                                                      rec_polys=polys)
            orig_line = [(c[0] - x1, c[2] - x1) for c in orig_chars
                         if abs(c[1] - y1) < 8]
            if orig_line:
                results['原始方法'] = orig_line
                print(f"  原始方法: {len(orig_line)} 字符, {time.time() - t1:.3f}s")
        except Exception as e:
            print(f"  原始方法 ERROR: {e}")

        # 方案 A
        t1 = time.time()
        try:
            results['A_射线搜索'] = method_a_cc_ray(line_gray, seeds, line_h, line_w)
            print(f"  方案A: {time.time() - t1:.3f}s")
        except Exception as e:
            print(f"  方案A ERROR: {e}")

        # 方案 B
        t1 = time.time()
        try:
            results['B_宽度正则化'] = method_b_width_regularized(line_gray, seeds, line_h, line_w)
            print(f"  方案B: {time.time() - t1:.3f}s")
        except Exception as e:
            print(f"  方案B ERROR: {e}")

        # 方案 C
        t1 = time.time()
        try:
            results['C_动态规划'] = method_c_dp_global(line_gray, seeds, line_h, line_w)
            print(f"  方案C: {time.time() - t1:.3f}s")
        except Exception as e:
            print(f"  方案C ERROR: {e}")

        # ── 生成对比图 ──
        valid = [(k, v) for k, v in results.items() if isinstance(v, list)]
        if valid:
            canvas = draw_comparison(line_gray, seeds, dict(valid), line_idx)
            if canvas is not None:
                p = os.path.join(out_dir, f'line{line_idx + 1}_comparison.jpg')
                cv2.imwrite(p, canvas)
                print(f"  对比图 → {p}")

            for name, bounds in valid:
                single = draw_single_method(line_gray, seeds, bounds, name)
                p = os.path.join(out_dir, f'line{line_idx + 1}_{name}.jpg')
                cv2.imwrite(p, single)

        # ── 宽度统计 ──
        print(f"  {'方法':<16} {'宽度(最小/中位/最大)':<25} {'标准差':<8}")
        for name, bounds in valid:
            widths = [r - l for l, r in bounds]
            if widths:
                print(f"  {name:<16} {min(widths):>3}/{np.median(widths):>5.1f}/{max(widths):>3}"
                      f"     {np.std(widths):>6.1f}")

    print(f"\n✅ 全部结果: {out_dir}")


if __name__ == '__main__':
    main()
