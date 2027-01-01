"""Builds the Journal: articles, subject pages, the index, the archive, the feed, and the lists that point to them.

    pip install markdown pyyaml

    python3 tools/journal.py                      build what is approved, into the site
    python3 tools/journal.py preview              build the site with drafts, into .preview/, and serve it
    python3 tools/journal.py new SLUG             start a draft in content/drafts/
    python3 tools/journal.py approve SLUG --by "Facundo Franco" [--date 2027-01-05]
                                                  record the approval, then move the draft to content/journal/

Articles are Markdown files. The site itself stays static: the pages this writes are committed and
served as they are. An article cannot be built into the site without a recorded approval.
Not deployed: see .vercelignore.
"""
import argparse, datetime as dt, html, http.server, json, os, re, shutil, subprocess, sys
from email.utils import format_datetime
from pathlib import Path
import markdown, yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT, DRAFTS = ROOT/'content'/'journal', ROOT/'content'/'drafts'
SITE = 'https://www.agentoperator.io'
PLATE = 'armillary'          # the Journal's own drawing
ROWS = 8                     # illustrated rows on a page; older articles become a compact list, and the index links to the archive
conf = yaml.safe_load((ROOT/'content'/'journal.yml').read_text('utf-8'))
CATS, TYPES, AUTHORS, LIST = conf['categories'], conf['types'], conf['authors'], conf.get('newsletter')
esc = lambda s: html.escape(str(s), quote=True)
def fail(msg): sys.exit('journal: ' + msg)
NUM = 'No One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve'.split()
def day(d): return f'{d.day} {d:%B %Y}'
def inline(s): return re.sub(r'^<p>|</p>$', '', markdown.markdown(str(s), extensions=['smarty'], extension_configs=SMARTY))
def plain(s): return re.sub(r'\*', '', str(s))
SMARTY = {'smarty': {'smart_dashes': False}}

# ---------- reading ----------
CALLOUTS = {'practice': 'From practice', 'evidence': 'Independent evidence', 'argument': 'Our reading', 'use': 'To use', 'note': 'Note', 'forecast': 'Prediction'}
REQUIRED = ('title', 'description', 'dek', 'brief', 'category', 'type', 'author', 'plate', 'basis')

def read(file, draft):
    m = re.match(r'---\n(.*?)\n---\n(.*)', file.read_text('utf-8'), re.S)
    if not m: fail(f'{file.name}: no front matter')
    a, body = yaml.safe_load(m[1]), m[2]; a['slug'], a['draft'] = file.stem, draft
    where = file.name
    for k in REQUIRED:
        if not a.get(k): fail(f'{where}: "{k}" is missing')
    for k, known in (('category', CATS), ('type', TYPES), ('author', AUTHORS)):
        if a[k] not in known: fail(f'{where}: unknown {k} "{a[k]}"')
    if not re.fullmatch(r'[a-z0-9-]+', a['slug']) or a['slug'] in ('topics', 'archive'): fail(f'{where}: the file name becomes the address; use lower-case words and hyphens')
    if not 70 <= len(a['description']) <= 165: fail(f'{where}: description has {len(a["description"])} characters; search results show about 70 to 165')
    if not (ROOT/'images'/'journal'/f'{a["plate"]}.svg').exists(): fail(f'{where}: no plate "{a["plate"]}"; draw it in tools/journal-plates.py')
    if not draft and not (a.get('approved_by') and isinstance(a.get('approved_on'), dt.date)): fail(f'{where}: no recorded approval. Use: python3 tools/journal.py approve SLUG --by NAME')
    if not draft and not isinstance(a.get('published'), dt.date): fail(f'{where}: "published" must be a date')
    if draft: a['published'] = a.get('published') or dt.date.today()
    a['modified'] = max([a['published'], *(r['date'] for r in a.get('revisions') or [])])
    a['title_plain'] = plain(a['title'])
    a['alt'] = html.unescape(re.search(r'<title[^>]*>(.*?)</title>', (ROOT/'images'/'journal'/f'{a["plate"]}.svg').read_text('utf-8'))[1])
    render(a, body, where)
    return a

