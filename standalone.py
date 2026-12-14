"""Produce a self-contained, standalone folder for each of 66 sites after build.py."""
import json, re, shutil, os, html
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
records=json.load(open('content.json'))
dist=Path('dist')
sites=Path('release/sites')
sites.mkdir(parents=True,exist_ok=True)
old='https://jsss58959-eng.github.io'
base_style=Path('style.css').read_text()
base_js=Path('app.js').read_text()
js=base_js[:base_js.index("  if(e.target.closest('.find')")]+'});\n'+"""document.addEventListener('keydown',e=>{if(e.key==='Escape')dropdown.open=false});
if(location.protocol==='file:'){
  for(const a of document.querySelectorAll('a[href]')){
    const raw=a.getAttribute('href');
    if(raw.startsWith('https:')||raw.startsWith('#'))continue;
    const [p,f]=raw.split('#');
    if(p.endsWith('/'))a.href=p+'index.html'+(f?'#'+f:'');
  }
}
"""+base_js[base_js.index('const rail='):base_js.index('function filterList')]+base_js[base_js.index('const checks='):]
js=js.replace("'fieldnotes-v1:'","'fieldnotes-v2:'")
def svg(key):
    return '<svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="'+{'book':'M12 6C8 3 5 3 2 4v15c3-1 6-1 10 2 4-3 7-3 10-2V4c-3-1-6-1-10 2v15','down':'m6 9 6 6 6-6','arrow':'M5 12h14m-6-6 6 6-6 6','bag':'M4 7h16l1 14H3L4 7ZM8 10V6a4 4 0 1 1 8 0v4' }[key]+'"/></svg>'
hosts=[]
for i,r in enumerate(records):
    name=r['name']
    for is_sheet in [False,True]:
        kind='spreadsheet' if is_sheet else 'guide'
        data=r['book' if is_sheet else 'guide']
        host=name.lower()+'-'+kind+'.github.io'
        url='https://'+host
        current='/'+name.lower()+('-spreadsheet/' if is_sheet else '/')
        sibling='/'+name.lower()+('/' if is_sheet else '-spreadsheet/')
        src=dist/current.strip('/')
        site=sites/host
        assets=site/'assets'
        assets.mkdir(exist_ok=True,parents=True)
        hero='london.webp' if is_sheet else 'skyline.webp'
        for asset in ['body.woff','display.woff','strong.woff','fonts.txt','mark.svg','wardrobe.webp',hero]:
            shutil.copyfile(dist/'assets'/asset,assets/asset)
        css=base_style.replace('skyline.webp',hero).replace('london.webp',hero)
        css+='\n.options{left:auto;right:0}.find{white-space:nowrap}.hero h1{overflow-wrap:anywhere}.check span{min-width:0} @media(max-width:390px){.logo small{display:none}} @media(max-width:340px){.guide .hero h1,.book .hero h1{font-size:11.4vw}.tool .controls{flex-wrap:wrap}}'
        (assets/'style.css').write_text(css)
        (assets/'app.js').write_text(js)
        (site/'.nojekyll').touch()
        if is_sheet:shutil.copyfile(src/'example.csv',site/'example.csv')
        sitemap=(src/'sitemap.xml').read_text().replace(old+current,url+'/')
        (site/'sitemap.xml').write_text(sitemap)
        (site/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+url+'/sitemap.xml\n')
        title=name+(' Spreadsheet' if is_sheet else ' Guide')
        (site/'404.html').write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Page not found | '+title+'</title><link rel="stylesheet" href="/assets/style.css"></head><body><main class="wrap section"><p>'+title+'</p><h1>Page not found</h1><p>The link may be out of date. The homepage lists every article.</p><br><a href="/" class="btn lime">Back to '+title+'</a></main></body></html>')
        first=data['articles'][0]['slug']+'/'
        for inp in sorted(src.rglob('index.html')):
            article=inp.parent!=src
            prefix='../' if article else './'
            target=site/inp.relative_to(src)
            target.parent.mkdir(exist_ok=True,parents=True)
            s=inp.read_text()
            s=s.replace(old+current,url+'/').replace(old+'/assets/',url+'/assets/')
            s=re.sub(r'<a class="find".*?</a>', '<a class="find" href="'+current+'#categories" aria-label="Browse categories">'+svg('bag')+' Browse categories</a>',s)
            s=s.replace('<a href="/#platforms">All platforms</a>','')
            def card(m):
                if 'btn light' in m[0]:
                    return '<a class="btn light" href="#read">'+svg('book')+('See examples' if is_sheet else 'Read articles')+svg('down')+'</a>'
                if 'class="more"' in m[0]:
                    return '<a class="more" href="'+current+first+'">See a worked example '+svg('arrow')+'</a>'
                return '<a href="'+current+'#read">'+svg('book')+' All articles</a>'
            s=re.sub(r'<a [^<>]*href="'+re.escape(sibling)+r'"[^<>]*>.*?</a>',card,s)
            s=s.replace('href="'+current,'href="'+prefix).replace('href="/assets/','href="'+prefix+'assets/').replace('src="/assets/','src="'+prefix+'assets/')
            if not article:
                s=s.replace('href="./#','href="#')
                oldtitle=re.search('<title>(.*?)</title>',s)[1]
                newtitle=(name+' Spreadsheet' if is_sheet else name)+' | '+html.escape(data['topic'])
                s=s.replace(oldtitle,newtitle).replace(html.unescape(oldtitle),html.unescape(newtitle))
            assert old not in s and '/#platforms' not in s and sibling not in s and 'Find a platform' not in s, inp
            target.write_text(s)
        hosts.append(dict(name=name,role=kind,host=host,topic=data['topic'],keyword=name+(' Spreadsheet' if is_sheet else '')))
assert len(hosts)==66
Path('hosts.json').write_text(json.dumps(hosts,ensure_ascii=False,indent=1))
print(len(hosts),'standalone sites')

