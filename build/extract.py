#!/usr/bin/env python3
"""One-time extractor: turns saved Squarespace HTML (_work/pages) into content/<slug>.json (ordered blocks).
Not needed for normal builds; kept so the migration is reproducible."""
import re,json,os,html,urllib.parse,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES=R+'/_work/pages'
SCOPE='/ /photos /contact /about /street-fc-were-back /dont-start /manus /sprite /mayven /chinola /inesitta /rattenfalle /hazy-pup /opioid-psa /wanderers-ct /vaxx-psa'.split()
def fn(s):
    u='https://winbrooks.com'+('' if s=='/' else s); return PAGES+'/'+re.sub(r'[^a-z0-9]+','_',u.lower())+'.html'
def unesc(x): return html.unescape(x)
def balanced(h,start):
    """inner html of the <div ...> beginning at h[start]"""
    m=re.compile(r'<div\b|</div>'); depth=0; first_end=h.index('>',start)+1
    for t in m.finditer(h,start):
        depth+= 1 if t.group(0)!='</div>' else -1
        if depth==0: return h[first_end:t.start()]
    return h[first_end:]
imgmap={m['old_url']:m for m in json.load(open(R+'/build/image-map.json'))}
def slugof(s): return 'home' if s=='/' else s.strip('/')
def img_entry(url,alt):
    url=url.split('?')[0]
    return {'src':url,'alt':alt}
out_report={}
for s in SCOPE:
    h=open(fn(s)).read()
    i=h.find('data-content-field="main-content"'); h=h[i:]
    j=h.find('id="footer-blocks"'); h=h[:j] if j>0 else h
    chunks=re.split(r'(?=<div class="sqs-block )',h)[1:]
    blocks=[]
    for c in chunks:
        cls=re.match(r'<div class="([^"]*)"',c).group(1)
        if 'sqs-block-video' in cls or 'data-provider-name="Vimeo"' in c[:3000]:
            m=re.search(r'data-html="([^"]+)"',c)
            if not m: continue
            ifr=unesc(m.group(1)); src=re.search(r'src="([^"]+)"',ifr).group(1); title=(re.search(r'title="([^"]*)"',ifr) or [0,''])[1]
            src=unesc(src); src=re.sub(r'[&?]app_id=\d+','',src); src=src.split('&amp;')[0]
            pb=re.search(r'padding-bottom:([\d.]+)%',c); 
            blocks.append({'type':'video','src':src,'title':title,'ratio':round(float(pb.group(1)),3) if pb else 56.25})
        elif 'sqs-block-html' in cls:
            k=c.find('<div class="sqs-html-content"')
            blocks.append({'type':'text','html':balanced(c,k).strip()})
        elif 'sqs-block-gallery' in cls:
            items=[]; cur=None
            for t in re.finditer(r'<div class="image-wrapper"[^>]*>([\s\S]*?)</div>|<h3 class="meta-title">([\s\S]*?)</h3>|<p class="meta-description">([\s\S]*?)</p>',c):
                if t.group(1) is not None:
                    w=t.group(1); im=re.search(r'<img[^>]*data-image="([^"]+)"[^>]*>',w)
                    if not im: continue
                    alt=unesc((re.search(r'alt="([^"]*)"',im.group(0)) or [0,''])[1]).strip()
                    a=re.search(r'<a\s[^>]*?href="([^"]+)"',w)
                    cur={'src':im.group(1).split('?')[0],'alt':alt,'href':unesc(a.group(1)) if a else None,'caption':''}; items.append(cur)
                elif t.group(2) is not None and cur is not None: cur['caption']=re.sub(r'\s+',' ',unesc(re.sub(r'<[^>]+>','',t.group(2)))).strip()
                elif t.group(3) is not None and cur is not None: cur['description']=re.sub(r'\s+',' ',unesc(re.sub(r'<[^>]+>','',t.group(3)))).strip()
            design=re.search(r'sqs-gallery-block-(\w+)',c); extra={}
            if design and design.group(1)=='grid':
                for sl in re.finditer(r'<div class="slide"[^>]*>([\s\S]*?)</a>',c):
                    w=sl.group(1); im=re.search(r'<img[^>]*data-image="([^"]+)"[^>]*>',w)
                    if not im: continue
                    a=re.search(r'<a\s[^>]*?href="([^"]+)"',w+'</a>')
                    items.append({'src':im.group(1).split('?')[0],'alt':'','href':unesc(a.group(1)) if a else None,'caption':''})
                pr=re.search(r'sqs-gallery-thumbnails-per-row-(\d+)',c); ar=re.search(r'sqs-gallery-aspect-ratio-(\w+)',c)
                extra={'per_row':int(pr.group(1)) if pr else 2,'aspect':ar.group(1) if ar else 'widescreen'}
            for it in items:
                if re.search(r'\.(gif|jpe?g|png)$',it['alt'],re.I): it['alt']=''
            blocks.append({'type':'gallery','design':design.group(1) if design else '?','items':items,**extra})
        elif 'sqs-block-image' in cls:
            items=[]
            for im in re.finditer(r'<img[^>]*data-image="([^"]+)"[^>]*>',c):
                alt=unesc((re.search(r'alt="([^"]*)"',im.group(0)) or [0,''])[1]).strip(); items.append({'src':im.group(1).split('?')[0],'alt':alt,'href':None,'caption':''})
            a=re.search(r'<a\s[^>]*?href="([^"]+)"',c)
            if a and items: items[0]['href']=unesc(a.group(1))
            blocks.append({'type':'image','items':items})
        elif 'sqs-block-spacer' in cls: blocks.append({'type':'spacer'})
        else: blocks.append({'type':'other','cls':cls[:80]})
    full=open(fn(s)).read()
    title=re.search(r'<title>([^<]*)',full); t=unesc(title.group(1)).replace(' — WIN BROOKS','').strip()
    json.dump({'slug':slugof(s),'title':t,'blocks':blocks},open(f"{R}/content/{slugof(s)}.json",'w'),indent=1,ensure_ascii=False)
    out_report[slugof(s)]=[(b['type']+(':'+b.get('design','') if b['type']=='gallery' else '')+(f"({len(b['items'])})" if 'items' in b else '')) for b in blocks]
for k,v in out_report.items(): print(k,v)
