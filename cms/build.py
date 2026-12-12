"""Render Pages CMS content into a copy of the GitHub Pages website."""

import argparse
from collections import defaultdict
from datetime import date
from html import escape
from itertools import chain
import json
from pathlib import Path
import re
import shutil
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt
from publishing import prepare_site

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://fizicamoldova.github.io"
STAGES = {
    "sector": "olimpiada-de-sector",
    "municipal": "olimpiada-municipala",
    "republican": "olimpiada-republicana-2011",
    "baraj": "baraj-fizica",
}
CONTESTS = {"galileo": "concursul-galileo", "impuls": "impuls-vi-vii"}
COMPETITIONS = {
    "IPhO": "pagini/olimpiada-internationala",
    "EuPhO": "rezultate/eupho",
    "BPO": "rezultate/bpo",
    "IJSO": "rezultate/ijso",
}
GRADES = ("IX", "X", "XI", "XII")
KINDS = ("Subiecte", "Barem", "Subiecte și barem", "Rezultate")
MONTHS = (
    "ianuarie", "februarie", "martie", "aprilie", "mai", "iunie",
    "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie",
)
MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table")
MISSING = '<span class="paper-missing" aria-label="Fișier indisponibil">—</span>'


def entries(collection):
    for file in sorted((ROOT / "cms" / collection).glob("*.json")):
        yield file, json.loads(file.read_text(encoding="utf-8"))


