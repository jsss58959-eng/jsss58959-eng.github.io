"""Offline audit of the finished GitHub Pages tree. Run with python3 test.py."""
import json
import re
import sys
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from statistics import median
from urllib.parse import urljoin, urlsplit, unquote
from xml.etree import ElementTree as ET

DIST = Path(__file__).resolve().parent / 'dist'
PLATFORMS = """kakobuy oopbuy hipobuy sugargoo superbuy cssbuy orientdig eastmallbuy
hubbuycn lovegobuy joyagoo usfans gtbuy fishgoo cnshopper itaobuy litbuy vigorbuy
ossbuy rizzitgo tigbuy bbdbuy loongbuy ponybuy hoobuy basetao boonbuy fansbuy
wheebuy lolobuy pikobuy dgobuy zentbuy""".split()
HOMES = {name + suffix + '/' for name in PLATFORMS for suffix in ('', '-spreadsheet')}
SHOP = 'https://litbuycn.com/'
CATEGORIES = ('Shoes', 'Hoodies/Sweaters', 'T-Shirts', 'Jackets', 'Pants/Shorts',
              'Headwear', 'Sets', 'underwear/underpants', 'Jersey', 'Accessories')
TARGETS = {'buy spreadsheet': SHOP, 'View spreadsheet': SHOP}
for i, label in enumerate(CATEGORIES, 911):
    TARGETS[label] = SHOP + ('category-911-Shoes.html' if i == 911 else f'search-{i}/name/Shoes.html')


def norm(text):
    return ' '.join(text.split()).casefold()


def css_urls(code):
    code = re.sub(r'/\*.*?\*/', '', code, flags=re.S)
    for match in re.finditer(r'''url\(\s*(['"]?)(.*?)\1\s*\)''', code, re.I | re.S):
        yield match.group(2)


