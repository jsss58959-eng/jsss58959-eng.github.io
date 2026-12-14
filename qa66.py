"""Audit the 66 standalone Pages folders without changing files or accessing a network.

    python3 qa66.py release/sites

Requires Python 3.9+. Exit status 0 means all static checks passed.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from statistics import median
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

PLATFORMS = """kakobuy oopbuy hipobuy sugargoo superbuy cssbuy orientdig eastmallbuy
hubbuycn lovegobuy joyagoo usfans gtbuy fishgoo cnshopper itaobuy litbuy vigorbuy
ossbuy rizzitgo tigbuy bbdbuy loongbuy ponybuy hoobuy basetao boonbuy fansbuy
wheebuy lolobuy pikobuy dgobuy zentbuy""".split()
HOSTS = {f'{p}-{k}.github.io' for p in PLATFORMS for k in ('guide', 'spreadsheet')}
SHOP = 'https://litbuycn.com/'
BUTTONS = {'buy spreadsheet': SHOP, 'View spreadsheet': SHOP}
CATS = ('Shoes', 'Hoodies/Sweaters', 'T-Shirts', 'Jackets', 'Pants/Shorts',
        'Headwear', 'Sets', 'underwear/underpants', 'Jersey', 'Accessories')
TARGETS = dict(BUTTONS)
for n, label in enumerate(CATS, 911):
    TARGETS[label] = SHOP + ('category-911-Shoes.html' if n == 911 else f'search-{n}/name/Shoes.html')
LEGACY = re.compile(r'jsss58959-eng\.github\.io|sites\.google\.com|[\w-]+\.chatgpt\.site\b|'
                    r'google-site-verification|msvalidate\.01|BingSiteAuth\.xml|'
                    r'google[0-9a-f]{8,}\.html|verification\.json', re.I)
XML = '{http://www.sitemaps.org/schemas/sitemap/0.9}'


def clean(s):
    return ' '.join(s.split())


def css_refs(s):
    s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
    for m in re.finditer(r'''(?:url\(\s*|@import\s+)(?:"([^"]+)"|'([^']+)'|([^\s)'";]+))''', s, re.I):
        if not m[3] or not m[3].lower().startswith('url('):
            yield m[1] or m[2] or m[3]


class Page(HTMLParser):
    def __init__(self, code):
        super().__init__()
        self.meta, self.depth, self.ids = defaultdict(list), Counter(), Counter()
        self.refs, self.links, self.sections = [], [], []
        self.capture = self.link = None
        self.feed(code)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        self.depth[tag] += 1
        if a.get('id'):
            self.ids[a['id']] += 1
        if tag == 'meta':
            key = (a.get('name') or a.get('property', '')).lower()
            self.meta[key].append(a.get('content', ''))
            if key in ('og:image', 'twitter:image'):
                self.refs.append(a.get('content', ''))
        if tag == 'link' and 'canonical' in a.get('rel', '').lower().split():
            self.meta['canonical'].append(a.get('href', ''))
        elif tag in ('a', 'area'):
            a['text'] = ''
            a['area'] = ('menu' if self.depth['details'] else
                         'sheet' if self.depth['dialog'] else 'body')
            self.links.append(a)
            if tag == 'a':
                self.link = a
        elif 'href' in a:
            self.refs.append(a['href'])
        for k in ('src', 'poster', 'action'):
            if k in a:
                self.refs.append(a[k])
        if 'srcset' in a and 'data:' not in a['srcset']:
            self.refs.extend(x.split()[0] for x in a['srcset'].split(',') if x.strip())
        self.refs.extend(css_refs(a.get('style', '')))
        if (tag in ('h1', 'style') or (tag == 'title' and not self.depth['svg']) or
                (tag == 'script' and a.get('type', '').lower() == 'application/ld+json')):
            self.capture = tag
            self.meta[tag].append('')
        if tag == 'section' and self.depth['article']:
            self.sections.append([])

    def handle_data(self, s):
        if self.capture:
            self.meta[self.capture][-1] += s
        if self.link is not None and not self.depth['svg']:
            self.link['text'] += s
        if self.sections and all(self.depth[k] for k in ('article', 'section', 'p')):
            self.sections[-1].append(s)

    def handle_endtag(self, tag):
        if self.capture == tag:
            self.capture = None
        if tag == 'a':
            self.link = None
        if tag == 'p' and self.sections and self.depth['article']:
            self.sections[-1].append(' ')
        self.depth[tag] -= 1


class Audit:
    def __init__(self):
        self.errors, self.lengths, self.unique = [], [], {}
        self.totals = Counter()

    def site(self, root):
        host, base = root.name, 'https://' + root.name + '/'
        pages, files, raw = {}, set(), {}
        self.totals['sites'] += 1

        def fail(path, message):
            self.errors.append(f'{host}/{path}: {message}')

        for f in sorted(root.rglob('*')):
            path = f.relative_to(root).as_posix()
            if f.is_symlink():
                fail(path, 'symlink is not a standalone file')
                continue
            if not f.is_file():
                continue
            files.add(path)
            if not f.stat().st_size and path != '.nojekyll':
                fail(path, 'empty file')
            if LEGACY.search(path):
                fail(path, 'legacy hostname or verification file')
            if f.suffix.lower() in {'.woff', '.woff2', '.webp', '.png', '.jpg', '.jpeg', '.gif', '.ico'}:
                continue
            code = raw[path] = f.read_text('utf-8-sig')
            if LEGACY.search(unquote(code)):
                fail(path, 'legacy hostname or webmaster verification marker')
            if f.suffix == '.html':
                pages[path] = Page(code)

        missing = {'index.html', '404.html', 'robots.txt', 'sitemap.xml'} - files
        if missing:
            fail('', 'missing ' + ', '.join(sorted(missing)))
        if not any(f.startswith('assets/') for f in files):
            fail('', 'missing assets directory')
        articles = {p for p in pages if re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*/index\.html', p)}
        if len(articles) != 3 or set(pages) - articles - {'index.html', '404.html'}:
            fail('', 'expected a homepage, exactly three article folders and a 404 page')
        urls = {p: base + p.removesuffix('index.html') for p in articles | {'index.html'}}
        self.totals['indexable pages'] += len(urls.keys() & pages.keys())
        self.totals['404 pages'] += int('404.html' in pages)

        if 'sitemap.xml' in raw:
            try:
                tree = ET.fromstring(raw['sitemap.xml'])
                entries = tree.findall(XML + 'url')
                locations = [(e.findtext(XML + 'loc') or '').strip() for e in entries]
                if tree.tag != XML + 'urlset' or len(tree) != 4 or Counter(locations) != Counter(urls.values()):
                    fail('sitemap.xml', 'must contain the four distinct canonical URLs of this host')
                else:
                    self.totals['sitemaps'] += 1
            except ET.ParseError as exc:
                fail('sitemap.xml', str(exc))
        robots = raw.get('robots.txt', '')
        maps = re.findall(r'^\s*Sitemap:\s*(\S+)', robots, re.I | re.M)
        if maps != [base + 'sitemap.xml'] or not re.search(r'^\s*User-agent:\s*\*', robots, re.I | re.M):
            fail('robots.txt', 'expected a wildcard group and exactly one own-host sitemap')
        if re.search(r'^[ \t]*Disallow:[ \t]*(?!#)[^\s#]', robots, re.I | re.M):
            fail('robots.txt', 'unexpected crawl exclusion')

        def check(path, href, link=None):
            self.totals['references'] += 1
            try:
                u = urlsplit(urljoin(base + path, href))
            except ValueError:
                fail(path, f'invalid URL {href!r}')
                return
            if u.scheme == 'data' and link is None:
                return
            if not href.strip() or u.scheme not in ('http', 'https') or not u.hostname:
                fail(path, f'empty or unsupported URL {href[:100]!r}')
                return
            if u.netloc != host:
                if link is not None:
                    self.totals['external links'] += 1
                    if link.get('target') != '_blank' or link.get('rel') != 'noopener nofollow':
                        fail(path, f'external link has wrong target or rel: {href}')
                elif u.hostname.endswith('.github.io'):
                    fail(path, f'asset hosted on another site: {href}')
                return
            if u.scheme != 'https' or '\\' in href:
                fail(path, f'invalid local URL: {href}')
            resolved = unquote(u.path).removeprefix('/')
            if not resolved or resolved.endswith('/'):
                resolved += 'index.html'
            if resolved not in files:
                fail(path, f'broken local URL {href!r}')
            elif resolved in pages and u.fragment and unquote(u.fragment) not in pages[resolved].ids:
                fail(path, f'missing fragment in {href!r}')
            return resolved

        for path, code in raw.items():
            if path.endswith('.css'):
                for ref in css_refs(code):
                    check(path, ref)
        for path, page in pages.items():
            meta, links, matches = page.meta, set(), Counter()
            for tag, count in page.ids.items():
                if count > 1:
                    fail(path, f'duplicate id {tag!r}')
            for ref in page.refs:
                check(path, ref)
            for block in meta['style']:
                for ref in css_refs(block):
                    check(path, ref)
            for a in page.links:
                href = a.get('href', '')
                dest = check(path, href, a)
                if dest:
                    links.add(dest)
                label = clean(a['text'] or a.get('aria-label', '')).strip(' ↗→↑↓›+')
                if label in TARGETS:
                    if href != TARGETS[label]:
                        fail(path, f'wrong target for {label}: {href!r}')
                    matches[label, a['area']] += 1
                elif href in TARGETS.values():
                    fail(path, f'unexpected label {label!r} for {href}')
            if path == '404.html':
                if 'index.html' not in links or 'noindex' not in ' '.join(meta['robots']).lower():
                    fail(path, '404 needs noindex and a link home')
                continue
            if path not in urls:
                continue
            if path == 'index.html':
                for label in BUTTONS:
                    if matches[label, 'body'] != 1:
                        fail(path, f'expected one homepage button named {label!r}')
                if not articles <= links:
                    fail(path, 'missing links to ' + ', '.join(sorted(articles - links)))
            for area in (('body', 'menu', 'sheet') if path == 'index.html' else ('menu', 'sheet')):
                wrong = [c for c in CATS if matches[c, area] != 1]
                if wrong:
                    fail(path, f'absent or repeated {area} categories: ' + ', '.join(wrong))
            if path in articles:
                if 'index.html' not in links or not (articles - {path}) <= links:
                    fail(path, 'missing homepage backlink or sibling article link')
                parts = [clean(''.join(s)) for s in page.sections]
                size = len(' '.join(parts))
                self.lengths.append(size)
                if len(parts) != 3 or not all(parts) or not 1350 <= size <= 1650:
                    fail(path, f'expected three sections and about 1500 body characters, got {len(parts)} and {size}')
            for key in ('title', 'description', 'h1', 'viewport'):
                if len(meta[key]) != 1 or not clean(meta[key][0]):
                    fail(path, f'expected one nonempty {key}')
                elif key in ('title', 'description'):
                    loc = host + '/' + path
                    previous = self.unique.setdefault((key, clean(meta[key][0]).casefold()), loc)
                    if previous != loc:
                        fail(path, f'duplicates {key} of {previous}')
            if meta['canonical'] != [urls[path]] or meta['og:url'] != [urls[path]]:
                fail(path, 'canonical or og:url does not match ' + urls[path])
            if re.search(r'\b(noindex|none)\b', ' '.join(meta['robots']), re.I):
                fail(path, 'indexing is blocked')
            try:
                nodes = []
                for data in meta['script']:
                    schema = json.loads(data)
                    if schema.get('@context', '').rstrip('/') != 'https://schema.org':
                        fail(path, 'expected Schema.org JSON-LD context')
                    nodes.extend(schema.get('@graph', [schema]))
                types = {n['@type']: n for n in nodes}
                if types['WebSite']['url'] != base:
                    fail(path, 'wrong WebSite URL')
                obj = types['Article' if path in articles else 'WebPage']
                if obj['url'] != urls[path] or obj['description'] != meta['description'][0]:
                    fail(path, 'JSON-LD does not match page metadata')
                if obj['isPartOf']['@id'] != types['WebSite']['@id']:
                    fail(path, 'JSON-LD WebSite reference mismatch')
                if obj.get('image'):
                    check(path, obj['image'])
                if path in articles:
                    if clean(obj['headline']) != clean(meta['h1'][0]):
                        fail(path, 'Article headline does not match H1')
                    trail = types['BreadcrumbList']['itemListElement']
                    if [(i['position'], i['item']) for i in trail] != [(1, base), (2, urls[path])]:
                        fail(path, 'incorrect article breadcrumbs')
                self.totals['JSON-LD pages'] += 1
            except (KeyError, IndexError, ValueError, TypeError, AttributeError) as exc:
                fail(path, 'invalid or incomplete JSON-LD: ' + str(exc))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sites', type=Path, help='directory containing 66 *.github.io folders')
    root = parser.parse_args().sites
    if not root.is_dir():
        parser.error(f'not a directory: {root}')
    audit = Audit()
    found = {p.name for p in root.iterdir() if p.is_dir() and not p.is_symlink()}
    for name in sorted(HOSTS - found):
        audit.errors.append('Missing site: ' + name)
    for name in sorted(found - HOSTS):
        audit.errors.append('Unexpected folder: ' + name)
    for host in sorted(HOSTS & found):
        try:
            audit.site(root / host)
        except (OSError, UnicodeError) as exc:
            audit.errors.append(f'{host}: {exc}')
    print(', '.join(f'{v} {k}' for k, v in audit.totals.items()))
    if audit.lengths:
        a = audit.lengths
        print(f'{len(a)} articles, body characters min/median/max: {min(a)}/{median(a):g}/{max(a)}')
    if audit.errors:
        for error in audit.errors[:60]:
            print(error, file=sys.stderr)
        sys.exit(f'FAIL: {len(audit.errors)} errors')
    print('PASS: static files and markup only. No remote availability or index status was tested.')


if __name__ == '__main__':
    main()