def render(a, body, where):
    # sources: "[^key]: text" defines one, "[^key]" cites it; numbered in order of first use
    defs = {}
    body = re.sub(r'^\[\^([\w-]+)\]: (.+)$', lambda m: defs.__setitem__(m[1], m[2]) or '', body, flags=re.M)
    order = []
    def cite(m):
        k = m[1]
        if k not in defs: fail(f'{where}: [^{k}] has no source')
        if k not in order: order.append(k)
        i = order.index(k)+1
        return f'&#8288;<a class="ref" href="#ref-{k}" aria-label="Reference {i}">[{i}]</a>'
    body = re.sub(r'\[\^([\w-]+)\]', cite, body)
    if set(defs) - set(order): fail(f'{where}: sources never cited: {", ".join(set(defs) - set(order))}')
    # callouts: "::: practice Optional title" to ":::"
    def callout(m):
        kind, title, text = m[1], m[2].strip(), m[3]
        if kind not in CALLOUTS: fail(f'{where}: unknown callout "{kind}"')
        label = CALLOUTS[kind]
        if kind == 'forecast':  # "::: forecast 3 | Economics | 65% | Title": number, area and the author's own estimate belong to the label
            number, area, odds, title = (t.strip() for t in title.split('|', 3)); label = f'{label} {number} <span aria-hidden="true">·</span> {area} <span aria-hidden="true">·</span> <strong>My estimate {odds}</strong>'
        head = f'<p class="label">{label}</p>\n' + (f'<h3>{inline(title)}</h3>\n' if title else '')
        return f'<aside class="aside {kind}" markdown="1">\n{head}\n{text}\n</aside>'
    body = re.sub(r'^::: (\w+)([^\n]*)\n(.*?)^:::$', callout, body, flags=re.S | re.M)
    if ':::' in body: fail(f'{where}: a callout is not closed')
    md = markdown.Markdown(extensions=['tables', 'attr_list', 'md_in_html', 'smarty', 'toc', 'sane_lists'], extension_configs={**SMARTY, 'toc': {'toc_depth': '2-2'}})
    out = md.convert(body)
    def named(m):  # on a phone each row is stacked, so every cell repeats the name of its column
        heads = re.findall(r'<th[^>]*>(.*?)</th>', m[0], re.S); n = iter(range(10**6))
        def cell(c):
            h = re.sub(r'<[^>]+>', '', heads[next(n) % len(heads)]).strip(); return f'<td data-name="{h}">' if h else '<td>'
        return re.sub(r'<td>', cell, m[0])
    out = re.sub(r'<table>.*?</table>', named, out, flags=re.S)
    out = re.sub(r'<table>(?=.*?<th[^>]*>([^\s<][^<]*)</th>)', lambda m: f'<div class="table" role="region" aria-label="Table: {re.sub("<[^>]+>", "", m[1])}" tabindex="0"><table>', out, flags=re.S).replace('</table>', '</table></div>')
    out = re.sub(r'<th[^>]*>\s*</th>', '<th><span class="unseen">Item</span></th>', out)  # a corner cell is blank to the eye only
    out = re.sub(r'<th>', '<th scope="col">', out)
    out = re.sub(r'<td style="[^"]*"', '<td', out)
    if re.search(r'<[^>]+\sstyle=|<script', out): fail(f'{where}: inline styles and scripts are blocked by the security policy')
    a['html'], a['toc'] = out, md.toc_tokens
    a['refs'] = [(k, inline(defs[k])) for k in order]
    a['words'] = len(re.sub(r'<[^>]+>', ' ', out).split()); a['minutes'] = max(1, round(a['words']/230))

def load(drafts=False):
    found = [read(f, False) for f in sorted(CONTENT.glob('*.md'))]
    if drafts: found += [read(f, True) for f in sorted(DRAFTS.glob('*.md')) if f.name != 'README.md']
    else: found = [a for a in found if a['published'] <= dt.date.today() or print(f'{a["slug"]}: waits until {day(a["published"])}')]
    slugs = {a['slug'] for a in found}
    for a in found:
        for r in a.get('related') or []:
            if r not in slugs: print(f'{a["slug"]}: related article "{r}" is not published yet, left out')
    return sorted(found, key=lambda a: (a['published'], -(a.get('order') or 99)), reverse=True)

def related(a, all_, k=3):
    """The author's choices first, then the same subject, then articles that point here, then the newest."""
    chosen = [b for r in a.get('related') or [] for b in all_ if b['slug'] == r]
    rest = [b for b in all_ if b is not a and b not in chosen]
    return (chosen + sorted(rest, key=lambda b: (b['category'] != a['category'], a['slug'] not in (b.get('related') or []))))[:k]

# ---------- parts of a page ----------
about = (ROOT/'about.html').read_text('utf-8')
def shared(tag, cls):
    """The masthead and footer come from about.html, so there is one copy to maintain."""
    s = re.search(rf'<{tag} class="{cls}">.*?</{tag}>', about, re.S)[0].replace(' aria-current="page"', '')
    return s.replace('<a href="/journal">', '<a href="/journal" aria-current="page">')
GRAPH = {x['@id']: x for x in json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', about, re.S)[1])['@graph']}
ORG, WEB = f'{SITE}/#organization', f'{SITE}/#website'
def crumbs(url, *trail):
    items = [('Agent Operator', f'{SITE}/'), ('Journal', f'{SITE}/journal'), *trail]
    return {'@type': 'BreadcrumbList', '@id': f'{url}#breadcrumb', 'itemListElement': [{'@type': 'ListItem', 'position': i+1, 'name': n, 'item': u} for i, (n, u) in enumerate(items)]}

def page(path, title, desc, og_title, card, card_alt, main, graph, kind='website', extra='', noindex=False, banner=''):
    url = SITE+path; founder = [GRAPH[i] for i in (GRAPH[ORG]['founder']['@id'], 'https://scouthalo.com/#organization') if i not in {x.get('@id') for x in graph}]
    ld = json.dumps({'@context': 'https://schema.org', '@graph': [GRAPH[WEB], GRAPH[ORG], *founder, *graph]}, indent=2, ensure_ascii=False).replace('</', '<\\/')
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{'noindex, nofollow' if noindex else 'index, follow, max-image-preview:large, max-snippet:-1'}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#F4F1EA" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#121214" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48 96x96">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="Agent Operator Journal" href="/journal/feed.xml">

<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="Agent Operator">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}{card}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(card_alt)}">
{extra}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@agentoperatorio">
<meta name="twitter:title" content="{esc(og_title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}{card}">
<meta name="twitter:image:alt" content="{esc(card_alt)}">

