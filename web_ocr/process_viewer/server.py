"""
server.py — OCR 识别过程展示服务（独立 FastAPI，端口 5001）
══════════════════════════════════════════════════════════════

不修改 web_ocr 任何现有文件。独立运行，从父目录导入 OCR 引擎。

启动：
  cd /home/mu/Desktop/laser_mark_inspection/web_ocr/process_viewer
  python3 server.py
  浏览器打开 http://localhost:5001
"""

import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
import numpy as np
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ocr_engine import get_ocr
from process_visualizer import generate_process_visuals

app = FastAPI(title="OCR Process Viewer")

_HERE = os.path.dirname(os.path.abspath(__file__))
_static_dir = os.path.join(_HERE, 'static')
if os.path.isdir(_static_dir):
    app.mount("/static", StaticFiles(directory=_static_dir), name="static")


@app.get("/", response_class=HTMLResponse)
def index():
    """返回 OCR 过程展示前端页面"""
    with open(os.path.join(_HERE, "index.html"), encoding="utf-8") as f:
        return f.read()


@app.get("/info")
async def info():
    """设备信息"""
    import paddle
    info = {"paddle_version": paddle.__version__}
    try:
        info["device"] = paddle.device.get_device()
    except Exception:
        info["device"] = "cpu"
    return info


@app.post("/api/process")
def process(image: UploadFile = File(...)):
    """
    OCR 全过程可视化接口。

    上传图片 → PaddleOCR 完整推理 → 7 阶段过程图像 + 文字说明。

    返回结构：
      {
        stages: [
          {
            stage: 0, title: '...', icon: '...',
            image: 'data:image/jpeg;base64,...',
            description: '...',
            technical: { key: value, ... }
          }, ...
        ],
        summary: { text_count, time, size }
      }
    """
    raw = image.file.read()
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return JSONResponse({"error": "无法解析图片"}, status_code=400)

    t0 = time.time()
    ocr = get_ocr()

    try:
        for page in ocr.predict(img):
            stages = generate_process_visuals(page, img, ocr.paddlex_pipeline)
            break
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "error": f"OCR 处理失败: {str(e)}",
            "detail": traceback.format_exc()
        }, status_code=500)

    elapsed = round(time.time() - t0, 2)
    rec_texts = page.get('rec_texts', [])

    return {
        'stages': stages,
        'summary': {
            'text_count': len(rec_texts),
            'texts': rec_texts,
            'time': elapsed,
            'size': [img.shape[1], img.shape[0]],
        },
    }


if __name__ == '__main__':
    import uvicorn
    print("=" * 60)
    print("OCR 识别过程展示服务")
    print("浏览器打开 http://localhost:5001")
    print("=" * 60)
    uvicorn.run("server:app", host='0.0.0.0', port=5001, reload=True)
