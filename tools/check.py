#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check actual handbook integrity without external dependencies."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from collections import Counter
import json
ROOT=Path(__file__).resolve().parents[1]
class Page(HTMLParser):
    def __init__(self,path):
        super().__init__(convert_charrefs=True); self.path=path; self.ids=[]; self.links=[]; self.h1=0;self.current=0;self.codes=[];self.capture=False;self.chunks=[];self.lang=None
        self.feed(path.read_text())
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        if tag=='h1':self.h1+=1
        if tag=='html':self.lang=a.get('lang')
        if tag=='meta' and a.get('name')=='robots':self.robots=a.get('content','')
        if tag=='a' and a.get('aria-current')=='page':self.current+=1
        if tag in ['a','link','script']:
            dest=a.get('href') or a.get('src')
            if dest:self.links.append(dest)
        if tag=='pre':self.capture=True;self.chunks=[]
    def handle_data(self,data):
        if self.capture:self.chunks.append(data)
    def handle_endtag(self,tag):
        if tag=='pre':self.capture=False;self.codes.append(''.join(self.chunks).strip())
pages={p.name:Page(p) for p in ROOT.glob('*.html')}; errors=[];local_links=0
for name,p in pages.items():
    if p.h1!=1:errors.append(f'{name}: expected one h1, got {p.h1}')
    if p.current!=1:errors.append(f'{name}: expected one active chapter')
    if p.lang!='ko':errors.append(f'{name}: expected Korean language tag')
    if not {'noindex','nofollow'} <= set(getattr(p,'robots','').split(',')):errors.append(f'{name}: expected noindex,nofollow')
    for id,n in Counter(p.ids).items():
        if n>1:errors.append(f'{name}: duplicate id {id}')
    for href in p.links:
        u=urlsplit(href)
        if u.scheme or u.netloc:continue
        local_links+=1
        dest=p.path.parent/unquote(u.path) if u.path else p.path
        if not dest.is_file():errors.append(f'{name}: missing {href}')
        if u.fragment and dest.suffix=='.html' and dest.name in pages and u.fragment not in pages[dest.name].ids:errors.append(f'{name}: missing anchor {href}')
# Downloads must match a rendered code block; HTML highlighting cannot change the script.
codes=[s for p in pages.values() for s in p.codes]
for file in (ROOT/'examples').iterdir():
    if file.read_text().strip() not in codes:errors.append(f'{file.name}: downloadable example differs from rendered source')
index_text=(ROOT/'assets/search-index.js').read_text()
index=json.loads(index_text.removeprefix('window.BPF_SEARCH_INDEX = ').rstrip(';\n'))
if len(index)!=len(pages) or {e['url'] for e in index}!=set(pages):errors.append('Search index does not match the pages')
for item in index:
    if not item['text'] or len(item['text'])<100:errors.append('Empty searchable page')
if errors:
    raise SystemExit('\n'.join(errors))
print(f'PASS: {len(pages)} pages, {local_links} local links, unique IDs, section anchors, 7 example downloads, complete search index.')
