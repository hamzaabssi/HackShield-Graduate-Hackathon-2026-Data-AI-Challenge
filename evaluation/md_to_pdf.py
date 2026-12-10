"""Convertit docs/report/main.md → PDF via Edge/Chrome headless."""
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).parent.parent
MD_PATH = ROOT / "docs" / "report" / "main.md"
HTML_PATH = ROOT / "docs" / "report" / "main.html"
PDF_PATH = ROOT / "docs" / "report" / "vericclaim_report.pdf"

CSS = """
<style>
body { font-family: 'Calibri', 'Segoe UI', sans-serif; font-size: 11pt; line-height: 1.5;
       max-width: 900px; margin: 30px auto; padding: 0 20px; color: #222; }
h1 { color: #003366; border-bottom: 3px solid #003366; padding-bottom: 6px; }
h2 { color: #004488; border-bottom: 1px solid #ccc; padding-bottom: 4px; margin-top: 30px; }
h3 { color: #005599; }
table { border-collapse: collapse; margin: 12px 0; width: 100%; font-size: 10pt; }
th { background: #003366; color: white; padding: 6px 10px; text-align: left; }
td { padding: 6px 10px; border-bottom: 1px solid #ddd; }
tr:nth-child(even) td { background: #f6f8fa; }
code { background: #f0f0f0; padding: 2px 6px; border-radius: 3px; font-family: 'Consolas', monospace; }
pre { background: #f4f4f4; padding: 12px; border-radius: 5px; overflow-x: auto; font-size: 9pt; }
blockquote { border-left: 4px solid #003366; padding-left: 12px; color: #555; font-style: italic; }
strong { color: #003366; }
</style>
"""


def find_browser():
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    return None


def main():
    if not MD_PATH.exists():
        sys.exit(f"[ERR] {MD_PATH} introuvable.")

    md_text = MD_PATH.read_text(encoding="utf-8")

    for placeholder in ["{{AUTO_METRICS}}", "[TO_FILL]", "MEMBER_A_FULL_NAME", "YOUR_FULL_NAME"]:
        if placeholder in md_text:
            print(f"[WARN] Placeholder '{placeholder}' trouvé dans main.md — remplace-le avant.")

    html = markdown.markdown(md_text, extensions=["tables", "fenced_code", "toc", "sane_lists"])
    full_html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>VeriClaim Report</title>{CSS}</head>
<body>{html}</body></html>"""
    HTML_PATH.write_text(full_html, encoding="utf-8")
    print(f"[OK] HTML : {HTML_PATH}")

    browser = find_browser()
    if not browser:
        sys.exit("[ERR] Ni Edge ni Chrome trouvé. Utilise l'extension VS Code Markdown PDF.")
    print(f"[OK] Browser : {browser}")

    cmd = [
        browser, "--headless", "--disable-gpu", "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}", HTML_PATH.as_uri(),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

    if result.returncode != 0:
        print(f"[STDERR] {result.stderr}")
        sys.exit(f"[ERR] Browser a échoué avec code {result.returncode}")

    if not PDF_PATH.exists():
        sys.exit("[ERR] PDF non créé. Essaie la Solution 2 (VS Code extension).")

    print(f"[OK] PDF : {PDF_PATH} ({PDF_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()