<link rel="preload" href="/fonts/fraunces-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/newsreader-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/styles/site.css">
<script src="/scripts/menu.js"></script>

<script type="application/ld+json">
{ld}
</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{banner}
{shared('header', 'masthead')}

<main id="main">
{main}
</main>

{shared('footer', 'colophon')}
</body>
</html>
'''

def signup(h='h2', wide=True):
    """The newsletter form: plain HTML, sent to Buttondown, which asks for confirmation. Nothing is published until journal.yml names the account."""
    if not LIST: return ''
    return f'''  <section class="signup" aria-labelledby="h-signup">
    <div class="{'shell' if wide else 'inline'}">
      <div>
        <{h} class="journal-title" id="h-signup">The Agent Operator <em>newsletter</em></{h}>
        <p>New articles, guides and research on the age of AI agents, by email.</p>
      </div>
      <form action="https://buttondown.com/api/emails/embed-subscribe/{esc(LIST)}" method="post" target="_blank">
        <label class="label" for="signup-email">Email address</label>
        <div class="field">
          <input type="email" id="signup-email" name="email" autocomplete="email" required aria-describedby="signup-note">
          <input type="hidden" name="embed" value="1">
          <button class="button" type="submit">Subscribe</button>
        </div>
        <p class="fine" id="signup-note">Free, and you can unsubscribe at any time. Buttondown, which sends it, opens in a new tab to finish. <a href="/privacy#newsletter">Privacy</a></p>
      </form>
    </div>
  </section>
'''
POLICY = '''      <h2 id="newsletter">Newsletter</h2>
      <p>If you subscribe, your email address goes directly to <a href="https://buttondown.com/">Buttondown</a>, a company based in the United States that stores the list and sends the emails for us. It also records when you subscribed and technical details of the request, such as your IP address, to prevent abuse. Its own <a href="https://buttondown.com/legal/privacy">privacy policy</a> applies.</p>
      <p>We use your address only to send the newsletter, and only because you asked for it. We do not sell it, share it for advertising or combine it with anything else. Every email has a link to unsubscribe, and you can write to us to have your address deleted. We keep it until you do either.</p>
'''
def film(a):
    """A vertical film. A link to YouTube until it is pressed; then scripts/film.js puts the player in its place."""
    f = a.get('film')
    return f'''        <figure class="film">
          <a class="frame" href="https://www.youtube.com/watch?v={f['id']}" data-film="{f['id']}" data-title="{esc(f['title'])}" aria-label="Play the film: {esc(f['title'])}"><img src="/images/journal/films/{a['slug']}.webp" width="540" height="960" alt="" loading="lazy" decoding="async"><svg viewBox="0 0 64 64" aria-hidden="true" focusable="false"><circle cx="32" cy="32" r="31"/><path d="M26 20.500v23L45 32Z"/></svg></a>
          <figcaption>
            <p class="label">The film</p>
            <p class="title">{inline(f['text'])}</p>
            <p class="fine">{f['seconds']} seconds. Pressing play loads the film from YouTube. <a href="/privacy#films">Privacy</a> <span aria-hidden="true">·</span> <a href="https://www.youtube.com/watch?v={f['id']}">Watch on YouTube</a></p>
          </figcaption>
        </figure>
