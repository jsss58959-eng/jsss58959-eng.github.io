"""Build one directory and 66 static sites using only the Python standard library."""
import base64, csv, html, io, json, os, re, shutil
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape as xml_escape

os.chdir(Path(__file__).resolve().parent)
OUT = Path('dist')
OUT.mkdir(exist_ok=True)
ORIGIN = os.environ.get('SITE_URL', 'https://jsss58959-eng.github.io').rstrip('/')
assert ORIGIN.startswith('https://') and not urlparse(ORIGIN).path
HOST = 'https://litbuycn.com/'
categories = ['Shoes','Hoodies/Sweaters','T-Shirts','Jackets','Pants/Shorts','Headwear','Sets','underwear/underpants','Jersey','Accessories']
links = [HOST+'category-911-Shoes.html']+[HOST+f'search-{n}/name/Shoes.html' for n in range(912,921)]
records = json.loads(Path('content.json').read_text(encoding='utf-8'))
assert len(records)==33
def save(name, value):
    f=OUT/name
    f.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value,bytes):
        f.write_bytes(value)
    else:
        f.write_text(value, encoding='utf-8')
if Path('assets.json').exists():
    for name,encoded in json.loads(Path('assets.json').read_text()).items():
        assert re.fullmatch('[a-z]+[.](woff|webp|svg|txt)',name)
        save('assets/'+name,base64.b64decode(''.join(encoded),validate=True))
for file in ['style.css','app.js']:
    shutil.copy(file,OUT/'assets'/file)
e=html.escape
icons={
'arrow':'M5 12h14m-6-6 6 6-6 6',
'back':'M19 12H5m6-6-6 6 6 6',
'up':'M5 19 19 5M6 5h13v13',
'down':'m6 9 6 6 6-6',
'search':'M17 17l5 5M19 10.5a8.5 8.5 0 1 1-17 0 8.5 8.5 0 0 1 17 0',
'bag':'M4 7h16l1 14H3L4 7ZM8 10V6a4 4 0 1 1 8 0v4',
'grid':'M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z',
'sheet':'M3 3h18v18H3zM3 9h18M3 15h18M9 3v18M15 3v18',
'book':'M12 6C8 3 5 3 2 4v15c3-1 6-1 10 2 4-3 7-3 10-2V4c-3-1-6-1-10 2v15',
'menu':'M3 6h18M3 12h18M3 18h18',
'close':'M5 5l14 14M19 5 5 19',
'home':'m2 11 10-9 10 9M5 9v12h14V9M10 21v-7h4v7',
'download':'M12 2v13m-5-5 5 5 5-5M3 16v5h18v-5',
'plus':'M12 4v16M4 12h16',
'reset':'M4 10a8 8 0 1 1 1.4 7M4 4v6h6'
}
def icon(name):
    return f'<svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="{icons[name]}"/></svg>'
def ext(url,caption,cls=''):
    return f'<a class="{cls}" href="{e(url)}" target="_blank" rel="noopener nofollow">{caption}</a>'
def catlinks(cards=False):
    pairs=[]
    for i,(name,url) in enumerate(zip(categories,links)):
        label = f'<span>{name}{icon("up")}</span>'
        pic = f'<span class="pic"><i style="background-position:{i%5*25}% {i//5*100}%"></i></span>' if cards else ''
        pairs.append(ext(url,pic+label,'category' if cards else 'option'))
    return ''.join(pairs)
def actions():
    return '<div class="actions">'+ext(HOST,icon('bag')+'buy spreadsheet'+icon('up'),'btn lime')+ext(HOST,icon('sheet')+'View spreadsheet'+icon('up'),'btn light')+'</div>'
def search(hint):
    return f'<label class="search">{icon("search")}<input type="search" aria-label="{hint}" placeholder="{hint}" autocomplete="off" id="filter"></label>'
def category_section():
    return f'''<section class="wrap section categories" id="categories"><div class="bar"><h2>Browse categories</h2><div class="controls"><button class="round" id="prev" aria-label="Previous categories">{icon('back')}</button><button class="round" id="next" aria-label="Next categories">{icon('arrow')}</button></div></div><div class="rail" id="rail">{catlinks(True)}</div></section>'''
