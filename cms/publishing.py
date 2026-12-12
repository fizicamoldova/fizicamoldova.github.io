"""Publish the migrated archive alongside new CMS entries, without changing the originals."""
import json
import re
import shutil
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup

HERE = Path(__file__).parent
EMPTY = '/articole/ложь-во-имя-науки/'
SUMMER = 'scoala-de-vara-cu-pregatire-olimpica-la-fizica-2026'
IMPULS = 'concursul-de-fizica-impuls-editia-a-ix-a-2026'
GALILEO = 'galileo-editia-a-xiii-a-13-14-12-2025'
JUNIORS = 'conc-mun-fizica-juniori-2026'
PAGES = {
    'stiintemunicipiu': ('Științe pentru juniori', 'Etapa municipală la fizică, chimie și biologie.'),
    'international-junior-science': ('Concursul municipal de fizică pentru juniori', 'Edițiile din Chișinău pentru clasele VI–VIII.'),
    'baraj-stiinte-juniori': ('Baraj la științe pentru juniori', 'Probe de selecție pentru Olimpiada Internațională de Științe pentru Juniori (IJSO).'),
    'impuls-vi-vii': ('Concursul de fizică „IMPULS”', 'Subiecte, bareme și rezultate pentru clasele VI–IX.'),
    'concursul-galileo': ('Concursul „Galileo”', 'Fizică teoretică și experimentală. Subiecte, bareme și rezultate pe ediții.'),
    'orarul-olimpiadelor-2016-2017': ('Calendarul olimpiadelor din 2019–2020', 'Arhiva anului școlar 2019–2020.'),
}


def add(page, parent, tag, text=None, **attrs):
    child = page.new_tag(tag, attrs=attrs)
    if text is not None:
        child.string = str(text)
    parent.append(child)
    return child


def metadata(page, title, summary=None):
    page.h1.string = title
    page.title.string = title + ' | Fizica pentru Moldova'
    for meta in page.select('meta[property="og:title"], meta[name="twitter:title"]'):
        meta['content'] = title
    if summary:
        for meta in page.select('meta[name=description], meta[property="og:description"], meta[name="twitter:description"]'):
            meta['content'] = summary
    for script in page.select('script[type="application/ld+json"]'):
        schema = json.loads(script.string)
        for node in schema.get('@graph', [schema]):
            if node.get('@type') == 'BreadcrumbList':
                node['itemListElement'][-1]['name'] = title
            elif node.get('@type') in ('Article', 'WebPage', 'CollectionPage'):
                node['headline' if 'headline' in node else 'name'] = title
                if summary:
                    node['description'] = summary
        script.string = json.dumps(schema, ensure_ascii=False).replace('<', r'\u003c')


def archive(page, catalog):
    cards = page.select('.archive-card')
    years, topics = set(), set()
    for card in cards:
        link = card.h2.a
        route = unquote(link['href'])
        if route == EMPTY:
            card.decompose()
            continue
        entry = catalog.get(route.rstrip('/').split('/')[-1])
        topic = entry['topic'] if entry else 'Anunțuri'
        if entry:
            if 'title' in entry:
                link.string = entry['title']
            if entry.get('summary'):
                card.p.string = entry['summary']
            elif card.p:
                card.p.decompose()
        year = card.time['datetime'][:4]
        years.add(year)
        topics.add(topic)
        card.attrs = {'class': 'archive-card', 'data-published': year, 'data-topic': topic}
        if card.select_one('.plain-link'):
            card.select_one('.plain-link').decompose()
        add(page, card.time, 'span', ' · ' + topic)
    count = len(page.select('.archive-card'))
    page.select_one('.page-heading p').string = f'{count} de articole publicate între {min(years)} și {max(years)}.'
    for script in page.select('script[type="application/ld+json"]'):
        schema = json.loads(script.string)
        for node in schema.get('@graph', []):
            if node.get('@type') == 'Article':
                node.pop('datePublished', None)
                node['@type'] = 'CollectionPage'
                node['name'] = node.pop('headline')
        script.string = json.dumps(schema, ensure_ascii=False).replace('<', r'\u003c')
    filters = page.select_one('.archive-filter')
    filters.clear()
    filters['hidden'] = ''
    for key, label, default, options in [
        ('tema', 'Categorie', 'Toate categoriile', sorted(topics)),
        ('an', 'Anul publicării', 'Toți anii', sorted(years, reverse=True)),
    ]:
        add(page, filters, 'label', label, **{'for': key})
        select = add(page, filters, 'select', id=key)
        add(page, select, 'option', default, value='')
        for value in options:
            add(page, select, 'option', value, value=value)
    add(page, filters, 'button', 'Șterge filtrele', id='clear-filters', type='button')
    add(page, filters, 'p', id='archive-status', role='status')
    return count