''' if f else ''
def plate(name, lazy=True, alt=''):
    return f'<img src="/images/journal/{name}.svg" width="1600" height="900" alt="{esc(alt)}"' + (' loading="lazy"' if lazy else ' fetchpriority="high"') + ' decoding="async">'
def topic(a, link):
    n = CATS[a['category']]['name']
    return f'<a href="/journal/topics/{a["category"]}">{n}</a>' if link else n
def in_text(n): return n if n[:2].isupper() else n[0].lower()+n[1:]
def when(a): return f'<time datetime="{a["published"]}">{day(a["published"])}</time>'
def row(a, h='h3'):
    return f'''<li><article class="entry">
        <a class="thumb" href="/journal/{a['slug']}" tabindex="-1" aria-hidden="true">{plate(a['plate'])}</a>
        <div>
          <p class="label">{topic(a, True)}</p>
          <{h}><a href="/journal/{a['slug']}">{inline(a['title'])}</a></{h}>
          <p class="dek">{inline(a['dek'])}</p>
          <p class="meta">{a['type']} · {when(a)} · {a['minutes']} min read</p>
        </div>
      </article></li>'''
def rows(list_, h='h3'): return '<ul class="entries">\n      ' + '\n      '.join(row(a, h) for a in list_) + '\n    </ul>'
def features(list_):
    """The newest articles on the homepage, side by side."""
    return '<ul class="features">\n      ' + '\n      '.join(f'''<li><article>
        <a class="thumb" href="/journal/{a['slug']}" tabindex="-1" aria-hidden="true">{plate(a['plate'])}</a>
        <p class="label">{topic(a, True)}</p>
        <h3><a href="/journal/{a['slug']}">{inline(a['title'])}</a></h3>
        <p class="dek">{inline(a['dek'])}</p>
        <p class="meta">{a['type']} · {when(a)} · {a['minutes']} min read</p>
      </article></li>''' for a in list_) + '\n    </ul>'
def compact(list_):
    """Titles only, under the year: hundreds of these stay quick to load and to scan."""
    out = []
    for y in sorted({a['published'].year for a in list_}, reverse=True):
        out.append(f'<h2 class="label older">{y}</h2>\n      <ul class="links index">\n' + '\n'.join(f'        <li><a href="/journal/{a["slug"]}"><span>{inline(a["title"])}</span><span class="label">{a["type"]} · {a["published"].day} {a["published"]:%b}</span></a></li>' for a in list_ if a['published'].year == y) + '\n      </ul>')
    return '\n      '.join(out)
def subject_bar(all_, here=None):
    """Subjects that have something to read, one tap away on every list page."""
    n = {k: sum(a['category'] == k for a in all_) for k in CATS}
    link = lambda url, name, count, on: f'<li><a href="{url}"{" aria-current=" + chr(34) + "page" + chr(34) if on else ""}>{name} <span aria-label="{count} article{"s"*(count != 1)}">{count}</span></a></li>'
    return ('<nav class="subject-bar" aria-label="Journal subjects">\n    <ul class="shell">\n      ' + '\n      '.join([link('/journal', 'All', len(all_), here is None)] + [link(f'/journal/topics/{k}', c['name'], n[k], here == k) for k, c in CATS.items() if n[k]]) + '\n    </ul>\n  </nav>') if all_ else ''
def subjects(all_):
    out = []
    for k, c in CATS.items():
        count = sum(a['category'] == k for a in all_)
        name = f'<a href="/journal/topics/{k}">{c["name"]}</a>' if count else c['name']
        out.append(f'<li><h3>{name}</h3><p>{c["about"]}</p>' + (f'<p class="label">{count} article' + 's'*(count > 1) + '</p>' if count else '') + '</li>')
    return '<ol class="subjects">\n        ' + '\n        '.join(out) + '\n      </ol>'

# ---------- pages ----------
BANNER = '<p class="draft-note" role="note">Draft for editorial review. Not published, and not approved by its named author.</p>'

def work(ref):
    """A source for structured data: its full reference, and its address when it has one."""
    link = re.search(r'href="([^"]+)"', ref); u = link and html.unescape(link[1])
    return {'@type': 'CreativeWork', 'name': re.sub(r'<[^>]+>', '', html.unescape(ref)), **({'url': SITE+u if u.startswith('/') else u} if u else {})}

def article(a, all_):
    url, who = f'{SITE}/journal/{a["slug"]}', AUTHORS[a['author']]; card = f'/images/journal/social/{a["slug"]}.png'
    person = {k: v for k, v in GRAPH.get(who['id'], {'@type': 'Person', '@id': who['id'], 'name': who['name'], 'url': SITE+who['url']}).items()}
    graph = [person, {
        '@type': 'BlogPosting', '@id': f'{url}#article', 'headline': a['title_plain'], 'description': a['description'], 'url': url, 'mainEntityOfPage': url,
        'datePublished': str(a['published']), 'dateModified': str(a['modified']), 'inLanguage': 'en', 'articleSection': CATS[a['category']]['name'],
        'wordCount': a['words'], 'timeRequired': f'PT{a["minutes"]}M', 'image': [f'{SITE}{card}'], 'author': {'@id': who['id']}, 'publisher': {'@id': ORG},
        'isPartOf': {'@id': f'{SITE}/journal#journal'}, 'isAccessibleForFree': True,
        'citation': [work(t) for _, t in a['refs']],
        **({'video': {'@type': 'VideoObject', 'name': a['film']['title'], 'description': a['film']['text'], 'uploadDate': str(a['film']['uploaded']), 'thumbnailUrl': f'{SITE}/images/journal/films/{a["slug"]}.webp', 'duration': f'PT{a["film"]["seconds"]}S',
                      'url': f'https://www.youtube.com/watch?v={a["film"]["id"]}', 'embedUrl': f'https://www.youtube-nocookie.com/embed/{a["film"]["id"]}'}} if a.get('film') else {})},
        crumbs(url, (CATS[a['category']]['name'], f'{SITE}/journal/topics/{a["category"]}'), (a['title_plain'], url))]
    extra = (f'<meta property="article:published_time" content="{a["published"]}">\n<meta property="article:modified_time" content="{a["modified"]}">\n'
             f'<meta property="article:author" content="{SITE}{who["url"]}">\n<meta property="article:section" content="{CATS[a["category"]]["name"]}">\n'
             f'<meta name="author" content="{who["name"]}">\n' + (f'<meta name="twitter:creator" content="{who["x"]}">\n' if who.get('x') else '') + ('<script src="/scripts/film.js" defer></script>\n' if a.get('film') else ''))
    toc = '\n          '.join(f'<li><a href="#{t["id"]}">{t["name"]}</a></li>' for t in a['toc'])
    basis = '\n          '.join(f'<div><dt>{n}</dt><dd>{inline(a["basis"][k])}</dd></div>' for k, n in (('firsthand', 'Firsthand'), ('research', 'Independent'), ('argument', 'Argument')) if a['basis'].get(k))
    refs = '\n          '.join(f'<li id="ref-{k}">{t}</li>' for k, t in a['refs'])
    revs = ''.join(f' {day(r["date"])}: {inline(r["note"])}' for r in a.get('revisions') or [])
    record = (f'Draft of {day(dt.date.today())}, awaiting editorial approval.' if a['draft'] else f'First published {day(a["published"])}.') + revs
    near = related(a, all_)
    same = f'<a href="/journal/topics/{a["category"]}">More on {in_text(CATS[a["category"]]["name"])}</a> <span aria-hidden="true">·</span> ' if sum(b['category'] == a['category'] for b in all_) > 1 else ''
    main = f'''  <article class="journal-article">
    <header class="hero lead">
      <div class="shell">
        <div class="words">
        <p class="label"><a href="/journal">Journal</a> <span aria-hidden="true">/</span> {topic(a, True)}</p>
        <h1>{inline(a['title'])}</h1>
        <p class="dek">{inline(a['dek'])}</p>
        <div class="byline">
          <span class="who"><img src="{who['image']}" width="96" height="96" alt=""><span>By <a href="{who['url']}" rel="author">{who['name']}</a></span></span>
          <span class="label">{a['type']}</span>
          <span class="label">{when(a)}</span>
          <span class="label">{a['minutes']} min read</span>
        </div>
        </div>
        <figure class="opening">{plate(a['plate'], False, a['alt'])}{f"<figcaption>{inline(a['caption'])}</figcaption>" if a.get('caption') else ''}</figure>
        <div class="brief">
          <p class="label">In brief</p>
          <p>{inline(a['brief'])}</p>{f'''
          <p class="jump"><a class="button" href="#{a['jump'][1]}">{inline(a['jump'][0])}</a></p>''' if a.get('jump') else ''}
        </div>
      </div>
    </header>

    <div class="shell grid reading">
      <nav class="side contents" aria-labelledby="h-contents">
        <details>
          <summary class="label" id="h-contents">Contents</summary>
          <ol>
          {toc}
          </ol>
        </details>
      </nav>
      <div class="main">
{film(a)}        <div class="body">
{a['html']}
        </div>
{signup(wide=False)}        <section class="grounds" aria-labelledby="h-grounds">
          <h2 id="h-grounds">What this rests on</h2>
          <dl>
          {basis}
          </dl>
          <p>{f"{inline(a['disclosure'])} " if a.get('disclosure') else ''}<a href="/editorial-policy">Editorial policy</a></p>
        </section>
        <section class="sources" id="sources" aria-labelledby="h-sources">
          <h2 id="h-sources">Sources</h2>
          <ol class="refs">
          {refs}
          </ol>
          <p class="cite"><span class="label">Publication record</span>{record} Found an error? <a href="/about#contact">Tell us</a>.</p>
        </section>
      </div>
    </div>
  </article>
