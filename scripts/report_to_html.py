"""output/*.md 리포트 → 같은 이름의 .html (표 색상: 상향/소신/적정/안정)
사용: python3 scripts/report_to_html.py output/report_student01_20261214.md"""
import html, pathlib, re, sys
import markdown

src = pathlib.Path(sys.argv[1])
md = src.read_text(encoding="utf-8")
title = md.splitlines()[0].lstrip("# ").strip()
# python-markdown은 목록 앞에 빈 줄이 있어야 목록으로 인식한다
lines, prev = [], ""
for ln in md.splitlines():
    is_item = re.match(r"\s*([-*]|\d+\.)\s", ln)
    if is_item and prev.strip() and not re.match(r"\s*([-*]|\d+\.)\s", prev):
        lines.append("")
    lines.append(ln); prev = ln
body = markdown.markdown("\n".join(lines), extensions=["tables", "sane_lists", "nl2br"])
body = re.sub(r"<td>(상향|소신|적정|안정)", lambda m: f'<td class="z z-{m.group(1)}">{m.group(1)}', body)
body = re.sub(r"<td>(<strong>)?(공격형|균형형 \(추천\)|안정형)", lambda m: f'<td class="combo">{m.group(1) or ""}{m.group(2)}', body)
body = body.replace("<code>T1</code>", '<span class="t1" title="탐구 1과목 반영으로 보이는 학과">T1</span>')
body = body.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
body = body.replace('<input disabled="" type="checkbox">', "☐").replace("[ ]", "☐")

CSS = """
:root{--bg:#fafaf8;--fg:#1d1d1f;--mut:#6b6b70;--line:#e4e4e0;--card:#fff;--acc:#2c5ea8;
--up:#c0392b;--up-bg:#fdecea;--so:#b9770e;--so-bg:#fef5e7;--ok:#1e7a46;--ok-bg:#e9f7ef;--sf:#1f5fa8;--sf-bg:#eaf2fb}
@media (prefers-color-scheme:dark){:root{--bg:#161618;--fg:#ececec;--mut:#a0a0a6;--line:#333338;--card:#1f1f22;--acc:#7fa8e6;
--up:#ff8a80;--up-bg:#3a1f1f;--so:#f5c06a;--so-bg:#3a2f1a;--ok:#7bd8a0;--ok-bg:#1a3326;--sf:#8ab8f0;--sf-bg:#1a2838}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.65 "Pretendard","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif}
main{max-width:1080px;margin:0 auto;padding:40px 24px 80px}
h1{font-size:26px;line-height:1.3;margin:0 0 8px}
h2{font-size:20px;margin:44px 0 12px;padding-bottom:6px;border-bottom:2px solid var(--fg)}
h3{font-size:16px;margin:28px 0 8px}
blockquote{margin:12px 0;padding:10px 16px;background:var(--card);border-left:3px solid var(--acc);color:var(--mut);font-size:14px}
blockquote p{margin:4px 0}
hr{border:0;border-top:1px solid var(--line);margin:36px 0}
code{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px;background:var(--card);border:1px solid var(--line);border-radius:4px;padding:1px 5px}
.tw{overflow-x:auto;margin:10px 0 18px;border:1px solid var(--line);border-radius:8px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{background:var(--bg);font-weight:600;color:var(--mut);font-size:13px;position:sticky;top:0}
tr:last-child td{border-bottom:0}
td:first-child{font-weight:600}
.z{font-weight:700;border-radius:0}
.z-상향{color:var(--up);background:var(--up-bg)}.z-소신{color:var(--so);background:var(--so-bg)}
.z-적정{color:var(--ok);background:var(--ok-bg)}.z-안정{color:var(--sf);background:var(--sf-bg)}
.combo{color:var(--acc)}
.t1{display:inline-block;font-size:11px;font-weight:700;color:var(--acc);border:1px solid var(--acc);border-radius:4px;padding:0 4px;margin-left:4px;vertical-align:1px}
ul{padding-left:22px}li{margin:3px 0}
.legend{display:flex;gap:8px;flex-wrap:wrap;margin:6px 0 0}.legend span{font-size:13px;padding:2px 10px;border-radius:999px}
footer{margin-top:40px;color:var(--mut);font-size:13px}
@media print{body{background:#fff}main{max-width:none;padding:0}.tw{overflow:visible;border:0}th{position:static}h2{break-after:avoid}table{break-inside:auto}tr{break-inside:avoid}}
"""
legend = ('<div class="legend"><span class="z-상향">상향 &lt; −2.5</span><span class="z-소신">소신 −2.5~0</span>'
          '<span class="z-적정">적정 0~+3</span><span class="z-안정">안정 +3 이상</span>'
          '<span><span class="t1">T1</span> 탐구 1과목 반영</span></div>')
body = body.replace("</h1>", "</h1>" + legend, 1)
out = src.with_suffix(".html")
out.write_text(f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>{CSS}</style></head>
<body><main>{body}<footer>생성: scripts/report_to_html.py · 원본: {src.name}</footer></main></body></html>
""", encoding="utf-8")
print(out)