def noresults():
    return '<p id="empty" hidden role="status">No matches. <button id="clear">Clear search</button></p>'

def home(rec,book):
    return '/'+rec['name'].lower()+('-spreadsheet' if book else '')+'/'
def brand(rec=None,book=False):
    name=e(rec['name']) if rec else 'Parcel Index'
    root=home(rec,book) if rec else '/'
    tagline=('<small>Sheets</small>' if book else '<small>Guide</small>') if rec else ''
    return f'<a class="logo" href="{root}"><img src="/assets/mark.svg" width="32" height="32" alt="">{name}{tagline}</a>'
def nav(rec,book):
    root=home(rec,book) if rec else '/'
    main='Worksheet' if book else 'Checklist'
    menu=[('Home',root),(main,root+'#tool'),('Articles',root+'#read')] if rec else [('Home','/'),('Platforms','/#platforms'),('How it works','/#about')]
    menu.append(('Categories',root+'#categories'))
    if rec:menu.append(('All platforms','/#platforms'))
    links=''.join('<a href="'+u+'">'+label+'</a>' for label,u in menu)
    primary=''.join('<a href="'+u+'">'+label+'</a>' for label,u in menu[:3])
    return f'''<a class="skip" href="#main">Skip to content</a>
<header><div class="wrap nav">{brand(rec,book)}<nav aria-label="Primary">{primary}
<details id="dropdown"><summary>Categories {icon('down')}</summary><div class="options">{catlinks()}</div></details></nav>
<a class="find" href="/#platforms" aria-label="Find a platform">{icon('search')} Find a platform <kbd>/</kbd></a></div></header>
<nav aria-label="Mobile" class="dock"><a href="{root}">{icon("home")}Home</a><a href="{menu[1][1]}">{icon('sheet' if book else 'grid')}{menu[1][0]}</a><button data-open aria-haspopup="dialog">{icon('bag')}Categories</button><a href="{menu[2][1]}">{icon("book")}{'Articles' if rec else 'About'}</a><button data-menu aria-haspopup="dialog">{icon('menu')}Menu</button></nav>
<dialog id="drawer" aria-labelledby="drawerTitle"><div class="grip"></div><div class="bar"><strong id="drawerTitle">Categories</strong><button data-close aria-label="Close" class="round">{icon("close")}</button></div><div id="drawerCats">{catlinks()}</div><div id="drawerMenu">{links}</div></dialog>'''
def foot(rec,book):
    root=home(rec,book) if rec else '/'
    phrase=('Independent notes on '+e(rec['name'])+'.' if rec else 'Independent guides and worksheets.')
    return f'''<footer><div class="wrap"><div>{brand(rec,book)}<p>{phrase} No affiliation with the featured platforms. Category and shopping links open Litbuy CN in a new tab.</p></div><a href="{root}">Home</a><a href="/#platforms">All platforms</a><a href="{root}sitemap.xml">Sitemap</a><a href="#main">Back to top ↑</a></div></footer>'''