''' + (f'''
  <section class="chapter" aria-labelledby="h-related">
    <div class="shell">
      <h2 class="label" id="h-related">Read next</h2>
      {rows(near)}
      <p class="more">{same}<a href="/journal">All of the Journal</a></p>
    </div>
  </section>''' if near else '')
    return page(f'/journal/{a["slug"]}', f'{a.get("seo_title") or a["title_plain"]} | Agent Operator', a['description'], a['title_plain'], card,
                f'{a["title_plain"]}. Agent Operator Journal, {day(a["published"])}. {a["alt"]}', main, graph, 'article', extra, a['draft'], BANNER if a['draft'] else '')

def index(all_):
    url = f'{SITE}/journal'
    desc = 'Articles, guides and research on AI, robotics, infrastructure, business and everyday life, and on how people direct these systems and answer for them.'
    graph = [{'@type': 'Blog', '@id': f'{url}#journal', 'url': url, 'name': 'Agent Operator Journal', 'description': desc, 'inLanguage': 'en',
              'publisher': {'@id': ORG}, 'isPartOf': {'@id': WEB}, 'about': [c['name'] for c in CATS.values()],
              'blogPost': [{'@type': 'BlogPosting', 'author': {'@id': AUTHORS[a['author']]['id']}, '@id': f'{url}/{a["slug"]}#article', 'headline': a['title_plain'], 'url': f'{url}/{a["slug"]}', 'datePublished': str(a['published'])} for a in all_[:20]]}, crumbs(url)]
    if all_:
        a, rest, older = all_[0], all_[1:1+ROWS], all_[1+ROWS:]
        body = f'''  <section class="chapter listing" aria-labelledby="h-latest">
    <div class="shell">
      <h2 class="label" id="h-latest">Latest</h2>
      <article class="latest">
        <a class="thumb" href="/journal/{a['slug']}" tabindex="-1" aria-hidden="true">{plate(a['plate'], False)}</a>
        <div>
          <p class="label">{topic(a, True)}</p>
          <h3><a href="/journal/{a['slug']}">{inline(a['title'])}</a></h3>
          <p class="dek">{inline(a['dek'])}</p>
          <p class="meta">{a['type']} · {when(a)} · {a['minutes']} min read</p>
        </div>
      </article>
      {rows(rest) if rest else ''}
      {f'<p class="more"><a class="button" href="/journal/archive">All {len(all_)} articles</a></p>' if older else ''}
    </div>
  </section>'''
    else:
        body = '''  <section class="chapter" aria-labelledby="h-latest">
    <div class="shell grid">
      <div class="side"><h2 class="label" id="h-latest">First articles</h2></div>
      <div class="main">
        <p class="statement">The first articles are in editorial review. They build on work that is already here.</p>
        <ul class="links">
          <li><a href="/thesis"><span>The model is a commodity. The operator is not.</span><span class="label">Thesis</span></a></li>
          <li><a href="/methodology"><span>From intent to a result you can answer for</span><span class="label">Methodology</span></a></li>
          <li><a href="/practice"><span>The Agent Operator in practice</span><span class="label">Field record</span></a></li>
        </ul>
      </div>
    </div>
  </section>'''
    main = f'''  <header class="journal-hero">
    <div class="shell">
      <div>
        <p class="label">The Journal</p>
        <h1>The human side of intelligent <em>agents</em>.</h1>
        <p class="dek">Articles, guides and research on AI and the technology around it, from software, infrastructure and robotics to business and everyday life.</p>
      </div>
      <div class="art">{plate(PLATE, False, re.search(r'<title[^>]*>(.*?)</title>', (ROOT/'images'/'journal'/f'{PLATE}.svg').read_text('utf-8'))[1])}</div>
    </div>
  </header>

  {subject_bar(all_)}

