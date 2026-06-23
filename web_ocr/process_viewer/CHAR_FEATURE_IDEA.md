# 基于 OCR 识别模型特征向量的字符笔画检测方案

## 问题

传统模板匹配（二值图对比）对字体风格、大小、粗细敏感。实际生产中字体渲染和相机拍摄的图像不可能完全一致，误报率高。

## 思路

利用 PaddleOCR SVTR 识别模型的**中间特征向量**作为字的"特征签名"。该特征具有**字体不变性**——同一字符的不同字体、不同大小、不同粗细，特征向量高度相似。

## 原理

OCR 模型训练目标是：同一字符（不论字体）→ 相似的 CNN 高层特征 → 分类为同一类。

```
"中" 宋体 ──┐
"中" 黑体 ──┼──→ SVTR ──→ 相似的特征向量 (18710维)
"中" 楷体 ──┘

"申" 宋体 ──→ SVTR ──→ 不同的特征向量
```

笔画残缺 → 特征向量偏离正常分布 → 与参考向量相似度低。

## 特征提取流程

```
输入图像
  → PaddleOCR 检测 (DB网络) → 文字行坐标
  → 逐行裁剪 → SVTR 识别网络 runner()
  → 获取 CTC logits (T帧 × 18710类)
  → CTC greedy decode → 每帧 → 输出字符映射
  → 每字符对应帧的 logit 向量平均 → 该字符的特征向量 (18710维)
```

实现：`web_ocr/process_viewer/char_feature.py`

### 核心代码

```python
from char_feature import extract_char_features, cosine_similarity

# 参考图像（理想字体渲染）
ref = extract_char_features("reference.png")

# 待检测图像
actual = extract_char_features("capture.png")

# 逐字对比
for a in actual['features']:
    ref_vec = find_matching(ref, a['char'])
    sim = cosine_similarity(a['vector'], ref_vec)
    if sim < 0.85:
        print(f"'{a['char']}' 笔画异常 (sim={sim:.3f})")
```

## 实测验证

同一图像提取 95 个字符特征：

| 对比类型 | 余弦相似度 | 说明 |
|---------|-----------|------|
| 同字 vs 自己 | 1.000 | 完全相同 |
| 'o' vs 'd' | 0.633 | 两个圆形小写字母，较相似 |
| 'M' vs 'o' | 0.501 | 大小写不同，差异大 |
| 'M' vs 'd' | 0.634 | 不同字但结构部分相似 |

## 优势

1. **字体不变性** — 宋体/黑体/楷体不影响特征向量
2. **大小不变性** — Resize 预处理统一到 48px 高
3. **鲁棒性** — 基于深度语义特征，不是像素级对比
4. **复用已有模型** — 不需要额外训练，直接使用 PaddleOCR 识别模型
5. **18710 维** — 每维对应一个字符类的匹配度，信息量远超二值图

## 局限

1. 静态模型无法提取 CNN 中间层特征，只能用 logits 作为代理
2. 需要受控环境拍摄参考图像（与待检测图像光照、角度一致）
3. 相似度阈值需根据实际场景标定

## 文件位置

- `web_ocr/process_viewer/char_feature.py` — 特征提取模块
- `web_ocr/process_viewer/process_visualizer.py` — OCR 内部过程可视化
- `web_ocr/process_viewer/server.py` — 独立服务 (端口 5001)
