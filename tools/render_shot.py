#!/usr/bin/env python3
"""
Рендер фрагмента терминального транскрипта в тёмное окно и PNG (Playwright + chromium).
Использование:
  render_shot.py <title> <cmd_line> <in.txt> <start> <end> <out.html> <out.png> [width] [badge]
start/end — номера строк (1-based, end включительно; 0 = до конца файла)
"""
import sys, html, re, os
from playwright.sync_api import sync_playwright

title, cmd_line, inp, s, e, out_html, out_png = sys.argv[1:8]
width = int(sys.argv[8]) if len(sys.argv) > 8 else 1500
badge = sys.argv[9] if len(sys.argv) > 9 else ""

s = int(s); e = int(e) if int(e) > 0 else 10 ** 9
raw = open(inp, encoding="utf-8").read().split("\n")[s - 1:e]

def hl(ln):
    e = html.escape(ln)
    if re.match(r"^[=\-]{40,}$", ln):
        return f'<span class="d">{e}</span>'
    if ln.startswith("❓ ВОПРОС:"):
        return f'<span class="y b">{e}</span>'
    if ln.startswith("💡 ОТВЕТ:") or ln.startswith("💾 Ответ из кеша:"):
        return f'<span class="b">{e}</span>'
    if ln.startswith("🔍 Поиск"):
        return f'<span class="c b">{e}</span>'
    if ln.startswith("📚 Найдено") or ln.startswith("📊"):
        return f'<span class="y b">{e}</span>'
    if re.match(r"^\s+\d+\. \[", ln):
        return f'<span class="c">{e}</span>'
    if ln.startswith("✓ Найден ответ в кеше") or ln.startswith("✓ Загружен кеш") or ln.startswith("✓ Ответ сохранен") or ln.startswith("✓ Добавлено") or ln.startswith("✓ ChromaDB") or ln.startswith("✓ RAG-ассистент"):
        return f'<span class="g b">{e}</span>'
    if ln.startswith("✗"):
        return f'<span class="y">{e}</span>'
    if ln.startswith("🤖 Генерация"):
        return f'<span class="c">{e}</span>'
    if ln.startswith("✅") or ln.startswith("ВЫБОР РЕЖИМА") or ln.startswith("💬"):
        return f'<span class="g b">{e}</span>'
    if ln.startswith("[Шаг"):
        return f'<span class="d">{e}</span>'
    return e

parts = [f'<span class="c">ubuntu@sandbox:~/proj$</span> <span class="g">{html.escape(cmd_line)}</span>']
parts += [hl(ln) for ln in raw]
body = "\n".join(parts)
badge_html = f'<span class="badge">{html.escape(badge)}</span>' if badge else ""

doc = f"""<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><style>
body{{margin:0;background:#e9edf2;font-family:'DejaVu Sans Mono','Liberation Mono',monospace}}
.win{{margin:24px;background:#0c1117;border-radius:12px;box-shadow:0 12px 40px rgba(0,0,0,.35);overflow:hidden;display:inline-block;min-width:{width}px}}
.bar{{background:#1b2430;padding:12px 16px;display:flex;align-items:center;gap:8px;color:#9aa7b8;font-size:15px}}
.dot{{width:14px;height:14px;border-radius:50%}}
.badge{{margin-left:auto;background:#22303f;color:#7ee787;padding:4px 12px;border-radius:14px;font-size:14px}}
pre{{margin:0;padding:20px 24px;color:#d6deeb;font-size:15px;line-height:1.45;white-space:pre-wrap;word-break:break-word}}
.g{{color:#7ee787}}.y{{color:#f2cc60}}.c{{color:#79c0ff}}.b{{color:#ffffff;font-weight:bold}}.d{{color:#4b5a6b}}.k{{color:#7ee787}}
</style></head><body><div class="win">
<div class="bar"><span class="dot" style="background:#ff5f57"></span><span class="dot" style="background:#febc2e"></span><span class="dot" style="background:#28c840"></span>&nbsp;&nbsp;{html.escape(title)}{badge_html}</div>
<pre>{body}</pre></div></body></html>"""
open(out_html, "w", encoding="utf-8").write(doc)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": width + 60, "height": 400})
    pg.goto("file://" + os.path.abspath(out_html))
    pg.wait_for_timeout(400)
    pg.locator(".win").screenshot(path=out_png)
    b.close()
print("saved", out_png)