{body}

{signup()}
  <section class="chapter" id="subjects" aria-labelledby="h-subjects">
    <div class="shell">
      <h2 class="journal-title" id="h-subjects">{NUM[len(CATS)]} subjects, one <em>perspective</em></h2>
      {subjects(all_)}
    </div>
  </section>

  <section class="chapter" id="direction" aria-labelledby="h-direction">
    <div class="shell grid">
      <div class="side"><h2 class="label" id="h-direction">Editorial direction</h2></div>
      <div class="main">
        <div class="prose">
          <p>The Journal covers AI and technology broadly. Its perspective is human agency and accountability: how people direct intelligent systems, benefit from them and answer for what they do.</p>
          <p>It is for founders, developers, business professionals and anyone starting to use agents at home. Every article says whether it rests on firsthand experience, independent evidence or argument, and its named author approves it before it is published.</p>
        </div>
        <p class="more"><a href="/editorial-policy">Editorial policy</a> <span aria-hidden="true">·</span> <a href="/journal/feed.xml">Follow by RSS</a></p>
      </div>
    </div>
  </section>'''
    return page('/journal', 'Journal: AI, Technology and Business | Agent Operator', desc, 'The human side of intelligent agents.', '/images/journal/social/journal.png',
                'The human side of intelligent agents. Agent Operator Journal, beside a drawing of an armillary sphere.', main, graph)

def topic_page(k, list_, all_):
    c, url = CATS[k], f'{SITE}/journal/topics/{k}'
    desc = f'{c["about"]} Articles and guides from the Agent Operator Journal.'
    graph = [{'@type': 'CollectionPage', '@id': f'{url}#page', 'url': url, 'name': c['name'], 'description': desc, 'inLanguage': 'en', 'isPartOf': {'@id': f'{SITE}/journal#journal'},
              'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i+1, 'url': f'{SITE}/journal/{a["slug"]}', 'name': a['title_plain']} for i, a in enumerate(list_)]}},
             crumbs(url, (c['name'], url))]
    main = f'''  <header class="list-hero">
    <div class="shell">
      <p class="label"><a href="/journal">Journal</a></p>
      <h1>{c['name']}</h1>
      <p class="dek">{c['about']}</p>
    </div>
  </header>

  {subject_bar(all_, k)}

  <section class="chapter listing" aria-label="Articles">
    <div class="shell">
      {rows(list_[:ROWS], 'h2')}
      {compact(list_[ROWS:])}
      <p class="more"><a href="/journal#subjects">All subjects</a></p>
    </div>
  </section>'''
    return page(f'/journal/topics/{k}', f'{c["name"]} | Agent Operator Journal', desc, c['name'], '/images/journal/social/journal.png', 'Agent Operator Journal.', main, graph)

def archive(all_):
    url = f'{SITE}/journal/archive'; desc = 'Every article, guide and field note published in the Agent Operator Journal, by year, newest first.'
    graph = [{'@type': 'CollectionPage', '@id': f'{url}#page', 'url': url, 'name': 'All articles', 'description': desc, 'inLanguage': 'en', 'isPartOf': {'@id': f'{SITE}/journal#journal'}}, crumbs(url, ('All articles', url))]
    main = f'''  <header class="list-hero">
    <div class="shell">
      <p class="label"><a href="/journal">Journal</a></p>
      <h1>All articles</h1>
    </div>
  </header>

  {subject_bar(all_, 'archive')}

  <section class="chapter listing" aria-label="Articles by year">
    <div class="shell">
      {compact(all_)}
    </div>
  </section>'''
    return page('/journal/archive', 'All Articles | Agent Operator Journal', desc, 'All articles', '/images/journal/social/journal.png', 'Agent Operator Journal.', main, graph)

def feed(all_):
    stamp = lambda d: format_datetime(dt.datetime(d.year, d.month, d.day, 12, tzinfo=dt.timezone.utc))
    full = lambda a: re.sub(r'(href|src)="(/[^"]*)"', rf'\1="{SITE}\2"', re.sub(r'href="#', f'href="{SITE}/journal/{a["slug"]}#', a['html'])).replace(']]>', ']]&gt;')
    items = ''.join(f'''
    <item>
      <title>{esc(a['title_plain'])}</title>
      <link>{SITE}/journal/{a['slug']}</link>
      <guid isPermaLink="true">{SITE}/journal/{a['slug']}</guid>
      <pubDate>{stamp(a['published'])}</pubDate>
      <dc:creator>{AUTHORS[a['author']]['name']}</dc:creator>
      <category>{esc(CATS[a['category']]['name'])}</category>
      <description>{esc(plain(a['dek']))}</description>
      <content:encoded><![CDATA[{full(a)}]]></content:encoded>
    </item>''' for a in all_[:30])
    built = f'\n    <lastBuildDate>{stamp(max(a["modified"] for a in all_))}</lastBuildDate>' if all_ else ''
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <channel>
    <title>Agent Operator Journal</title>
    <link>{SITE}/journal</link>
    <atom:link href="{SITE}/journal/feed.xml" rel="self" type="application/rss+xml"/>
    <description>Articles, guides and research on AI, robotics, infrastructure, business and everyday life, and on how people direct these systems and answer for them.</description>
    <language>en</language>{built}{items}
  </channel>
</rss>
'''