def restore_albums(page, body):
    for old in body.select('[data-gallery]'):
        photos = json.loads(old['data-gallery'])
        album = page.new_tag('details', attrs={'class': 'album'})
        add(page, album, 'summary', f'Fotografii ({len(photos)})')
        grid = add(page, album, 'div')
        for index, photo in enumerate(photos, 1):
            url = photo['src'].replace('http://', 'https://', 1)
            if urlsplit(url).scheme != 'https':
                raise ValueError('Invalid photo link')
            link = add(page, grid, 'a', href=url)
            add(page, link, 'img', src=url.split('?')[0]+'?w=360', loading='lazy', decoding='async',
                alt=photo.get('alt') or f'{page.h1.text}, fotografia {index}')
        old.replace_with(album)
    for warning in body.select('.jetpack-slideshow-noscript'):
        warning.decompose()


def revise(page, body, slug):
    """Convert the original links in recent announcements into labeled document lists."""
    links = [a['href'] for a in body.select('a[href]')]
    images = [img.extract() for img in body.select('img')]
    body.clear()

    def documents(heading, entries):
        add(page, body, 'h2', heading)
        items = add(page, body, 'ul')
        for key, label in entries:
            add(page, add(page, items, 'li'), 'a', label, href=links[key] if isinstance(key, int) else key)

    if slug == SUMMER:
        add(page, body, 'p', 'Ediția din 2026 a fost programată în perioada 15 iunie – 18 iulie, pentru elevii care au încheiat clasele VI–XI. Cursurile au vizat pregătirea pentru olimpiadele de fizică din țară și din străinătate.')
        add(page, body, 'p', 'Profesori: Valeriu Burleai, profesor cu grad didactic superior și masterat în fizică teoretică, și Vladimir Secu, olimpic internațional în perioada 2017–2021.')
        documents('Materialele ediției', [(0,'Prezentarea școlii de vară'), (2,'Secvențe video de la ediția din 2025'), (3,'Formularul de înscriere din 2026 (arhivă)')])
        for img, i, label in zip(images, (1,4,5), ('Școala de vară 2026','Valeriu Burleai','Vladimir Secu')):
            img['alt'] = label
            add(page, body, 'a', href=links[i]).append(img)
    elif slug == IMPULS:
        add(page, body, 'p', 'Liceul Teoretic „Orizont”, filiala Durlești, a organizat pe 16 mai 2026 cea de-a IX-a ediție a concursului de fizică „IMPULS”, pentru elevii claselor VI–IX.')
        documents('Probe și rezultate', [(1,'Subiecte, test și bareme'), (0,'Rezultatele concursului')])
        documents('Documentele ediției', [(5,'Regulament'), (2,'Program'), (3,'Formular de participare din 2026'), (4,'Toate edițiile „IMPULS”'), ('/articole/'+SUMMER+'/', 'Școala de vară de fizică 2026')])
    elif slug == GALILEO:
        add(page, body, 'p', 'Liceele teoretice „Orizont” și „Gaudeamus” au organizat la Chișinău ediția a XIV-a a concursului republican de fizică „Galileo”. Proba teoretică s-a desfășurat la „Orizont”, filiala Ciocana, iar cea experimentală la „Gaudeamus”.')
        add(page, body, 'p', 'Elevii clasei a X-a au putut alege între proba clasei lor și proba pentru seniori, alcătuită din cinci probleme teoretice.')
        documents('Probe și rezultate', [(3,'Proba teoretică și baremele'), (4,'Proba experimentală'), (2,'Rezultatele finale'), (1,'Fotografii și înregistrări video')])
        documents('Documentele ediției', [(5,'Regulament'), (8,'Program'), (6,'Invitație'), (7,'Formular de participare'), (9,'Curriculum pentru gimnaziu (2019)'), (10,'Curriculum pentru liceu (2019)'), (0,'Chestionarul participanților'), ('/pagini/concursul-galileo/','Toate edițiile „Galileo”')])
    elif slug == JUNIORS:
        documents('Subiecte și bareme', [(0,'Clasa a VI-a'), (1,'Clasa a VII-a'), (2,'Clasa a VIII-a')])
        documents('Rezultate', [(3,'Rezultatele concursului'), ('/pagini/international-junior-science/', 'Toate edițiile pentru juniori')])
    if set(links) - {a['href'] for a in body.select('a[href]')}:
        raise ValueError(f'Missing document in {slug}')


