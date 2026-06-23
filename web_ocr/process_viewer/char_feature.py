"""
char_feature.py — 基于 OCR 识别模型的字特征提取
══════════════════════════════════════════════════════════

原理:
  OCR 识别模型对同一字符的不同字体输出相似的特征向量
  特征向量 = 每字符对应帧的平均 logit (18710维)
  笔画残缺 → 特征向量偏离正常分布 → 低相似度检测

用法:
  features = extract_char_features(img_path)
  # features[字符] = {'vector': np.array(18710,), 'confidence': float, 'frames': int}
  
  sim = cosine_similarity(features['M']['vector'], reference['M'])
  # sim < 阈值 → 笔画异常
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2, numpy as np
from ocr_engine import get_ocr


def extract_char_features(image_path_or_array):
    """
    提取图像中每个字符的 OCR 特征向量。

    参数: 图像路径 (str) 或 BGR numpy 数组
    返回: {
        'features': [
            {'char': 'M', 'line': 0, 'pos': 0, 'vector': (18710,) float,
             'confidence': 0.95, 'frames': 3, 'line_text': 'Model ...'},
            ...
        ],
        'texts': ['Model No....', ...],
        'image_size': (w, h)
    }
    """
    ocr = get_ocr()
    rm = ocr.paddlex_pipeline.text_rec_model

    if isinstance(image_path_or_array, str):
        img = cv2.imread(image_path_or_array)
    else:
        img = image_path_or_array

    result = {'features': [], 'texts': [], 'image_size': (img.shape[1], img.shape[0])}

    for page in ocr.predict(img):
        pre = page.get('doc_preprocessor_res', {}).get('output_img')
        if pre is None: pre = img

        rb = page['rec_boxes']
        rt = page['rec_texts']
        rs = page['rec_scores']
        result['texts'] = list(rt)
        if hasattr(rb, 'tolist'): rb = rb.tolist()

        for line_idx, (box, text, score) in enumerate(zip(rb, rt, rs)):
            x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
            crop = pre[y1:y2, x1:x2]
            if crop.size == 0 or crop.shape[1] < 4:
                continue

            # 运行识别模型获取 logits
            batch = list(rm.batch_sampler([crop]))[0]
            raw = rm.pre_tfs['Read'](imgs=batch.instances)
            normed = rm.pre_tfs['ReisizeNorm'](imgs=raw)
            batch_x = rm.pre_tfs['ToBatch'](imgs=list(normed))
            raw_out = rm.runner(x=batch_x)

            logits = raw_out[0]
            if hasattr(logits, 'numpy'): logits = logits.numpy()
            if logits.ndim == 4: logits = logits[0, 0]
            elif logits.ndim == 3: logits = logits[0]

            # Softmax
            probs = np.exp(logits - logits.max(axis=-1, keepdims=True))
            probs /= probs.sum(axis=-1, keepdims=True)
            ti = probs.argmax(axis=-1)
            tp = probs.max(axis=-1)

            # CTC 逐帧 → 输出字符映射
            frame_to_char = []
            prev = -1
            out_pos = 0
            for fi, idx in enumerate(ti):
                if idx != prev and idx != 0:
                    ch = text[out_pos] if out_pos < len(text) else '?'
                    frame_to_char.append({'start': fi, 'idx': idx, 'pos': out_pos, 'char': ch})
                    out_pos += 1
                prev = idx

            if not frame_to_char:
                continue

            # 为每个字符计算特征向量
            for j, fci in enumerate(frame_to_char):
                start_f = fci['start']
                end_f = frame_to_char[j + 1]['start'] if j + 1 < len(frame_to_char) else logits.shape[0]
                char_logits = logits[start_f:end_f]  # 该字符对应帧
                feature_vec = char_logits.mean(axis=0)  # 平均 → 特征向量
                char_conf = tp[start_f:end_f].mean()

                result['features'].append({
                    'char': fci['char'],
                    'line': line_idx,
                    'pos': fci['pos'],
                    'vector': feature_vec.astype(np.float32),
                    'confidence': float(char_conf),
                    'frames': end_f - start_f,
                    'class_idx': int(fci['idx']),
                    'line_text': text,
                })

        break  # 只处理第一页

    return result


def cosine_similarity(vec_a, vec_b):
    """两个特征向量的余弦相似度。值域 [-1, 1]，越接近 1 越相似。"""
    return np.dot(vec_a, vec_b) / (np.linalg.norm(vec_a) * np.linalg.norm(vec_b) + 1e-8)


def compare_to_reference(features, reference_features, threshold=0.85):
    """
    将提取的特征与参考特征逐字对比。

    参数:
        features: extract_char_features() 的输出
        reference_features: 同字理想图像的 extract_char_features() 输出
        threshold: 余弦相似度阈值，低于此值标记为异常

    返回:
        [{'char': 'M', 'similarity': 0.95, 'pass': True, 'confidence': 0.98}, ...]
    """
    results = []
    ref_by_char = {}
    for f in reference_features['features']:
        ref_by_char.setdefault(f['char'], []).append(f['vector'])

    for f in features['features']:
        ch = f['char']
        refs = ref_by_char.get(ch, [])
        if refs:
            sims = [cosine_similarity(f['vector'], r) for r in refs]
            best_sim = max(sims)
        else:
            best_sim = 1.0

        results.append({
            'char': ch,
            'line': f['line'],
            'pos': f['pos'],
            'similarity': round(best_sim, 4),
            'pass': best_sim >= threshold,
            'confidence': round(f['confidence'], 4),
            'frames': f['frames'],
        })

    return results


if __name__ == '__main__':
    # 测试
    img_path = sys.argv[1] if len(sys.argv) > 1 else '../images/265f995ba95221496236d85a26dd7981.png'
    feats = extract_char_features(img_path)
    print(f"提取了 {len(feats['features'])} 个字符特征")
    for f in feats['features'][:10]:
        print(f"  {f['char']} (行{f['line']}, 位{f['pos']}): "
              f"conf={f['confidence']:.4f}, frames={f['frames']}, "
              f"vec_norm={np.linalg.norm(f['vector']):.2f}")