def between(file, name, text):
    """Replaces what lies between two markers, in a file that is otherwise edited by hand."""
    s = file.read_text('utf-8'); pat = rf'(<!-- {name} -->).*?([ \t]*<!-- /{name} -->)'
    if not re.search(pat, s, re.S): fail(f'{file.name}: markers for "{name}" are missing')
    file.write_text(re.sub(pat, lambda m: f'{m[1]}\n{text}{m[2]}', s, flags=re.S), 'utf-8')

def cards(jobs):
    if not jobs: return
    r = subprocess.run(['node', str(ROOT/'tools'/'journal-cards.js')], input=json.dumps(jobs), text=True)
    if r.returncode: fail('sharing images were not drawn; they need Node with Playwright')

def build(out, drafts=False, redraw=False):
    all_ = load(drafts); j = out/'journal'
    shutil.rmtree(j, ignore_errors=True); (j/'topics').mkdir(parents=True)
    for a in all_: (j/f'{a["slug"]}.html').write_text(article(a, all_), 'utf-8')
    live = [k for k in CATS if any(a['category'] == k for a in all_)]
    for k in live: (j/'topics'/f'{k}.html').write_text(topic_page(k, [a for a in all_ if a['category'] == k], all_), 'utf-8')
    if not live: (j/'topics').rmdir()
    long = len(all_) > 1+ROWS
    if long: (j/'archive.html').write_text(archive(all_), 'utf-8')
    (out/'journal.html').write_text(index(all_), 'utf-8'); (j/'feed.xml').write_text(feed(all_), 'utf-8')
    # lists elsewhere on the site
    urls = [('/journal', max([a['modified'] for a in all_], default=None), 'journal')] + [(f'/journal/{a["slug"]}', a['modified'], a['slug']) for a in all_] + [(f'/journal/topics/{k}', max(a['modified'] for a in all_ if a['category'] == k), None) for k in live] + ([('/journal/archive', max(a['modified'] for a in all_), None)] if long else [])
    between(out/'sitemap.xml', 'journal', ''.join(f'  <url>\n    <loc>{SITE}{u}</loc>\n' + (f'    <lastmod>{d}</lastmod>\n' if d else '') + (f'    <image:image><image:loc>{SITE}/images/journal/social/{i}.png</image:loc></image:image>\n' if i else '') + '  </url>\n' for u, d, i in urls))
    between(out/'llms.txt', 'journal', ''.join(f'- [{a["title_plain"]}]({SITE}/journal/{a["slug"]}): {a["description"]} {a["type"]}, {day(a["published"])}.\n' for a in all_) or 'No articles are published yet.\n')
    between(out/'index.html', 'journal', f'      {features(all_[:3])}\n' if all_ else '')
    between(out/'index.html', 'newsletter', signup()); between(out/'privacy.html', 'newsletter', POLICY if LIST else '')
    # sharing images: drawn once, or again with --cards
    social = out/'images'/'journal'/'social'; social.mkdir(parents=True, exist_ok=True)
    jobs = [dict(out=str(social/'journal.png'), title='The human side of intelligent *agents*.', label='The Journal', plate=PLATE, url='agentoperator.io/journal')]
    jobs += [dict(out=str(social/f'{a["slug"]}.png'), title=a['title'], label=CATS[a['category']]['name'], plate=a['plate'], url='agentoperator.io/journal', date=day(a['published'])) for a in all_]
    cards([x for x in jobs if redraw or not os.path.exists(x['out'])])
    for f in social.glob('*.png'):
        if str(f) not in {x['out'] for x in jobs}: f.unlink()
    broken(out)
    print(f'{len(all_)} article(s), {len(live)} subject page(s)' + (' with drafts' if drafts else ''))