urls=[]
def page(path,title,description,body,rec=None,book=False,article=None):
    url=ORIGIN+path
    root=home(rec,book) if rec else '/'
    name=(rec["name"]+(" Spreadsheet" if book else " Guide")) if rec else 'Parcel Index'
    base=ORIGIN+root
    image='/assets/'+('london' if book else 'skyline')+'.webp'
    desc=description.strip()
    if len(desc)>172:desc=desc[:169].rsplit(' ',1)[0]+'…'
    obj={'@type':'Article' if article else 'CollectionPage' if not rec else 'WebPage','url':url,'name':title,'description':desc,'inLanguage':'en','image':ORIGIN+image,'isPartOf':{'@id':base+'#website'}}
    graph=[{'@type':'WebSite','@id':base+'#website','url':base,'name':name,'inLanguage':'en'},obj]
    if article:
        obj.update(headline=article['title'],author={'@type':'Organization','name':'Parcel Index'})
        graph.append({'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':name,'item':base},{'@type':'ListItem','position':2,'name':article['title'],'item':url}]})
    if rec is None:
        graph.append({'@type':'ItemList','name':'Platform guides and spreadsheets','itemListElement':[{'@type':'ListItem','position':i*2+j+1,'url':ORIGIN+home(r,j)} for i,r in enumerate(records) for j in (0,1)]})
    seo=json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False).replace('<','\\u003c')
    preload='' if article else f'<link rel="preload" as="image" fetchpriority="high" href="{image}">'
    extra=''
    if path=='/' and Path('verification.json').exists():
        verification=json.loads(Path('verification.json').read_text())
        for key in ('google-site-verification','msvalidate.01'):
            if verification.get(key):extra+=f'<meta name="{key}" content="{e(verification[key])}">'
    text=f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><meta name="robots" content="index, follow, max-image-preview:large">{extra}
<link rel="canonical" href="{url}"><link rel="icon" type="image/svg+xml" href="/assets/mark.svg"><meta name="theme-color" content="#11121d">
<meta property="og:url" content="{url}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:site_name" content="{e(name)}">
<meta property="og:type" content="{'article' if article else 'website'}"><meta property="og:image" content="{ORIGIN+image}">
<meta name="twitter:card" content="summary_large_image">{preload}<link rel="stylesheet" href="/assets/style.css"><script src="/assets/app.js" defer></script>
<script type="application/ld+json">{seo}</script></head><body class="{'book' if book else 'guide' if rec else 'catalog'}">
{nav(rec,book)}<main id="main">{body}</main>{foot(rec,book)}</body></html>'''
    save(path.lstrip('/')+'index.html',text)
    urls.append(url)
def sitemap(folder,items):
    save(folder.lstrip('/')+'sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+xml_escape(u)+'</loc></url>\n' for u in items)+'</urlset>\n')
def outside():
    return category_section()+f'''<section class="wrap shop"><div><h2>Litbuy CN</h2><p>Open the external shopping catalogue.</p></div>{actions()}</section>'''
def menu_card(i,r):
    g=r['guide']
    s=r['book']
    n=e(r['name'])
    return f'''<div class="agent" data-search="{e(' '.join([r['name'],g['topic'],s['topic']]))}">
<div class="agent-title"><span class="stamp t{i%6}">{n[:2].upper()}</span><h3>{n}</h3></div>
<a href="{home(r,False)}" class="catalog-link" aria-label="{n} guide">{icon('book')}<span><b>{n}</b><small>{e(g['topic'])}</small></span>{icon('arrow')}</a>
<a href="{home(r,True)}" class="catalog-link" aria-label="{n} spreadsheet">{icon('sheet')}<span><b>{n} Spreadsheet</b><small>{e(s['topic'])}</small></span>{icon('arrow')}</a></div>'''
directory=f'''<section class="hero"><div class="wrap"><div class="over kicker"><span></span>Independent shopping tools</div>
<h1>Agent guides<br><em>&amp; spreadsheets</em></h1><p>Browse 33 platforms. Check an order, work out costs or compare measurements with a live worksheet.</p>
<div class="actions"><a href="#platforms" class="btn lime">{icon('search')}Find a platform{icon('down')}</a><a href="#about" class="btn light">How it works {icon('arrow')}</a></div></div></section>
<section class="wrap directory section" id="platforms"><div class="bar"><h2>Choose a platform <sup>33</sup></h2>{search("Search platforms or topics")}</div><div class="agents">{''.join(menu_card(i,r) for i,r in enumerate(records))}</div>{noresults()}</section>
<section class="wrap section" id="about"><div class="bar"><h2>How it works</h2></div><div class="articles two"><div class="article-card"><h3>Follow the guide</h3><p>Open a platform name for a three-step checklist, practical examples and a link to the platform's own information. Tick off each check as you go.</p></div><div class="article-card"><h3>Try a spreadsheet</h3><p>Choose a spreadsheet to run a calculation in your browser. Replace the examples with your own numbers and export the results to CSV. Your work stays on this device.</p></div></div></section>{outside()}'''
page('/','Shopping Agent Guides & Spreadsheets | Parcel Index','Find guides and editable spreadsheets for 33 shopping agents. Compare measurements, check parcels and work through practical examples with free CSV exports.',directory)