def article(page, slug, entry):
    body = page.select_one('.legacy-content')
    if not entry or body is None:
        return
    title = entry.get('title', page.h1.text)
    description = entry.get('summary')
    if not description:
        description = title.rstrip('.') + '. ' + entry['topic'] + ' · Arhiva Fizica pentru Moldova.'
    metadata(page, title, description)
    if slug in (SUMMER, IMPULS, GALILEO, JUNIORS):
        revise(page, body, slug)
    if slug == 'preselectia-lotului-catre-marinciuc-ii-orizont-ciocana':
        add(page, body, 'p', 'Materialul de preselecție este protejat prin parolă în arhiva originală.')
        add(page, body, 'a', 'Rezultatele ediției a II-a', href='/articole/concursul-memorial-mihai-marinciuc-editia-a-ii-a/')
    if slug == 'rezultate-galileo-editia-a-ii-a':
        body.a['href'] = '/articole/galileo-ii-a-17-decembrie-2011/'
    if slug == 'concursul-sergiu-radautanu-editia-ii-a-31octombrie-2-noiembrie':
        link = body.a.extract()
        body.clear()
        link.string = 'Subiecte, bareme și rezultate pentru clasele IX și XII'
        body.append(link)
    restore_albums(page, body)
    for media in body.select('iframe, img'):
        media['loading'] = 'lazy'
        if media.name == 'iframe':
            media['title'] = media.get('title') or title
    # Only normalize presentational text in old WordPress posts, never URLs or new CMS content.
    for node in body.select('[style]'):
        del node['style']
    for text in body.find_all(string=True):
        if text.parent.name in ('pre','code','script','style'):
            continue
        clean = re.sub('[—–_-]{5,}', ' ', str(text)).translate(str.maketrans('şţŞŢ','șțȘȚ'))
        clean = re.sub(r'\(cli[c]?k\)', '', clean, flags=re.I)
        clean = re.sub(r'[ \t\xa0]{2,}', ' ', clean)
        if clean != text:
            text.replace_with(clean)
    for a in body.select('a[href]'):
        if a.iframe:
            a.unwrap()
            continue
        if a.find(['img','svg']):
            continue
        label = a.get_text(' ',strip=True)
        if not label:
            if len(body.find_all('a', href=a['href'])) > 1:
                a.unwrap()
            else:
                a.string = {'www.ipho2013.dk': 'Înregistrarea ceremoniei',
                            'drive.google.com': 'Materialul probei teoretice'}.get(urlsplit(a['href']).hostname, 'Documentul concursului')
            continue
        if re.match(r'https?://',label):
            continue
        label = ' '.join(label.replace('_',' ').split())
        match = re.fullmatch(r'clasa\s+(6|7|8|9|10|11|12|VI{0,3}|I?X|XI{1,2})(?:-a)?',label,re.I)
        if match:
            grade = match[1].upper()
            if grade.isdigit():
                grade = ('VI','VII','VIII','IX','X','XI','XII')[int(grade)-6]
            label = 'Clasa a '+grade+'-a'
        standard = {'subiecte rom':'Subiecte în română','subiecte rus':'Subiecte în rusă',
                    'subiecte rom rus':'Subiecte în română și rusă','solutie barem':'Soluții și barem',
                    'raspunsuri rom':'Răspunsuri în română','rezultate(discinplina fizica)':'Rezultate la fizică',
                    'subiecte rom rus solutie barem':'Subiecte în română și rusă, soluții și barem',
                    'ordinul olimpidei municipale de științe(rezultate)':'Ordin și rezultate',
                    'rezultate':'Rezultate','rezultatele':'Rezultate','rezultatele concursului':'Rezultatele concursului',
                    'rezultate finale':'Rezultate finale','subiecte':'Subiecte','bareme':'Bareme',
                    'subiecte bareme clasa 9-12':'Subiecte și bareme pentru clasele IX–XII',
                    'subiecte si bareme':'Subiecte și bareme','subiecte și bareme':'Subiecte și bareme',
                    'regulamentul':'Regulament','programul':'Program','program':'Program','solutii':'Soluții'}
        new = standard.get(label.casefold(),label)
        if new and new != a.get_text(' ',strip=True):
            a.string = new
    for node in body.select('p, h2, h3, h4, strong, span, em')[::-1]:
        if not node.get_text(strip=True) and not node.select_one('iframe,img,video,details,a[href]') and not node.get('id'):
            node.decompose()