def put(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def replace_once(source, pattern, callback):
    updated, count = re.subn(pattern, callback, source, count=1, flags=re.S)
    if count != 1:
        raise ValueError(f"Template section missing: {pattern}")
    return updated


def date_markup(published):
    return f'<time datetime="{published}">{published.day} {MONTHS[published.month - 1]} {published.year}</time>'


def article_page(template, route, title, summary, published, body):
    head = template.split("<!-- Search metadata -->", 1)[0]
    head = replace_once(head, r"<title>.*?</title>", lambda _: f"<title>{title} | Fizica pentru Moldova</title>")
    chrome = template.split("</head>", 1)[1].split('<main id="content">', 1)[0]
    scripts = template.split("</main>", 1)[1]
    url = SITE + route
    schema = json.dumps({
        "@context": "https://schema.org", "@type": "Article",
        "headline": title, "description": summary, "datePublished": str(published),
        "mainEntityOfPage": url, "inLanguage": "ro",
    }, ensure_ascii=False).replace("<", "\\u003c")
    return f'''{head}
<link rel="canonical" href="{url}">
<meta name="description" content="{summary}">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:url" content="{url}">
<meta property="og:description" content="{summary}">
<script type="application/ld+json">{schema}</script>
</head>{chrome}<main id="content"><div class="wrap page-frame">
<div class="page-heading"><nav class="breadcrumbs" aria-label="Fir de navigare"><a href="/">Acasă</a><span>/</span><a href="/articole/">Articole</a><span>/</span><span>{title}</span></nav>
<h1>{title}</h1><div class="article-meta">{date_markup(published)}</div></div>
<div class="page-body"><article class="content-page"><div class="legacy-content">
{MARKDOWN.render(body)}</div></article></div></div></main>{scripts}'''


def item_date(markup):
    match = re.search(r'<time datetime="([^"]+)"', markup)
    return match[1] if match else ""


def render_articles(output):
    cards, announcements, search_entries = [], [], []
    template = (output / "articole/index.html").read_text(encoding="utf-8")
    for file, entry in entries("articles"):
        if entry.get("visible") is not True:
            continue
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", file.stem):
            raise ValueError(f"Invalid article slug: {file.name}")
        published = date.fromisoformat(entry["published"])
        title, summary = escape(entry["title"]), escape(entry["summary"])
        route = f"/articole/{file.stem}/"
        page = output / route.lstrip("/") / "index.html"
        if page.exists():
            raise ValueError(f"Article would replace an existing page: {route}")
        put(page, article_page(template, route, title, summary, published, entry["body"]))
        time = date_markup(published)
        cards.append(f'<article class="archive-card searchable-item" data-search="{title} {summary}">'
                     f'{time}<h2><a href="{route}">{title}</a></h2><p>{summary}</p>'
                     f'<a class="plain-link" href="{route}">Deschide articolul</a></article>')
        announcements.append(f'<a href="{route}">{time}<strong>{title}</strong></a>')
        search_entries.append({"title": entry["title"], "route": route, "type": "Articol", "date": str(published)})
    if not cards:
        return

    def archive(match):
        existing = re.findall(r'<article class="archive-card searchable-item".*?</article>', match[0], re.S)
        return '<div class="archive-grid">' + "\n".join(sorted(existing + cards, key=item_date, reverse=True))

    archive_html = replace_once(template, r'<div class="archive-grid">\s*(?:<article class="archive-card searchable-item".*?</article>\s*)+', archive)
    years = sorted(set(re.findall(r'<time datetime="(\d{4})', archive_html)), reverse=True)
    count = archive_html.count('class="archive-card searchable-item"')
    filters = "".join(f'<button type="button" data-year="{y}">{y}</button>' for y in years)
    filters += '<button type="button" data-year="all" class="active">Toți anii</button>'
    archive_html = replace_once(archive_html, r'<div class="year-links">.*?</div>', lambda _: f'<div class="year-links">{filters}</div>')
    archive_html = replace_once(archive_html, r'<p id="archive-count">.*?</p>', lambda _: f'<p id="archive-count">{count} articole</p>')
    archive_html = replace_once(archive_html, r'\d+ articole publicate între \d{4} și \d{4}\.', lambda _: f'{count} articole publicate între {years[-1]} și {years[0]}.')
    put(output / "articole/index.html", archive_html)

    def news(match):
        existing = re.findall(r'<a .*?</a>', match[1], re.S)
        return '<div class="news-list">' + "".join(sorted(existing + announcements, key=item_date, reverse=True)[:5]) + '</div>'

    index = output / "index.html"
    put(index, replace_once(index.read_text(encoding="utf-8"), r'<div class="news-list">(.*?)</div>', news))
    search = output / "search-data.json"
    put(search, json.dumps(search_entries + json.loads(search.read_text(encoding="utf-8")), ensure_ascii=False))
    routes = [SITE + entry["route"] for entry in search_entries]
    sitemap = output / "sitemap.xml"
    put(sitemap, sitemap.read_text(encoding="utf-8").replace(
        "</urlset>", "".join(f"  <url><loc>{url}</loc></url>\n" for url in routes) + "</urlset>"))
    sitemap_text = output / "sitemap.txt"
    put(sitemap_text, sitemap_text.read_text(encoding="utf-8").rstrip() + "\n" + "\n".join(routes) + "\n")


def paper_link(output, entry):
    path = unquote(entry["file"])
    parent = "/subiecte/editor/"
    if (not path.startswith(parent) or "/" in path[len(parent):] or "\\" in path
            or Path(path).suffix.lower() != ".pdf" or not (output / path.lstrip("/")).is_file()):
        raise ValueError(f"Missing or invalid PDF: {path}")
    language = entry.get("language")
    if language not in (None, "", "RO", "RU", "RO/RU"):
        raise ValueError(f"Invalid paper language: {language}")
    label = entry["kind"] + (f" · {language}" if language else "")
    return f'<a href="{quote(path)}" title="{escape(entry["title"])}">{escape(label)}</a>'


def grade_cell(grade, links):
    return f"<div><dt>Clasa {grade}</dt><dd>{''.join(links) or MISSING}</dd></div>"


def render_papers(output):
    stages = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    contest_grades = {"galileo": GRADES, "impuls": ("VI", "VII", "VIII", "IX")}
    all_contest_grades = ("VI", "VII", "VIII", *GRADES)
    pages = STAGES | CONTESTS
    for file, entry in chain(entries("papers"), entries("contests")):
        stage, year, grade = entry["stage"], int(entry["year"]), entry["grade"]
        if (stage not in pages or not 1990 <= year <= 2100
                or grade not in (all_contest_grades if stage in CONTESTS else GRADES) or entry["kind"] not in KINDS):
            raise ValueError(f"Invalid olympiad paper: {file.name}")
        stages[stage][year][grade].append(paper_link(output, entry))
    year_list = r'<ul class="paper-years">(.*?)</ul>'
    for stage, years in stages.items():
        page = output / "pagini" / pages[stage] / "index.html"
        html = page.read_text(encoding="utf-8")
        existing = re.search(year_list, html, re.S)
        rows = {}
        if existing:
            rows = {int(y): markup for markup, y in re.findall(
                r'(<li class="paper-edition"><h3>(\d{4})</h3>.*?</li>)', existing[1], re.S)}
        for year, grades in years.items():
            if year not in rows:
                default_grades = contest_grades.get(stage, GRADES)
                ordered_grades = (grade for grade in all_contest_grades if grade in default_grades or grade in grades)
                cells = "".join(grade_cell(grade, grades[grade]) for grade in ordered_grades)
                rows[year] = f'<li class="paper-edition"><h3>{year}</h3><dl class="paper-grades">{cells}</dl></li>'
                continue
            for grade, links in grades.items():
                if stage in CONTESTS and f"<dt>Clasa {grade}</dt>" not in rows[year]:
                    rows[year] = rows[year].replace("</dl>", grade_cell(grade, links) + "</dl>", 1)
                    continue

                def merge(match):
                    old = "" if match[2] == MISSING else match[2]
                    return match[1] + old + "".join(links) + "</dd>"
                rows[year] = replace_once(rows[year], rf"(<dt>Clasa {grade}</dt><dd>)(.*?)</dd>", merge)
        year_markup = '<ul class="paper-years">' + "\n".join(rows[y] for y in sorted(rows, reverse=True)) + "</ul>"
        if existing:
            html = replace_once(html, year_list, lambda _: year_markup)
        elif stage == "impuls":
            marker = '<section><h2>Ediții IMPULS</h2>'
            section = f'<section class="stage-editions"><h2>Subiecte și bareme</h2><div class="local-paper-index">{year_markup}</div></section>'
            html = replace_once(html, re.escape(marker), lambda _: section + marker)
            html = html.replace("</head>", '<link rel="stylesheet" href="/stages.css"></head>', 1)
        else:
            marker = '<ul class="stage-years">'
            assert marker in html, f"Stage archive template missing: {page}"
            html = html.replace(marker, f'<div class="local-paper-index">{year_markup}</div>{marker}', 1)
        put(page, html)


def render_results(output):
    competitions = defaultdict(dict)
    for file, entry in entries("results"):
        key, year = entry["competition"], int(entry["year"])
        if key not in COMPETITIONS or not 1900 <= year <= 2100 or year in competitions[key]:
            raise ValueError(f"Invalid or duplicate competition edition: {file.name}")
        location = escape(entry.get("location") or "")
        source = entry.get("source") or ""
        label = f"{key} {year}"
        if source:
            parsed = urlsplit(source)
            if parsed.scheme not in ("http", "https") or not parsed.hostname:
                raise ValueError(f"Invalid results source link: {source}")
            label = f'<a href="{escape(source)}">{label}</a>'
        heading = f"<h2>{label}{f' ({location})' if location else ''}</h2>"
        students = []
        for student in entry.get("students") or []:
            school, award = student.get("school"), student.get("award")
            name = escape(student["name"])
            students.append(f"<li>{name}{f' ({escape(school)})' if school else ''}{f' – {escape(award)}' if award else ''}</li>")
        summary = entry.get("summary")
        body = (f"<ol>{''.join(students)}</ol>" if students else "") + (f"<p>{escape(summary)}</p>" if summary else "")
        competitions[key][year] = heading + "\n" + body
    for key, route in COMPETITIONS.items():
        page = output / route / "index.html"
        html = page.read_text(encoding="utf-8")
        editions = competitions[key]
        content = "\n\n".join(editions[y] for y in sorted(editions, reverse=True))
        if not content:
            content = "<p>Rezultatele vor fi publicate după verificare.</p>"
        put(page, replace_once(html, r'(<div class="legacy-content">).*?(</div></article>)',
                               lambda match: match[1] + "\n" + content + "\n" + match[2]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for the generated site")
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    for path in ROOT.iterdir():
        if path.name.startswith(".") or path.name == "cms" or path.resolve() == output:
            continue
        target = output / path.name
        if path.is_dir():
            shutil.copytree(path, target, ignore=shutil.ignore_patterns(".gitkeep", ".DS_Store"))
        else:
            shutil.copy2(path, target)
    render_articles(output)
    render_papers(output)
    render_results(output)
    prepare_site(output)
    print(f"Built static website in {output}")


if __name__ == "__main__":
    main()