def source(r):
    return f'''<aside class="reference"><div class="over">Platform reference</div><h3>How {e(r["name"])} works</h3><p>{e(r["fact"])}</p>{ext(r["source"],e(r["sourceLabel"])+icon("up"),"more")}</aside>'''
def check_panel(r):
    g=r["guide"]
    rows=''.join(f'''<label class="check"><input type="checkbox"><span>{e(c)}</span></label>''' for c in g['checks'])
    return f'''<section class="wrap section split" id="tool"><div><div class="over label">{icon("grid")}Order checklist</div><h2>{e(g["topic"])}</h2><div class="meter"><progress value="0" max="3" id="progress"></progress><span id="count" role="status">0 of 3</span></div><div id="checks">{rows}</div>
<div class="check-end"><span id="checknote">Saved on this device.</span><button id="clearChecks">{icon("reset")} Clear checks</button></div></div>{source(r)}</section>'''
def calc(op,nums):
    a,b,c=[Decimal(str(n)) for n in nums]
    return {'sum':lambda:a+b+c,'order':lambda:a*b+c,'unit':lambda:(a+b)/c,'left':lambda:a-b-c,'gap':lambda:a+b-c,'volume':lambda:a*b*c/1000,'delta':lambda:(a-b)*c,'percent':lambda:(a+b)*(1+c/100)}[op]()
def worksheet(r):
    book=r["book"]
    op=book['op']
    head=['Scenario',*book['fields'],book['result']]
    rows=[]
    for label,*nums in book['rows']:
        assert len(nums)==3 and len(head)==5
        value=format(calc(op,nums),'.3f').rstrip('0').rstrip('.')
        rows.append([label,*nums,value])
    line=io.StringIO()
    writer=csv.writer(line)
    writer.writerows([head,*rows])
    url=home(r,True)+'example.csv'
    save(url.lstrip('/'),'\ufeff'+line.getvalue())
    labels=''.join(f'<th scope="col">{e(str(c))}</th>' for c in head)
    cells=''.join('<tr>'+''.join(f'<td data-name="{e(str(head[j]))}">{e(str(v))}</td>' for j,v in enumerate(row))+'</tr>' for row in rows)
    actions=f'''<div class="controls"><button id="add">{icon("plus")}Add row</button><button id="reset">{icon("reset")}Reset</button><a class="btn ink" id="export" download href="{url}">{icon("download")}Download CSV</a></div>'''
    return f'''<section class="wrap section sheet" id="tool"><div class="over label">{icon('sheet')}Editable worksheet</div><div class="bar tool"><h2>{e(book['topic'])}</h2>{actions}</div>
<p class="how">{e(book['hint'])}</p><div class="scroll" tabindex="0" role="region" aria-label="Calculation table"><table id="worksheet" data-op="{op}" data-name="{e(r['name'])}"><thead><tr>{labels}</tr></thead><tbody>{cells}</tbody></table></div>
<p class="hint">Illustrative values only. Edit a number to recalculate. CSV exports the current values. <span id="status" role="status"></span></p>
<dialog id="confirm" aria-labelledby="resTitle"><h3 id="resTitle">Restore the examples?</h3><p>This will remove your changes to this worksheet on this device.</p><form method="dialog" class="controls"><button value="cancel">Cancel</button><button class="btn ink" value="reset">Reset sheet</button></form></dialog></section>'''
def card(r,book,i,a):
    return f'''<a class="article-card" href="{home(r,book)+a['slug']}/"><div class="over">{"Worksheet" if book else "Field note"} &nbsp; / &nbsp; 0{i+1}{icon('arrow')}</div><h3>{e(a['title'])}</h3><p>{e(a['summary'])}</p></a>'''
