#!/usr/bin/env python3
"""
ROS2 机械臂工业视觉分析文档 — 导出脚本
============================================
将 ROS2_机械臂_工业视觉_全面分析.md 导出为:
  - DOCX (Word 格式，微软雅黑字体)
  - HTML (网页格式，含完整 CSS 样式)
  - PDF  (打印格式，A4 纸张，微软雅黑字体)

用法:
    python3 export_docs.py                    # 导出全部三种格式
    python3 export_docs.py --docx             # 仅导出 DOCX
    python3 export_docs.py --pdf              # 仅导出 PDF
    python3 export_docs.py --html             # 仅导出 HTML

依赖安装 (首次使用需要):
    pip3 install --user pypandoc_binary weasyprint python-docx lxml

注意:
    - weasyprint 需要系统安装部分 C 库，如安装失败请执行:
      sudo apt install -y libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf2.0-0
    - 微软雅黑字体需系统已安装，Linux 下可用文泉驿微米黑替代
"""

import os
import sys
import argparse
import subprocess

# === 配置 ===
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
MD_FILE = os.path.join(PROJECT_DIR, "ROS2_机械臂_工业视觉_全面分析.md")
DOCX_FILE = os.path.join(PROJECT_DIR, "ROS2_机械臂_工业视觉_全面分析.docx")
HTML_FILE = os.path.join(PROJECT_DIR, "ROS2_机械臂_工业视觉_全面分析.html")
PDF_FILE = os.path.join(PROJECT_DIR, "ROS2_机械臂_工业视觉_全面分析.pdf")

# 字体配置（可按需修改）
FONT_FAMILY = "Microsoft YaHei, 微软雅黑, Noto Sans CJK SC, WenQuanYi Micro Hei, SimHei, sans-serif"
FONT_MONO = "Cascadia Code, Fira Code, Consolas, Noto Sans Mono CJK SC, monospace"

# === HTML CSS 样式 ===
CSS_STYLE = f"""
  @page {{
    size: A4;
    margin: 12mm 10mm;
    @top-center {{
      content: "ROS2 工业机械臂 + 机器视觉 — 全面分析";
      font-family: "{FONT_FAMILY}";
      font-size: 8pt;
      color: #888;
    }}
    @bottom-center {{
      content: "第 " counter(page) " 页";
      font-family: "{FONT_FAMILY}";
      font-size: 8pt;
      color: #888;
    }}
  }}
  @page :first {{
    @top-center {{ content: none; }}
  }}

  body {{
    font-family: "{FONT_FAMILY}";
    font-size: 9.5pt;
    line-height: 1.65;
    color: #2c2c2c;
  }}

  h1 {{
    font-family: "{FONT_FAMILY}";
    font-size: 17pt;
    font-weight: 700;
    color: #1a1a2e;
    border-bottom: 2.5px solid #1a73e8;
    padding-bottom: 6px;
    margin-top: 22px;
    margin-bottom: 10px;
  }}
  h2 {{
    font-family: "{FONT_FAMILY}";
    font-size: 13pt;
    font-weight: 700;
    color: #16213e;
    border-bottom: 1px solid #e0e0e0;
    padding-bottom: 4px;
    margin-top: 18px;
    margin-bottom: 8px;
  }}
  h3 {{
    font-family: "{FONT_FAMILY}";
    font-size: 11pt;
    font-weight: 600;
    color: #0f3460;
    margin-top: 14px;
    margin-bottom: 6px;
  }}
  h4, h5, h6 {{
    font-family: "{FONT_FAMILY}";
  }}

  p, li, th, td, blockquote {{
    font-family: "{FONT_FAMILY}";
  }}

  table {{
    border-collapse: collapse;
    width: 100%;
    margin: 8px 0;
    font-size: 8pt;
    font-family: "{FONT_FAMILY}";
    page-break-inside: avoid;
  }}
  th {{
    background: #1a73e8;
    color: #ffffff;
    padding: 6px 8px;
    text-align: left;
    font-family: "{FONT_FAMILY}";
    font-weight: 600;
  }}
  td {{
    border: 1px solid #ddd;
    padding: 4px 8px;
    font-family: "{FONT_FAMILY}";
  }}
  tr:nth-child(even) {{ background: #f5f7fa; }}

  code {{
    font-family: "{FONT_MONO}";
    background: #f0f0f0;
    padding: 1px 5px;
    border-radius: 3px;
    font-size: 8pt;
    color: #c7254e;
  }}
  pre {{
    background: #282c34;
    color: #abb2bf;
    padding: 10px 14px;
    border-radius: 6px;
    overflow-x: auto;
    font-size: 7.5pt;
    line-height: 1.5;
    page-break-inside: avoid;
  }}
  pre code {{
    background: none;
    color: inherit;
    padding: 0;
    font-size: inherit;
  }}

  blockquote {{
    border-left: 3px solid #1a73e8;
    background: #e8f0fe;
    padding: 6px 14px;
    color: #333;
    margin: 10px 0;
    border-radius: 0 4px 4px 0;
  }}
  blockquote p {{ font-family: "{FONT_FAMILY}"; }}

  a {{
    color: #1a73e8;
    font-family: "{FONT_FAMILY}";
    text-decoration: none;
  }}

  hr {{ border: 0; border-top: 1px solid #e0e0e0; margin: 16px 0; }}

  strong {{
    font-family: "{FONT_FAMILY}";
    font-weight: 700;
    color: #1a1a2e;
  }}

  h1 {{ page-break-before: always; }}
  h1:first-of-type {{ page-break-before: avoid; }}

  nav#TOC {{
    background: #f8f9fa;
    border: 1px solid #e0e0e0;
    border-radius: 6px;
    padding: 12px 16px;
    margin-bottom: 20px;
  }}
  nav#TOC ul {{ list-style: none; padding-left: 12px; }}
  nav#TOC a {{
    font-family: "{FONT_FAMILY}";
    font-size: 9pt;
  }}

  /* 图片适配 A4 打印宽度 */
  img {{
    max-width: 100%;
    height: auto;
    display: block;
    margin: 10px auto;
    page-break-inside: avoid;
  }}
"""