def resources(page, slug):
    if slug in PAGES:
        title, summary = PAGES[slug]
        metadata(page, title, summary)
        heading = page.select_one('.page-heading')
        if not heading.p:
            add(page, heading, 'p', summary)
    if slug == 'orarul-olimpiadelor-2016-2017':
        for a in page.select('.legacy-content a'):
            if a.text.strip().lower() == 'etapa municipală':
                a['href'] = '/articole/olimpiada-municipala-la-fizica-2020/'
                a.string = 'Etapa municipală'
    if slug in ('impuls-vi-vii','concursul-galileo'):
        for span in page.select('.resource-entry span'):
            match = re.match(r'Ediția (?:a )?([ivx]+)-a(.*)$',span.text,re.I)
            if match:
                roman = match[1].upper()
                span.string = ('Ediția I' if roman == 'I' else f'Ediția a {roman}-a') + match[2]
    if slug in ('international-junior-science','baraj-stiinte-juniori','stiintemunicipiu'):
        body = page.select_one('.legacy-content')
        entries = [(re.search(r'\d{4}', a.text)[0], a['href']) for a in body.select('a[href]')]
        if slug == 'stiintemunicipiu':
            base = '/articole/stiinte-pentru-juniori-fizica-chimie-si-biologie-etapa-municipala-'
            entries = [('2019', base+'2019/'), ('2018', base+'2017/'), ('2017', base+'2017-2/'),
                       ('2016', '/articole/olimpiada-stiinte-juniorimunicipiu/')]
        if slug == 'baraj-stiinte-juniori':
            entries.append(('2015','/articole/baraj-stiinte-juniori-2015/'))
        body.clear()
        body['class'] = 'resource-sections'
        add(page, body, 'h2', 'Arhiva pe ani')
        for year, href in entries:
            link = add(page, body, 'a', href=href, **{'class':'resource-entry'})
            add(page, link, 'strong', year)
            add(page, link, 'span', 'Dosarul ediției' if href.startswith('http') else 'Subiecte și rezultate' if slug == 'international-junior-science' else 'Rezultate' if year in ('2015','2016') else 'Materialele ediției')


def editions(page):
    for note in page.select('.paper-note'):
        note.decompose()
    related = page.select_one('.paper-related')
    rows = {row.h3.text.strip():row for row in page.select('.paper-edition')}
    if related and rows:
        for item in related.select('.stage-edition'):
            target = rows.get(item.h3.text.strip())
            docs = item.select_one('.stage-documents')
            if target is not None and docs:
                item.decompose()
        if not related.select_one('.stage-edition'):
            related.decompose()
        else:
            related.summary.string = 'Alte ediții și rezultate'
    if page.select_one('.section-note a[href*="ance.gov.md"]') and related and related.parent:
        # Older republican editions have links instead of individual class files.
        years = page.select_one('.paper-years')
        for item in related.select('.stage-edition'):
            if item.a:
                item['class'] = 'paper-edition'
                years.append(item.extract())
        related.decompose()
        for item in sorted(years.select('.paper-edition'), key=lambda row: row.h3.text.strip(), reverse=True):
            years.append(item.extract())
def apply_paper_packets(page, output, packets, omitted_paths):
    for link in page.select('.paper-grades a[href]'):
        if link.get_text(strip=True).casefold().startswith(('foaie de răspuns', 'foi de răspuns')):
            path = unquote(urlsplit(link['href']).path)
            if path.startswith(('/subiecte/sector/', '/subiecte/municipal/')):
                omitted_paths.add(path)
                (output / path.lstrip('/')).unlink(missing_ok=True)
            cell = link.parent
            link.decompose()
            if not cell.find('a') and not cell.get_text(strip=True):
                add(page, cell, 'span', '—', **{'class': 'paper-missing'})
    links_by_path = {}
    for link in page.select('.paper-grades a[href]'):
        links_by_path.setdefault(link['href'], []).append(link)
    for filename, caption, source_paths in packets:
        links = [link for path in source_paths for link in links_by_path.get(path, ())]
        if len(links) < 2:
            continue
        directory = Path('subiecte/pachete')
        (output / directory).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / filename, output / directory / filename)
        links[0]['href'] = '/' + (directory / filename).as_posix()
        links[0].string = caption
        for link in links[1:]:
            link.decompose()