def create(r,book):
    n=e(r['name'])
    data=r['book' if book else 'guide']
    page_name=n+(' Spreadsheet' if book else ' Guide')
    focus=n+(' Spreadsheet' if book else '')
    idx=home(r,book)
    before=len(urls)
    label='Spreadsheet' if book else 'Guide'
    alt=n+(' guide' if book else ' spreadsheet')
    pair=home(r,not book)
    link=f'<a class="btn light" href="{pair}">{icon("book" if book else "sheet")}{alt}{icon("arrow")}</a>'
    lead=f'''<section class="hero"><div class="wrap"><div class="over kicker"><span></span>Independent {"worksheet" if book else "field guide"}</div>
<h1>{n} <em>{label}</em></h1><p>{e(data["intro"])}</p><div class="actions"><a href="#tool" class="btn lime">{icon("sheet" if book else "grid")}{"Use worksheet" if book else "Start checklist"}{icon("down")}</a>{link}</div></div></section>'''
    readings=''.join(card(r,book,i,a) for i,a in enumerate(data['articles']))
    section=f'''<section class="wrap section" id="read"><div class="bar"><h2>{"Worked examples" if book else "Field notes"}</h2><span class="over edition">{n} / {label}</span></div><div class="articles">{readings}</div></section>'''
    if book:
        section+=f'''<section class="wrap section split"><div><h2>Using your results</h2><p class="intro">Keep one scenario per row. Open the CSV in a spreadsheet app to compare your saved results with later figures. Values are based on the numbers you enter. Check the current {n} order details before relying on a result.</p><a href="{pair}" class="more">Read the {n} guide {icon("arrow")}</a></div>{source(r)}</section>'''
    content=lead+(worksheet(r) if book else check_panel(r))+section+outside()
    name=focus+' | '+data['topic']+(' Calculator' if book and 'calculator' not in data['topic'].lower() else '' if book else ' Guide')
    page(idx,name,page_name+' for '+data['topic'].lower()+'. '+data['intro'],content,r,book)
    for i,a in enumerate(data['articles']):
        assert re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',a['slug'])
        p=idx+a['slug']+'/'
        related=''.join(card(r,book,j,b) for j,b in enumerate(data['articles']) if j!=i)
        parts=''.join(f'<section><h2>{e(h)}</h2><p>{e(t)}</p></section>' for h,t in a['parts'])
        article=f'''<div class="wrap story"><nav class="crumb" aria-label="Breadcrumb"><a href="{idx}">{page_name}</a><span>/</span><a href="{idx}#read">Articles</a></nav>
<div class="columns"><article><div class="over">{label} &nbsp; 0{i+1} &nbsp; / &nbsp; 2 min read</div><h1>{e(a["title"])}</h1><p class="lead">{e(a["summary"])}</p>{parts}
<div class="back"><a class="more" href="{idx}">{icon('back')} Back to {page_name}</a></div></article>
<aside class="side"><div class="side-links"><h3>{n} tools</h3><a href="{idx}#tool">{icon("sheet" if book else "grid")}{"Open the worksheet" if book else "Open the checklist"}</a><a href="{pair}">{icon("book" if book else "sheet")}{alt}</a></div>{source(r)}</aside></div>
<section class="section"><h2>Read next</h2><div class="articles two">{related}</div></section></div>'''
        page(p,a['title']+' | '+page_name,a['summary'],article,r,book,a)
    sitemap(idx,urls[before:])
for r in records:
    for is_sheet in (False,True):
        create(r,is_sheet)
sitemap('/',urls)
save('robots.txt','User-agent: *\nAllow: /\nSitemap: '+ORIGIN+'/sitemap.xml\n')
save('404.html','<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Page not found | Parcel Index</title><link rel="stylesheet" href="/assets/style.css"><body><main class="wrap section"><h1>Page not found</h1><a href="/" class="btn lime">Find your platform</a></main></body></html>')
save('.nojekyll','')
assert len(urls)==len(set(urls))==len(records)*8+1
print('Built',len(records)*2,'sites and',len(urls),'indexable pages')