def check_dependencies():
    """检查必要的 Python 包是否已安装"""
    required = {
        'pypandoc': 'pypandoc_binary',
        'weasyprint': 'weasyprint',
        'docx': 'python-docx',
    }
    missing = []
    for import_name, pip_name in required.items():
        try:
            __import__(import_name)
        except ImportError:
            missing.append(pip_name)

    if missing:
        print(f"缺少依赖包: {' '.join(missing)}")
        print(f"请执行: pip3 install --user {' '.join(missing)}")
        return False
    return True


def render_mermaid_diagrams():
    """渲染 diagrams/ 目录下的 .mmd 文件为 PNG（适配 A4 宽度 680px）"""
    import subprocess, glob
    mmd_files = glob.glob(os.path.join(PROJECT_DIR, 'diagrams', '*.mmd'))
    config = os.path.join(PROJECT_DIR, 'diagrams', 'mermaid-config.json')
    if not mmd_files:
        return
    print("🔧 检查 Mermaid 图表...")
    for mmd in mmd_files:
        png = mmd.replace('.mmd', '.png')
        if not os.path.exists(png) or os.path.getmtime(mmd) > os.path.getmtime(png):
            subprocess.run(['mmdc', '-i', mmd, '-o', png,
                          '-c', config, '-w', '680',
                          '-b', 'white', '-s', '2', '--pdfFit'],
                         capture_output=True)
            print(f"  ✅ {os.path.basename(png)}")
    print()

def generate_html():
    """生成 HTML 文件（含完整 CSS 样式和 SVG 图表）"""
    import pypandoc

    print("📄 正在生成 HTML（含 Mermaid SVG 图表）...")
    html_body = pypandoc.convert_file(
        MD_FILE, 'html5',
        extra_args=[
            '--toc', '--toc-depth=2',
            '--standalone',
            '--resource-path', PROJECT_DIR,  # 让 pandoc 找到 diagrams/ 目录
            '--metadata', 'title:ROS2 工业机械臂+机器视觉 全面分析'
        ]
    )

    full_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>ROS2 工业机械臂+机器视觉 全面分析</title>