def prepare_site(output):
    catalog = json.loads((HERE/'editorial.json').read_text(encoding='utf-8'))
    paper_packets = json.loads((HERE / 'paper-packets.json').read_text(encoding='utf-8'))
    assets = {}
    for name in ('archive.css', 'archive.js'):
        shutil.copyfile(HERE/name, output/name)
        assets[name] = '/'+name+'?v='+sha256((HERE/name).read_bytes()).hexdigest()[:10]

    routes = {}
    omitted_paths = {EMPTY}
    paths = [output/'articole/index.html', *sorted(output.glob('articole/*/index.html')),
             *sorted(output.glob('pagini/*/index.html')), *sorted(output.glob('rezultate/*/index.html')),
             output/'rezultate/index.html', output/'despre/index.html', output/'index.html']
    for path in paths:
        route = '/' if path.parent == output else '/'+path.parent.relative_to(output).as_posix()+'/'
        page = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
        slug = path.parent.name
        interactive = False
        crumb = page.select_one('.breadcrumbs')
        if crumb and crumb.find_all(recursive=False)[-1].name == 'span':
            for span in crumb.find_all(recursive=False)[-2:]:
                if span.name == 'span':
                    span.decompose()
        if route == EMPTY:
            path.write_text('<!doctype html><html lang="ro"><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url=/articole/"><link rel="canonical" href="https://fizicamoldova.github.io/articole/"><title>Articole | Fizica pentru Moldova</title><h1><a href="/articole/">Arhiva de articole</a></h1></html>',encoding='utf-8')
            continue
        if route == '/articole/':
            count = archive(page, catalog)
            interactive = True
        elif route.startswith('/articole/'):
            article(page, slug, catalog.get(slug))
        elif route == '/despre/':
            details = page.select('.about-columns dd')
            details[0].string = 'Valeriu Burleai'
            details[-1].clear()
            add(page, details[-1], 'a', f'{count} de articole', href='/articole/')
        elif path == output/'index.html':
            for a in page.select('.news-list a[href]'):
                if a.strong and a['href'] in routes:
                    a.strong.string = routes[a['href']]
        else:
            resources(page, slug)
            if page.select_one('.stage-layout'):
                editions(page)
            if slug == 'olimpiada-republicana-2011':
                years = page.select_one('.paper-years')
                for edition in years.select(':scope > .paper-edition'):
                    year = edition.h3.get_text(strip=True)
                    if year.isdigit() and int(year) <= 2017:
                        edition.decompose()
                row = add(page, years, 'li', **{'class': 'paper-edition'})
                add(page, row, 'h3', 'Până în 2017')
                links = add(page, row, 'div', **{'class': 'stage-documents'})
                add(page, links, 'a', 'Ordinele olimpiadelor republicane · ANCE', href='https://ance.gov.md/content/ordine')
            if slug == 'olimpiada-municipala':
                for link in page.select('.stage-sidebar .stage-related'):
                    link.decompose()
            if slug in paper_packets:
                apply_paper_packets(page, output, paper_packets[slug], omitted_paths)
        routes[route] = page.h1.get_text(' ', strip=True)
        if interactive or page.select_one('.album, .stage-layout'):
            add(page, page.head, 'link', rel='stylesheet', href=assets['archive.css'])
        if interactive:
            add(page, page.head, 'script', src=assets['archive.js'], defer='')
        path.write_text(str(page), encoding='utf-8')

    search = output/'search-data.json'
    records = []
    for item in json.loads(search.read_text(encoding='utf-8')):
        route = unquote(item['route'])
        if route not in omitted_paths:
            item['title'] = routes.get(route, item['title'])
            records.append(item)
    search.write_text(json.dumps(records,ensure_ascii=False),encoding='utf-8')
    for name in ('sitemap.xml','sitemap.txt'):
        sitemap = output/name
        lines = sitemap.read_text(encoding='utf-8').splitlines(keepends=True)
        def include(line):
            url = line.strip().removeprefix('<url><loc>').split('</loc>', 1)[0]
            return unquote(urlsplit(url).path) not in omitted_paths
        sitemap.write_text(''.join(line for line in lines if include(line)), encoding='utf-8')
