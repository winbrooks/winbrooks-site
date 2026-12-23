#!/usr/bin/env python3
"""Static site builder. Reads content/*.json + image-map.json, writes HTML into the repo root.
Run:  python3 build/build.py     (no dependencies beyond the Python 3 standard library)"""
import json,os,re,html,datetime,shutil
from html.parser import HTMLParser
from urllib.parse import urlparse
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE='https://winbrooks.com'
SITE_NAME='WIN BROOKS'
NAV=[('Film','/'),('Sculpture','/sculpture'),('Photography','/photos'),('Press & Contact','/contact')]
ORDER='home photos sculpture birds wheat contact about street-fc-were-back dont-start manus sprite mayven chinola inesitta rattenfalle hazy-pup opioid-psa wanderers-ct vaxx-psa'.split()
TODAY=datetime.date.today().isoformat()
E=html.escape
imap={m['old_url']:m for m in json.load(open(R+'/build/image-map.json'))}
pages={s:json.load(open(f'{R}/content/{s}.json')) for s in ORDER}
warnings=[]
def path_of(slug): return '' if slug=='home' else slug+'/'
def link(href,root,ctx):
    """rewrite winbrooks.com/.org links to relative; leave others"""
    if not href: return href
    u=urlparse(href)
    if re.match(r'(www\.)?winbrooks\.(com|org)$',u.netloc or '',re.I):
        slug=u.path.strip('/') or 'home'
        if slug in pages: return root+path_of(slug)
        warnings.append(f'{ctx}: internal link to unmigrated page {href}'); return href
    return href
def ext(href): return bool(href) and href.startswith('http')
def dims(m):
    w,h=m['actual_dims'].split('x'); return int(w),int(h)
def asset(root,p): return root+p
def media(src,alt,root,ctx,eager=False,cls=''):
    m=imap.get(src)
    if not m or 'web' not in m: warnings.append(f'{ctx}: no web asset for {src}'); return ''
    w,h=dims(m); web=m['web']
    if m.get('animated'):
        mp4=[x for x in web if x.endswith('.mp4')][0]; poster=[x for x in web if x.endswith('.jpg')][0]
        return f'<video class="lazyvid{cls}" data-src="{asset(root,mp4)}" poster="{asset(root,poster)}" width="{w}" height="{h}" muted loop playsinline preload="none" aria-label="{E(alt,True)}"></video>'
    webp=[x for x in web if x.endswith('.webp')][0]; fb=[x for x in web if not x.endswith('.webp')][0]
    ld='eager" fetchpriority="high' if eager else 'lazy'
    return f'<picture><source type="image/webp" srcset="{asset(root,webp)}"><img src="{asset(root,fb)}" width="{w}" height="{h}" alt="{E(alt,True)}" loading="{ld}" decoding="async"></picture>'
def full_href(src,root):
    m=imap[src]; web=m['web']
    pick=[x for x in web if x.endswith('.mp4')] or [x for x in web if x.endswith('.webp')]
    return asset(root,pick[0]), ('video' if m.get('animated') else 'image')
class San(HTMLParser):
    ALLOW={'p','h1','h2','h3','h4','em','strong','b','i','a','br','ul','ol','li','blockquote','u','s'}
    def __init__(s,root,ctx): super().__init__(convert_charrefs=True); s.o=[]; s.root=root; s.ctx=ctx
    def handle_starttag(s,t,a):
        if t not in s.ALLOW: return
        a=dict(a); at=''
        st=a.get('style','')
        m=re.search(r'text-align:\s*(center|right)',st)
        if m: at+=f' class="t-{m.group(1)}"'
        if t=='a' and a.get('href'):
            h=link(a['href'],s.root,s.ctx); at+=f' href="{E(h,True)}"'
            if ext(h): at+=' target="_blank" rel="noopener"'
        s.o.append(f'<{t}{at}>')
    def handle_endtag(s,t):
        if t in s.ALLOW and t!='br': s.o.append(f'</{t}>')
    def handle_data(s,d): s.o.append(E(d,False))
def sanitize(h,root,ctx):
    p=San(root,ctx); p.feed(h); out=''.join(p.o)
    out=re.sub(r'<(p|h\d)([^>]*)>(\s|&nbsp;| |<br>)*</\1>','',out)  # drop empty paragraphs
    return out