def broken(out):
    """Every internal link and image on a Journal page has to exist, and so does every section it names."""
    seen = {}
    def ids(t):
        if t not in seen: seen[t] = set(re.findall(r'id="([^"]+)"', t.read_text('utf-8')))
        return seen[t]
    for f in [out/'journal.html', out/'index.html', *out.glob('journal/**/*.html')]:
        for u in set(re.findall(r'(?:href|src)="([/#][^"]*)"', f.read_text('utf-8'))):
            path, _, frag = u.partition('#'); t = f if not path else out/path.lstrip('/') if path != '/' else out/'index.html'
            if not t.is_file(): t = t.with_name(t.name+'.html')
            if not t.is_file(): fail(f'{f.name}: {u} does not exist')
            if frag and frag not in ids(t): fail(f'{f.name}: {u} names a section that does not exist')

def preview(serve=True, port=8000):
    out = ROOT/'.preview'; shutil.rmtree(out, ignore_errors=True)
    skip = shutil.ignore_patterns('.git', '.preview', '.vercel', 'tools', 'content', 'node_modules'); shutil.copytree(ROOT, out, ignore=skip)
    global LIST; LIST = LIST or 'preview-only'  # the forms can be seen before there is an account
    build(out, drafts=True)
    if not serve: return
    class Clean(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k): super().__init__(*a, directory=str(out), **k)
        def translate_path(self, p):
            t = super().translate_path(p); return t+'.html' if not os.path.isfile(t) and os.path.isfile(t.rstrip('/')+'.html') else t
        def log_message(self, *a): pass
    print(f'http://localhost:{port}/journal'); http.server.ThreadingHTTPServer(('127.0.0.1', port), Clean).serve_forever()

STARTER = '''---
title: A title, with one *emphasis*
description: One or two sentences for search results, between 70 and 165 characters, that say what the reader gets.
dek: One sentence under the title.
brief: The answer, for someone who reads nothing else.
category: {cat}
type: Guide
author: facundo-franco
plate: armillary
caption: What the drawing shows.
related: []
basis:
  firsthand: What the author did and observed, or leave this line out.
  research: Which kinds of sources, and their limits.
  argument: What is the author's own reading.
---

Open with the reader's problem.

## A section

A claim from a source.[^key]

::: practice
Something from the record, dated.
:::

[^key]: Author. "[Title](https://example.com)." Publisher, date.
'''
def new(slug):
    f = DRAFTS/f'{slug}.md'
    if f.exists() or (CONTENT/f.name).exists(): fail(f'{slug} already exists')
    f.write_text(STARTER.format(cat=next(iter(CATS))), 'utf-8'); print(f.relative_to(ROOT))

def approve(slug, by, date):
    f = DRAFTS/f'{slug}.md'
    if not f.exists(): fail(f'no draft called {slug}')
    a = read(f, True)
    if by != AUTHORS[a['author']]['name']: fail(f'only {AUTHORS[a["author"]]["name"]}, the named author, can approve this article')
    s = re.sub(r'^(published|approved_by|approved_on):.*\n', '', f.read_text('utf-8'), flags=re.M)
    s = s.replace('---\n', f'---\npublished: {date}\napproved_by: {by}\napproved_on: {dt.date.today()}\n', 1)
    (CONTENT/f.name).write_text(s, 'utf-8'); f.unlink(); print(f'{slug}: approved by {by}, to publish on {day(date)}. Now run: python3 tools/journal.py')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0]); p.add_argument('--cards', action='store_true', help='redraw every sharing image'); s = p.add_subparsers(dest='do')
    v = s.add_parser('preview'); v.add_argument('--no-serve', action='store_true'); v.add_argument('--port', type=int, default=8000)
    s.add_parser('new').add_argument('slug')
    q = s.add_parser('approve'); q.add_argument('slug'); q.add_argument('--by', required=True); q.add_argument('--date', type=dt.date.fromisoformat, default=dt.date.today())
    a = p.parse_args(); DRAFTS.mkdir(parents=True, exist_ok=True); CONTENT.mkdir(parents=True, exist_ok=True)
    if a.do == 'preview': preview(not a.no_serve, a.port)
    elif a.do == 'new': new(a.slug)
    elif a.do == 'approve': approve(a.slug, a.by, a.date)
    else: build(ROOT, redraw=a.cards)
