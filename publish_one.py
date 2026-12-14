"""Build one validated GitHub Pages artifact in public/ (Python 3.11+, no network).

Run after the standalone site generator, for example:
    GITHUB_REPOSITORY=owner/owner.github.io python3 publish_one.py kakobuy-guide
Use public/ as the upload-pages-artifact path. Never upload the source tree.
"""
import argparse
import html
import json
import os
import re
import tempfile
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
OWNER = 'jsss58959-eng'
VERIFY = ('google-site-verification', 'msvalidate.01')
GH_HOST = re.compile(r'[a-z0-9.-]+\.github\.io\b', re.I)
SITEMAP = '{http://www.sitemaps.org/schemas/sitemap/0.9}'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def target():
    repo = os.environ.get('GITHUB_REPOSITORY', '').lower()
    owner, _, name = repo.partition('/')
    require(len(owner) <= 39 and re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', owner)
            and name == owner + '.github.io',
            'GITHUB_REPOSITORY must be owner/owner.github.io, a Pages root repository.')
    return name


def verification(host):
    if host != OWNER + '.github.io':
        return {}
    source = ROOT / 'verification.json'
    require(source.is_file() and not source.is_symlink(), 'Missing verification.json for this owner.')
    data = json.loads(source.read_text(encoding='utf-8-sig'))
    require(isinstance(data, dict) and all(isinstance(data.get(k), str) and
            re.fullmatch(r'[A-Za-z0-9_=-]+', data[k]) for k in VERIFY),
            'Expected two public search verification tags in verification.json.')
    return {k: data[k] for k in VERIFY}


def css_urls(code):
    for m in re.finditer(r"""url\(\s*(['"]?)(.*?)\1\s*\)""", code, re.I):
        yield m[2]


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids, self.links, self.assets = set(), [], []
        self.meta, self.schema, self.capture = defaultdict(list), [], False
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if a.get('id'):
            self.ids.add(a['id'])
        if tag == 'meta':
            key = (a.get('name') or a.get('property', '')).lower()
            self.meta[key].append(a.get('content', ''))
        if tag == 'a':
            self.links.append(a)
        elif tag == 'link' and 'canonical' in a.get('rel', '').lower().split():
            self.meta['canonical'].append(a.get('href', ''))
        elif 'href' in a:
            self.assets.append(a['href'])
        if 'src' in a:
            self.assets.append(a['src'])
        self.assets.extend(css_urls(a.get('style', '')))
        if tag == 'script' and a.get('type') == 'application/ld+json':
            self.capture = True
            self.schema.append('')

    def handle_data(self, code):
        if self.capture:
            self.schema[-1] += code

    def handle_endtag(self, tag):
        if tag == 'script':
            self.capture = False


def audit(stage, files, articles, host, tags):
    base = 'https://' + host + '/'
    urls = {p: base + p.removesuffix('index.html') for p in articles | {'index.html'}}
    pages = {p: Page((stage / p).read_text('utf-8')) for p in files if p.endswith('.html')}
    tree = ET.parse(stage / 'sitemap.xml').getroot()
    locs = [e.text for e in tree.findall(f'{SITEMAP}url/{SITEMAP}loc')]
    require(tree.tag == SITEMAP + 'urlset' and len(tree) == 4 and
            Counter(locs) == Counter(urls.values()), 'Expected exactly four canonical URLs in sitemap.xml.')
    robots = (stage / 'robots.txt').read_text('utf-8').strip()
    require(robots.splitlines() == ['User-agent: *', 'Allow: /', 'Sitemap: ' + base + 'sitemap.xml'],
            'robots.txt must allow crawling and refer to this site’s sitemap.')

    def resolve(path, raw, link=None):
        u = urlsplit(urljoin(base + path, raw))
        require(raw.strip() and u.scheme == 'https' and u.hostname, f'{path}: invalid URL.')
        if u.netloc != host:
            require(link and link.get('target') == '_blank' and link.get('rel') == 'noopener nofollow',
                    f'{path}: external asset or invalid outbound link attributes.')
            return None
        dest = unquote(u.path).removeprefix('/')
        if not dest or dest.endswith('/'):
            dest += 'index.html'
        require(dest in files and not u.query, f'{path}: broken local URL or dynamic route.')
        if u.fragment and dest in pages:
            require(unquote(u.fragment) in pages[dest].ids, f'{path}: missing fragment in {dest}.')
        return dest

    for ref in css_urls((stage / 'assets/style.css').read_text('utf-8')):
        resolve('assets/style.css', ref)
    for p, page in pages.items():
        meta = page.meta
        for k in VERIFY:
            expected = [tags[k]] if p == 'index.html' and k in tags else []
            require(meta[k] == expected, f'{p}: unexpected or missing verification tag.')
        linked = {resolve(p, a.get('href', ''), a) for a in page.links}
        assets = {resolve(p, u) for u in page.assets}
        if p == '404.html':
            require('index.html' in linked and 'noindex' in meta['robots'], '404 must link home and be noindex.')
            continue
        require({'assets/app.js', 'assets/style.css', 'assets/mark.svg'} <= assets,
                f'{p}: missing stylesheet, script or icon link.')
        require((articles | {'index.html'}) - {p} <= linked, f'{p}: missing homepage or article link.')
        require(meta['canonical'] == meta['og:url'] == [urls[p]] and
                not re.search(r'\b(?:noindex|none)\b', ' '.join(meta['robots']), re.I),
                f'{p}: wrong canonical, og:url or robots directive.')
        require(len(page.schema) == 1, f'{p}: expected one JSON-LD graph.')
        data = json.loads(page.schema[0])
        require(data.get('@context') == 'https://schema.org', f'{p}: invalid schema context.')
        nodes = {n['@type']: n for n in data['@graph']}
        site = nodes['WebSite']
        obj = nodes['Article' if p in articles else 'WebPage']
        require(site['url'] == base and site['@id'] == obj['isPartOf']['@id'] == base + '#website'
                and obj['url'] == urls[p] and meta['og:image'] == [obj['image']]
                and obj['image'].startswith(base + 'assets/'), f'{p}: inconsistent JSON-LD.')
        resolve(p, obj['image'])
        if p in articles:
            trail = nodes['BreadcrumbList']['itemListElement']
            require(obj['headline'] and [i['item'] for i in trail] == [base, urls[p]],
                    f'{p}: invalid article headline or breadcrumb URLs.')


