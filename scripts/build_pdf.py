#!/usr/bin/env python3
"""Собирает assets/Cv-RU.pdf и assets/Cv-EN.pdf из lang/en.json и списка навыков в index.html.

Запуск из корня проекта: python3 scripts/build_pdf.py (нужен Google Chrome).
"""
import html
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# (префикс ключей в en.json, компания)
JOBS = [
    ("freedom", "Freedom Insurance"),
    ("rm", "RM Software"),
    ("smiletech", "SmileTech S.R.O"),
    ("freelance", "Freelance"),
]
HEADINGS = {
    "ru": ("Личные данные", "Технологический стек", "Опыт работы"),
    "en": ("Contacts", "Tech stack", "Experience"),
}
CONTACTS = [
    ("mrbelongtim@gmail.com", "mailto:mrbelongtim@gmail.com"),
    ("+420 608 282 259", "tel:+420608282259"),
    ("linkedin.com/timur-tulegaliyev", None),
    ("timbelong.github.io", "https://timbelong.github.io/"),
    ("github.com/TimBelong", "https://github.com/TimBelong"),
]

CSS = """
@page { size: A4; margin: 14mm 0; }
@page :first { margin-top: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font: 9.4pt/1.4 'Open Sans', Arial, sans-serif; color: #231f1c; padding: 0 14mm; }
h1, h2, h3 { font-family: Montserrat, Arial, sans-serif; }
.bar { height: 9mm; margin: 0 -14mm 9mm; background: #97a6ba; }
header { display: grid; grid-template-columns: 56mm 1fr; gap: 6mm; margin-bottom: 6mm; }
.contacts { border-right: .5mm solid #c9c9c9; padding-right: 4mm; }
.contacts p { margin-top: 2mm; font-size: 8.8pt; }
a { color: inherit; }
h1 { color: #97a6ba; font-size: 23pt; font-weight: 500; letter-spacing: .08em; }
.role { font: 13pt Montserrat, Arial, sans-serif; letter-spacing: .14em; margin: 1mm 0 3mm; }
.summary { color: #6d6d6d; }
h2 { font-size: 12.5pt; font-weight: 600; text-transform: uppercase; margin-bottom: 2mm; }
.stack { display: flex; flex-wrap: wrap; gap: .5mm 4mm; list-style: none; margin-bottom: 6mm; font-size: 8.8pt; }
.stack li::before { content: "• "; }
.job { margin-bottom: 3.5mm; break-inside: avoid; }
.job-head { break-inside: avoid; break-after: avoid; }
h3 { font-size: 12pt; font-weight: 600; }
.date { font-style: italic; margin-bottom: 1.5mm; }
.intro { margin-bottom: 1.5mm; }
.job ul { padding-left: 5mm; }
.job li { break-inside: avoid; margin-bottom: .2mm; }
"""


def esc(text):
    return html.escape(text, quote=True)


def render(lang, t, skills):
    contacts_title, stack_title, experience_title = HEADINGS[lang]
    contacts = "".join(
        f'<p><a href="{esc(url)}">{esc(label)}</a></p>' if url else f"<p>{esc(label)}</p>"
        for label, url in CONTACTS
    )
    jobs = ""
    for prefix, company in JOBS:
        # Должность берётся из заголовка вида «Fullstack-разработчик в Freedom Insurance».
        position = re.split(r" (?:в|at) ", t[f"job-{prefix}-title"])
        title = f"{company} | {position[0]}" if len(position) > 1 else company
        keys = sorted(
            (k for k in t if k.startswith(f"{prefix}-responsibility-")),
            key=lambda k: int(k.rsplit("-", 1)[1]),
        )
        items = "".join(f"<li>{esc(t[k].rstrip('.'))}</li>" for k in keys)
        summary = t.get(f"{prefix}-summary")
        intro = f'<p class="intro">{esc(summary)}</p>' if summary else ""
        jobs += (
            f'<section class="job"><div class="job-head"><h3>{esc(title)}</h3>'
            f'<p class="date">{esc(t[f"job-{prefix}-date"])}</p>{intro}</div><ul>{items}</ul></section>'
        )
    stack = "".join(f"<li>{s}</li>" for s in skills)
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<title>Timur Tulegaliyev</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600&family=Open+Sans:ital,wght@0,400;1,400&display=swap">
<style>{CSS}</style></head><body>
<div class="bar"></div>
<header>
  <div class="contacts"><h2>{contacts_title}</h2>{contacts}</div>
  <div><h1>Timur Tulegaliyev</h1><p class="role">{esc(t["intro-mark"])}</p><p class="summary">{esc(t["contact-info"])}</p></div>
</header>
<h2>{stack_title}</h2><ul class="stack">{stack}</ul>
<h2>{experience_title}</h2>{jobs}
</body></html>"""


def main():
    data = json.loads((ROOT / "lang/en.json").read_text(encoding="utf-8"))
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    block = re.search(r'id="skills">.*?<ul>(.*?)</ul>', page, re.S).group(1)
    skills = re.findall(r"<span>(.*?)</span>", block)

    with tempfile.TemporaryDirectory() as tmp:
        for lang in ("ru", "en"):
            source = Path(tmp) / f"cv-{lang}.html"
            source.write_text(render(lang, data[lang], skills), encoding="utf-8")
            target = ROOT / f"assets/Cv-{lang.upper()}.pdf"
            subprocess.run(
                [CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                 f"--user-data-dir={tmp}/profile", "--virtual-time-budget=10000",
                 f"--print-to-pdf={target}", source.as_uri()],
                check=True, capture_output=True, timeout=90,
            )
            print(target.relative_to(ROOT))


if __name__ == "__main__":
    main()
