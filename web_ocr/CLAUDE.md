# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 启动与测试

```bash
cd /home/mu/Desktop/laser_mark_inspection/web_ocr
python3 app.py                                    # 启动服务 (uvicorn reload 自动生效)
# 浏览器打开 http://localhost:5000

curl -s http://localhost:5000/info                # 检查服务状态
curl -s -X POST http://localhost:5000/detect \
  -F "image=@/path/to/image.png" | python3 -m json.tool  # 命令行测试
```

服务默认端口 5000。GPU: RTX 3090, PaddlePaddle 3.3.1, PaddleOCR 3.7.0。

## 架构

```
index.html (前端) → app.py (FastAPI 路由)
                      ├── ocr_engine.py       PaddleOCR 单例 (return_word_box=True)
                      ├── char_locator.py     逐词框提取 + OCR文字对比图 (行级+单字符框)
                      ├── orchestrator.py     检测编排主循环
                      │   ├── preprocessor.py     统一预处理 (binarize_gray + preprocess_roi)
                      │   ├── inspectors/clarity.py  Laplacian 清晰度
                      │   ├── inspectors/stroke.py   6维笔画分析
                      │   ├── inspectors/burr.py     连通域毛刺检测
                      │   ├── char_database.py       字符特征知识库
                      │   └── visualizer.py          过程图生成
                      └── config.py           全局阈值集中管理
```

## 数据流

`POST /detect` 流程：
1. 图片解码 → 2. PaddleOCR `predict()` (返回 `rec_boxes/polys/texts/scores` + `text_word_boxes` + `text_word_region`) → 3. 过滤 `rec_score_min` → 4. `run_inspection()` 逐行 7 维质量分析 → 5. 返回 JSON

每个 `result['quality']` 包含 8 维度及对应的 `_pass` 布尔字段。

## PaddleOCR 关键配置

- `use_doc_unwarping=False` — 浅底图被 UVDoc 误判为扭曲文档
- `use_doc_orientation_classify=False` — 标签方向固定
- `text_rec_score_thresh=0.0` — 引擎层不过滤，由应用层 REC_SCORE_MIN 判断
- `return_word_box=True` — 返回逐词/逐字符坐标

## 关键数据字段位置

| 字段 | 位置 | 说明 |
|------|------|------|
| `rec_polys` / `rec_boxes` | `page.json['res']` | 行级四边形/矩形 |
| `text_word_boxes` / `text_word` | `page.json['res']` | 逐词矩形/文本 |
| `text_word_region` | **`page` 顶层** | 逐字符四边形 ⚠ 不在 page.json['res']! |

## 常见陷阱

- `cv2.putText` 不支持中文 → 缺陷标注用英文
- numpy 类型不能直接 JSON 序列化 → 用 `int()`, `bool()`, `float()` 转换
- `text_word_region` 在 `page` 顶层，不在 `page.json['res']` 里
- `template_roi` 是 3D BGR → `_analyze_coverage`/`_analyze_offset` 内部自动转二值