def publish(site_id):
    host = target()
    require(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*-(guide|spreadsheet)', site_id),
            'Site ID must be a generated lowercase slug ending in -guide or -spreadsheet.')
    old = site_id + '.github.io'
    source = ROOT / 'release' / 'sites' / old
    require(source.is_dir() and source.resolve() == source, 'Unknown or unsafe site ID.')
    tags = verification(host)
    entries = list(source.rglob('*'))
    require(not any(p.is_symlink() for p in entries), 'Symlinks are not deployable.')
    files = {p.relative_to(source).as_posix() for p in entries if p.is_file()}
    articles = {f for f in files if re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*/index\.html', f)}
    sheet = site_id.endswith('-spreadsheet')
    hero = 'london.webp' if sheet else 'skyline.webp'
    assets = {hero, 'app.js', 'style.css', 'mark.svg', 'wardrobe.webp', 'fonts.txt',
              'body.woff', 'strong.woff', 'display.woff'}
    expected = {'index.html', '404.html', 'sitemap.xml', 'robots.txt'} | articles | {'assets/' + a for a in assets}
    if sheet:
        expected.add('example.csv')
    require(len(articles) == 3 and files - {'.nojekyll'} == expected,
            'Incomplete site or unexpected file. Rebuild the standalone sites first.')
    public = ROOT / 'public'
    require(not public.is_symlink() and (not public.exists() or public.is_dir()), 'Unsafe public/ path.')
    with tempfile.TemporaryDirectory(dir=ROOT, prefix='.publish-') as tmp:
        stage = Path(tmp) / 'new'
        stage.mkdir()
        for f in sorted(files):
            dest = stage / f
            dest.parent.mkdir(parents=True, exist_ok=True)
            raw = (source / f).read_bytes()
            require(raw or f == '.nojekyll', f'{f}: empty file.')
            if f.endswith('.woff'):
                require(raw.startswith(b'wOFF'), f'{f}: invalid font.')
            elif f.endswith('.webp'):
                require(raw[:4] == b'RIFF' and raw[8:12] == b'WEBP', f'{f}: invalid image.')
            else:
                text = raw.decode('utf-8')
                require(not any(k in text.lower() for k in VERIFY), f'{f}: source contains a verification tag.')
                text = text.replace(old, host)
                if f == 'index.html' and tags:
                    insert = ''.join(f'<meta name="{k}" content="{html.escape(v)}">' for k, v in tags.items())
                    text = text.replace('</head>', insert + '</head>', 1)
                require(all(s == host for s in GH_HOST.findall(unquote(text))),
                        f'{f}: another github.io hostname remains.')
                raw = text.encode('utf-8')
            dest.write_bytes(raw)
        (stage / '.nojekyll').touch()
        audit(stage, files, articles, host, tags)
        backup = Path(tmp) / 'previous'
        if public.is_dir():
            public.rename(backup)
        try:
            stage.rename(public)
        except OSError:
            if backup.exists():
                backup.rename(public)
            raise
    print(f'Validated {site_id}: 4 sitemap URLs for https://{host}/. Artifact ready in public/.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site_id', help='e.g. kakobuy-guide')
    try:
        publish(parser.parse_args().site_id)
    except (ValueError, OSError, ET.ParseError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(1, f'Build failed: {exc}\n')