<style>{CSS_STYLE}</style>
</head>
<body>
{html_body}
</body>
</html>"""

    with open(HTML_FILE, 'w', encoding='utf-8') as f:
        f.write(full_html)
    print(f"  ✅ HTML: {HTML_FILE}")


def generate_pdf():
    """从 HTML 生成 PDF"""
    from weasyprint import HTML as WHTML

    # 如果 HTML 不是最新的，先生成
    if not os.path.exists(HTML_FILE):
        generate_html()

    print("📕 正在生成 PDF（大文档约需 30-60 秒）...")
    WHTML(HTML_FILE).write_pdf(PDF_FILE)
    print(f"  ✅ PDF: {PDF_FILE}")


def generate_docx():
    """生成 DOCX 并设置字体为微软雅黑"""
    import pypandoc
    from docx import Document
    from docx.shared import Pt
    from docx.oxml.ns import qn
    from lxml import etree

    print("📘 正在生成 DOCX（含 Mermaid SVG 图表）...")
    pypandoc.convert_file(
        MD_FILE, 'docx', outputfile=DOCX_FILE,
        extra_args=[
            '--toc', '--toc-depth=2',
            '--resource-path', PROJECT_DIR,  # 让 pandoc 找到 diagrams/ 目录
            '--metadata', 'title:ROS2 工业机械臂+机器视觉 全面分析'
        ]
    )

    # 修改字体为微软雅黑
    print("  ↳ 正在设置字体为微软雅黑...")
    doc = Document(DOCX_FILE)

    # 修改 Normal 样式
    style = doc.styles['Normal']
    style.font.name = '微软雅黑'
    style.font.size = Pt(10)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

    # 修改标题样式
    for i in range(1, 7):
        style_name = f'Heading {i}'
        if style_name in [s.name for s in doc.styles]:
            hs = doc.styles[style_name]
            hs.font.name = '微软雅黑'
            hs.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

    # 遍历所有 run 强制设置字体
    def set_run_font(run):
        run.font.name = '微软雅黑'
        rPr = run._element.get_or_add_rPr()
        rFonts = rPr.find(qn('w:rFonts'))
        if rFonts is None:
            rFonts = etree.SubElement(rPr, qn('w:rFonts'))
        rFonts.set(qn('w:eastAsia'), '微软雅黑')

    for para in doc.paragraphs:
        for run in para.runs:
            set_run_font(run)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    for run in para.runs:
                        set_run_font(run)

    doc.save(DOCX_FILE)
    print(f"  ✅ DOCX: {DOCX_FILE}")


def main():
    parser = argparse.ArgumentParser(
        description='ROS2 工业机械臂视觉分析文档导出工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python3 export_docs.py              # 导出全部三种格式
  python3 export_docs.py --docx        # 仅导出 Word
  python3 export_docs.py --pdf --html  # 导出 PDF + HTML
        """
    )
    parser.add_argument('--docx', action='store_true', help='导出 DOCX (Word 格式)')
    parser.add_argument('--pdf', action='store_true', help='导出 PDF (打印格式)')
    parser.add_argument('--html', action='store_true', help='导出 HTML (网页格式)')
    parser.add_argument('--all', action='store_true', help='导出全部三种格式（默认）')

    args = parser.parse_args()

    # 默认导出全部
    if not any([args.docx, args.pdf, args.html, args.all]):
        args.all = True

    if not check_dependencies():
        sys.exit(1)

    if not os.path.exists(MD_FILE):
        print(f"❌ 源文件不存在: {MD_FILE}")
        sys.exit(1)

    print(f"📂 源文件: {MD_FILE}")
    print(f"📂 输出目录: {PROJECT_DIR}")
    print("-" * 50)

    # 自动渲染更新的 Mermaid 图表
    render_mermaid_diagrams()

    if args.all or args.html:
        generate_html()
    if args.all or args.pdf:
        generate_pdf()
    if args.all or args.docx:
        generate_docx()

    print("-" * 50)
    print("🎉 导出完成！")
    print(f"   DOCX ({'✓' if os.path.exists(DOCX_FILE) else '✗'}): {DOCX_FILE}")
    print(f"   PDF  ({'✓' if os.path.exists(PDF_FILE) else '✗'}): {PDF_FILE}")
    print(f"   HTML ({'✓' if os.path.exists(HTML_FILE) else '✗'}): {HTML_FILE}")


if __name__ == '__main__':
    main()
