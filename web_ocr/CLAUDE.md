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
                      ├── ocr_engine.py (PaddleOCR 单例, return_word_box=True)
                      ├── quality.py     (现有: blur/broken/incomplete + 缺陷标注图)
                      ├── char_locator.py    (Phase 1: 逐词框提取 + 可视化)
                      ├── template_matcher.py(Phase 2: 模板渲染 + 像素差分)
                      ├── burr_detector.py   (Phase 3: 连通域毛刺验证)
                      └── config.py          (所有阈值集中管理)
```

**模块化设计原则**：新增检测维度时创建独立 `.py` 文件，在 `app.py` 中 `import` 叠加新 `quality` 字段，不改现有 `quality.py` 逻辑。

## 数据流

`POST /detect` 流程：
1. 图片解码 → 2. PaddleOCR `predict()` (返回 `rec_boxes/polys/texts/scores` + `text_word_boxes`) → 3. 过滤 `rec_score_min` → 4. 逐结果调用质量分析 → 5. 返回 JSON (含 `results`, `quality_visuals`, `annotated`, `char_boxes_image`)

每个 `result['quality']` 包含 5 个维度 `{blur, broken, incomplete, template, burr}` 及对应的 `_pass` 布尔字段。

## PaddleOCR 关键配置

- **必须关闭** `use_doc_unwarping=False` — 浅底金属蚀刻图会被 UVDoc 误判为扭曲文档，破坏字符形状（这是历史浅底图文字截断的根因）
- **必须关闭** `use_doc_orientation_classify=False` — 产品标签方向固定，自动旋转会误判 180°
- **必须设置** `text_rec_score_thresh=0.0` — 设为 0 让所有字符通过引擎层过滤，由应用层 `REC_SCORE_MIN` 统一判断
- **必须启用** `return_word_box=True` — 返回 `text_word_boxes` 逐词框坐标，供 Phase 2/3 模块使用

## 质量维度说明

| 维度 | 来源 | 算法 | 默认阈值 |
|------|------|------|---------|
| blur | quality.py | Laplacian 方差 / 500 | 0.40 |
| broken | quality.py | 列投影逐字符段密度扫描 (MAD 6×) | 0.55 |
| incomplete | quality.py | 填充率 + 连通域聚类 | 0.40 |
| template | template_matcher.py | NotoSansCJK 字体渲染 → 像素差分 (excess/missing) | 0.50 |
| burr | burr_detector.py | 逐字符连通域数 vs 预期 CC 数 | 0.45 |

`gen_quality_visuals()` 生成 5 张过程图 (crop/laplacian/binary/components/defect_marked)。缺陷标注图为英文标签 (cv2 不支持中文)。

## 参数持久化

- 前端 `localStorage` + 后端 `runtime_params.json` 双重持久化
- 服务重启从 JSON 文件恢复，不存在时用 `config.py` 默认值
- `_load_params()` / `_save_params()` 在 `app.py` 中

## 常见陷阱

- `cv2.putText` 不支持中文 → 缺陷标注用英文 (BLUR/BROKEN/INCOMPLETE)，中文描述在 HTML 卡片中显示
- numpy 类型 (int64, bool_) 不能直接 JSON 序列化 → 用 `int()`, `bool()`, `float()` 转换
- `word_boxes` 是全局图像坐标 → 传入 ROI 裁剪函数前需减去 `(box['x'], box['y'])` 偏移
- DejaVu Sans 无 CJK 覆盖 → template_matcher 使用 `/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc`

## 测试图片

位于 `/home/mu/Documents/xwechat_files/wxid_t9vgowex3kie22_2bf6/temp/RWTemp/2026-06/ca4d6d94a663cc4c95619c34fb153ab5/`

| 文件 | 特征 |
|------|------|
| `68c67b1...png` | 深底图 (756×283), 6 条文字全检出 |
| `265f995...png` | 浅底图 (755×285), 检出 4 条 (缺 SDPPI/©RA) |
| `a2b9f03...png` | 深底图 (1400+px), 19 条文字, M 处有毛刺缺陷 |

## 已知局限

- 浅底图 DB 检测器只能检出 4/6 条文字（小文字 SDPPI/©RA 对比度太低）
- 模板差分对中文字符有字体匹配偏差（NotoSansCJK ≠ 产品实际激光打标字体），含中文文本可能有假阳性
- 断字/不全/模板各阈值未经验标定，需积累标注样本