def render_masonry(items,root,ctx,first,ncol=2):
    # place each photo (in order) into the currently shortest column -> staggered, balanced columns
    cols=[[] for _ in range(ncol)]; hs=[0.0]*ncol
    for i,it in enumerate(items):
        w,h=dims(imap[it['src']]); c=hs.index(min(hs)); cols[c].append((i,it)); hs[c]+=h/w+0.02
    o=['<div class="gal gal-masonry" data-gallery>']
    for col in cols:
        o.append('<div class="mcol">')
        for i,it in col:
            alt=it.get('alt') or it.get('caption') or ''
            mh=media(it['src'],alt,root,ctx,eager=(first and i<2)); fh,kind=full_href(it['src'],root)
            meta=''.join(f' data-{k}="{E(it[k],True)}"' for k in ('title','note') if it.get(k))
            o.append(f'<figure style="order:{i}"><a class="lb" href="{E(fh,True)}" data-i="{i}" data-kind="{kind}" data-alt="{E(alt,True)}"{meta}>{mh}</a></figure>')
        o.append('</div>')
    o.append('</div>'); return ''.join(o)
def render_gallery(b,root,ctx,first):
    design=b['design']; items=b['items']; o=[]
    if design=='grid':
        pr=b.get('per_row',2); asp=b.get('aspect','widescreen'); fit='fill' if asp in('widescreen','standard','square') else 'fit'
        o.append(f'<div class="gal gal-grid fit-{fit} asp-{asp}" style="--cols:{pr}" data-gallery>')
    elif design=='masonry': return render_masonry(items,root,ctx,first)
    else: o.append('<div class="gal gal-stack" data-gallery>')
    for i,it in enumerate(items):
        href=link(it.get('href'),root,ctx); alt=it.get('alt') or it.get('caption') or ''
        mh=media(it['src'],alt,root,ctx,eager=(first and i==0)); cap=it.get('caption')
        if href:
            tgt=' target="_blank" rel="noopener"' if ext(href) else ''
            inner=f'<a class="item-link" href="{E(href,True)}"{tgt}>{mh}</a>'
        else:
            fh,kind=full_href(it['src'],root)
            inner=f'<a class="lb" href="{E(fh,True)}" data-kind="{kind}" data-alt="{E(alt,True)}">{mh}</a>'
        o.append(f'<figure class="{"has-cap" if cap else ""}">{inner}'+(f'<figcaption>{E(cap)}</figcaption>' if cap else '')+'</figure>')
    o.append('</div>'); return ''.join(o)
def render_blocks(slug,root):
    o=[]; first=True
    for b in pages[slug]['blocks']:
        t=b['type']; ctx=slug
        if t=='video':
            o.append(f'<div class="video" style="--ratio:{b["ratio"]}%"><iframe src="{E(b["src"],True)}" title="{E(b.get("title") or pages[slug]["title"],True)}" loading="lazy" allow="autoplay; fullscreen; picture-in-picture; encrypted-media" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>')
        elif t=='text': o.append('<div class="text">'+sanitize(b['html'],root,ctx)+'</div>')
        elif t=='gallery': o.append(render_gallery(b,root,ctx,first)); first=False
        elif t=='image':
            for it in b['items']:
                href=link(it.get('href'),root,ctx); mh=media(it['src'],it.get('alt',''),root,ctx,eager=first); first=False
                o.append(f'<figure class="single">{mh}</figure>')
        elif t=='spacer': o.append('<div class="spacer"></div>')
    return '\n'.join(o)
def text_of(h): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',h))).strip()
def first_img_jpg(slug):
    for b in pages[slug]['blocks']:
        for it in b.get('items',[]):
            m=imap.get(it['src'])
            if m and 'web' in m:
                j=[x for x in m['web'] if x.endswith(('.jpg','.png'))]
                if j: return j[0]
    return None
HOME_IMG={}
for it in pages['home']['blocks'][0]['items']:
    h=it.get('href'); s=(urlparse(h).path.strip('/') if h else None) or ('mayven' if it['caption'].startswith("'North Star") else None)
    m=imap.get(it['src']); 
    if s and m: HOME_IMG[s]=[x for x in m['web'] if x.endswith('.jpg')][0]