class Document(HTMLParser):
    """Extract links, metadata and only the paragraphs inside article sections."""
    def __init__(self, path):
        super().__init__()
        self.meta = defaultdict(list)
        self.links, self.files, self.ids = [], [], set()
        self.depth = Counter()
        self.link = self.capture = None
        self.sections = []
        self.feed(path.read_text(encoding='utf-8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if a.get('id'):
            self.ids.add(a['id'])
        if tag in ('head', 'article', 'section', 'p', 'svg'):
            self.depth[tag] += 1
        if tag == 'section' and self.depth['article']:
            self.sections.append([])
        if tag == 'meta':
            self.meta[a.get('name', '').lower()].append(a.get('content', ''))
            if a.get('property') == 'og:image':
                self.files.append(a.get('content', ''))
        if tag == 'link':
            if 'canonical' in a.get('rel', '').lower().split():
                self.meta['canonical'].append(a.get('href', ''))
            elif a.get('href'):
                self.files.append(a['href'])
        if (tag in ('h1', 'style') or
                (tag == 'title' and self.depth['head'] and not self.depth['svg']) or
                (tag == 'script' and a.get('type') == 'application/ld+json')):
            self.capture = tag
            self.meta[tag].append('')
        if tag == 'a':
            self.link = a
            self.link['text'] = ''
            self.links.append(a)
        for key in ('src', 'poster'):
            if key in a:
                self.files.append(a[key])
        if a.get('srcset') and 'data:' not in a['srcset']:
            self.files.extend(item.split()[0] for item in a['srcset'].split(',') if item.strip())
        if 'style' in a:
            self.files.extend(css_urls(a['style']))

    def handle_data(self, text):
        if self.capture:
            self.meta[self.capture][-1] += text
        if self.link is not None and not self.depth['svg']:
            self.link['text'] += text
        if self.sections and self.depth['article'] and self.depth['section'] and self.depth['p']:
            self.sections[-1].append(text)

    def handle_endtag(self, tag):
        if tag == self.capture:
            self.capture = None
        if tag == 'a':
            self.link = None
        if tag == 'p' and self.sections and self.depth['article'] and self.depth['section']:
            self.sections[-1].append(' ')
        if self.depth[tag]:
            self.depth[tag] -= 1


def main():
    docs = {p.relative_to(DIST).as_posix().removesuffix('index.html'): Document(p)
            for p in sorted(DIST.rglob('index.html'))}
    if '' not in docs or not docs[''].meta['canonical']:
        sys.exit('Build missing dist/index.html or its canonical URL.')
    base = docs[''].meta['canonical'][0]
    origin = urlsplit(base)
    if origin.scheme != 'https' or not origin.hostname or not base.endswith('/') or origin.query or origin.fragment:
        sys.exit('The directory canonical must be an absolute HTTPS URL ending in /.')
    groups = {h: {p for p in docs if p.startswith(h) and p.count('/') == 2} for h in HOMES}
    articles = set().union(*groups.values())
    errors = []
    if len(docs) != 265:
        errors.append(f'Expected 265 pages, found {len(docs)}')
    for h, pages in sorted(groups.items()):
        if h not in docs:
            errors.append(f'Missing site home {h}')
        if len(pages) != 3:
            errors.append(f'{h} expected 3 articles, found {len(pages)}')
    for p in sorted(set(docs) - HOMES - articles - {''}):
        errors.append(f'Unexpected route {p}')

    def sitemap(route, expected):
        path = DIST / route / 'sitemap.xml'
        try:
            tree = ET.parse(path).getroot()
        except (OSError, ET.ParseError) as exc:
            errors.append(f'/{route}sitemap.xml: {exc}')
            return
        kind = tree.tag.split('}')[-1]
        if kind == 'sitemapindex' and not route:
            expected = {h + 'sitemap.xml' for h in HOMES}
            node = 'sitemap'
        elif kind == 'urlset':
            node = 'url'
        else:
            errors.append(f'/{route}sitemap.xml unexpected root {kind}')
            return
        values = [(e.text or '').strip() for e in tree.findall(f'./{{*}}{node}/{{*}}loc')]
        if Counter(values) != Counter(base + p for p in expected):
            errors.append(f'/{route}sitemap.xml expected {len(expected)} canonical entries, got {len(values)}. Check missing, repeated or extra URLs.')

    sitemap('', set(docs))
    for h, pages in sorted(groups.items()):
        sitemap(h, pages | {h})
    metadata, lengths, linked = {}, [], defaultdict(set)
    external = checked = 0

    def validate(route, raw, link=None):
        nonlocal external, checked
        checked += 1
        if not raw.strip():
            errors.append(f'/{route} empty URL')
            return
        uri = urlsplit(urljoin(base + route, raw))
        if uri.scheme == 'data' and link is None:
            return
        if uri.scheme not in ('http', 'https'):
            errors.append(f'/{route} unsupported URL scheme in {raw[:65]}')
            return
        if uri.netloc != origin.netloc or uri.scheme != origin.scheme:
            if link is not None:
                external += 1
                if link.get('target') != '_blank' or link.get('rel') != 'noopener nofollow':
                    errors.append(f'/{route} invalid target/rel for {raw}')
            return
        if not uri.path.startswith(origin.path):
            errors.append(f'/{route} URL outside project root {raw}')
            return
        path = unquote(uri.path[len(origin.path):]).removesuffix('index.html')
        if '..' in path.split('/') or path.startswith('/') or (path not in docs and not (DIST / path).is_file()):
            errors.append(f'/{route} broken local URL {raw}')
        if path in docs and uri.fragment and unquote(uri.fragment) not in docs[path].ids:
            errors.append(f'/{route} missing anchor {raw}')
        if link is not None:
            linked[route].add(path)

    for route, doc in docs.items():
        for key in ('title', 'description', 'h1', 'viewport'):
            values = doc.meta[key]
            if len(values) != 1 or not norm(values[0]):
                errors.append(f'/{route} expected one nonempty {key}')
            elif key in ('title', 'description'):
                prev = metadata.setdefault((key, norm(values[0])), route)
                if prev != route:
                    errors.append(f'/{route} duplicates {key} of /{prev}')
        if doc.meta['canonical'] != [base + route]:
            errors.append(f'/{route} incorrect canonical {doc.meta["canonical"]}')
        if any(re.search(r'\b(noindex|none)\b', v, re.I) for v in doc.meta['robots']):
            errors.append(f'/{route} blocks indexing')
        if not doc.meta['script']:
            errors.append(f'/{route} missing JSON-LD')
        for raw in doc.meta['script']:
            try:
                schema = json.loads(raw)
                if not isinstance(schema, (dict, list)) or not schema:
                    errors.append(f'/{route} empty JSON-LD')
            except ValueError as exc:
                errors.append(f'/{route} invalid JSON-LD ({exc})')
        matches = Counter()
        for a in doc.links:
            href = a.get('href', '')
            validate(route, href, a)
            if route in HOMES:
                text = norm(a['text']).strip(' ↗→↑↓›+')
                aria = norm(a.get('aria-label', ''))
                for label, target in TARGETS.items():
                    token = norm(label)
                    if token in (text, aria) or (href == target and (token in text or token in aria)):
                        if href != target:
                            errors.append(f'/{route} target mismatch for {label}: {href}')
                        else:
                            matches[label] += 1
        if route in HOMES:
            for label in TARGETS:
                needed = 2 if label in CATEGORIES else 1
                if matches[label] < needed:
                    errors.append(f'/{route} {label}: expected at least {needed} links, got {matches[label]}')
            for article in sorted(groups[route] - linked[route]):
                errors.append(f'/{route} missing link to {article}')
        if route in articles:
            home = route.split('/')[0] + '/'
            if home not in linked[route]:
                errors.append(f'/{route} missing backlink to {home}')
            parts = [' '.join(''.join(section).split()) for section in doc.sections]
            parts = [s for s in parts if s]
            if len(parts) != 3:
                print(f'Warning: /{route} found {len(parts)} article sections with paragraphs')
            length = len(' '.join(parts))
            lengths.append(length)
            if not 1280 <= length <= 1720:
                print(f'Warning: /{route} has {length} body characters')
        for src in doc.files:
            validate(route, src)
        for style in doc.meta['style']:
            for src in css_urls(style):
                validate(route, src)
    for h in sorted(HOMES - linked['']):
        errors.append(f'Root directory missing link to {h}')
    for css in DIST.rglob('*.css'):
        for src in css_urls(css.read_text(encoding='utf-8')):
            validate(css.relative_to(DIST).as_posix(), src)
    if lengths:
        print(f'{len(lengths)} articles, body characters min/median/max: '
              f'{min(lengths)}/{median(lengths):g}/{max(lengths)}')
    print(f'{len(docs)} pages, {len(HOMES & docs.keys())} site homes, '
          f'{len(list(DIST.rglob("sitemap.xml")))} sitemaps, {checked} references, '
          f'{external} external links (markup only)')
    if errors:
        print(*errors[:25], sep='\n', file=sys.stderr)
        sys.exit(f'Audit failed with {len(errors)} errors')
    print('Static audit passed.')


if __name__ == '__main__':
    main()