HOME_IMG['home']=HOME_IMG.get('street-fc-were-back')
DESC={'home':"Win Brooks is an award-winning film and music-video director based in Los Angeles. Selected work: narrative shorts, music videos, fashion films and commercials.",
 'photos':"Photography by Win Brooks.",'sculpture':"Sculpture by Win Brooks: No. 1 “Birds” and No. 2 “Wheat.”",'birds':"Sculpture No. 1: “Birds” — a kinetic sculpture by Win Brooks.",'wheat':"Sculpture No. 2: “Wheat” — a sculpture by Win Brooks: cast iron, brass and brick.",'contact':"Contact and press for Los Angeles film and music-video director Win Brooks.",'about':None}
def description(slug):
    if DESC.get(slug): return DESC[slug]
    for b in pages[slug]['blocks']:
        if b['type']=='text':
            t=text_of(b['html'])
            if len(t)>25: return (t[:152].rsplit(' ',1)[0]+'…') if len(t)>155 else t
    return f"{pages[slug]['title']} — a project by director Win Brooks."
def layout(slug,body):
    root='' if slug=='home' else '../'
    p=pages[slug]; title=SITE_NAME if slug=='home' else f"{p['title']} — {SITE_NAME}"
    url=SITE+'/'+path_of(slug); d=description(slug); img=first_img_jpg(slug) if slug not in('home',) else None
    img=HOME_IMG.get(slug) or img or HOME_IMG['home']; img=SITE+'/'+img
    nav=''.join(f'<a href="{root}{path_of("home" if u=="/" else u.strip("/"))}"{" aria-current=\"page\"" if (("home" if u=="/" else u.strip("/"))==slug) else ""}>{E(n)}</a>' for n,u in NAV)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(d,True)}">
<link rel="canonical" href="{url}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:type" content="website">
<meta property="og:title" content="{E(title,True)}">
<meta property="og:description" content="{E(d,True)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title,True)}">
<meta name="twitter:description" content="{E(d,True)}">
<meta name="twitter:image" content="{img}">
<link rel="icon" href="{root}assets/img/favicon.png">
<link rel="preload" href="{root}assets/fonts/libre-caslon-text-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/css/style.css">
</head>
<body class="page-{slug}">
{header(root,nav)}
<main>
{body}
</main>
{footer()}
<script src="{root}assets/js/site.js" defer></script>
</body>
</html>
'''
def header(root,nav):
    return f'''<header class="site-header">
<a class="site-title" href="{root or './'}">WIN BROOKS</a><span class="site-tagline">Sculptor &amp; Director</span>
<button class="nav-toggle" aria-label="Menu" aria-expanded="false" aria-controls="site-nav"><span></span><span></span><span></span></button>
<nav id="site-nav" aria-label="Main">{nav}</nav>
</header>'''
def footer(): return ''
def write(path,s):
    os.makedirs(os.path.dirname(path) or '.',exist_ok=True); open(path,'w').write(s)
def main():
    for slug in ORDER:
        root='' if slug=='home' else '../'
        out=f'{R}/index.html' if slug=='home' else f'{R}/{slug}/index.html'
        write(out,layout(slug,render_blocks(slug,root)))
    # 404 (served at arbitrary depth -> inject <base>)
    p404=layout('home',f'<div class="text notfound"><h1>Page not found</h1><p><a href="./">Back to Film</a></p></div>')
    p404=p404.replace('<title>WIN BROOKS</title>','<title>Page not found — WIN BROOKS</title>').replace('<meta name="viewport" content="width=device-width, initial-scale=1">','<meta name="viewport" content="width=device-width, initial-scale=1">\n<script>document.write(\'<base href="\'+(location.hostname.indexOf("github.io")>-1?"/winbrooks-site/":"/")+\'">\')</script>')
    p404=re.sub(r'<link rel="canonical"[^>]*>\n','',p404).replace('<meta name="description" content="'+E(DESC['home'],True)+'">','<meta name="robots" content="noindex">\n<meta name="description" content="Page not found.">')
    write(R+'/404.html',p404)
    urls=''.join(f'  <url><loc>{SITE}/{path_of(s)}</loc><lastmod>{TODAY}</lastmod><priority>{"1.0" if s=="home" else "0.7"}</priority></url>\n' for s in ORDER)
    write(R+'/sitemap.xml',f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    write(R+'/robots.txt',f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
    write(R+'/.nojekyll','')
    print(f'built {len(ORDER)} pages + 404, sitemap, robots')
    for w in warnings: print('WARN',w)
main()
