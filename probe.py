import json, os, re, html, requests, sys
cfg=json.load(open('config.json'))
s=requests.Session()
s.headers.update({'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36','Accept-Language':'pt-BR,pt;q=0.9'})
results={}
last={}
def parse_hidden(page):
    out={}
    for m in re.finditer(r'<input[^>]*>', page):
        tag=m.group(0)
        if 'hidden' not in tag.lower(): continue
        n=re.search(r'name="([^"]*)"',tag)
        if not n: continue
        v=re.search(r'value="([^"]*)"',tag)
        out[n.group(1)]=html.unescape(v.group(1)) if v else ''
    return out
def parse_inputs(page):
    out={}
    for m in re.finditer(r'<input[^>]*>', page):
        tag=m.group(0)
        n=re.search(r'name="([^"]*)"',tag); v=re.search(r'value="([^"]*)"',tag)
        if n: out.setdefault(n.group(1), html.unescape(v.group(1)) if v else '')
        checked=('checked' in tag.lower())
        if n and checked: out[n.group(1)]=html.unescape(v.group(1)) if v else 'on'
    return out
for i,st in enumerate(cfg['steps']):
    method=st.get('method','GET').upper(); url=st['url']
    data=st.get('data')
    if st.get('form'):
        base=dict(last.get('hidden',{}))
        base.update(last.get('inputs',{}))
        base.update(st['form'])
        for k in st.get('unset',[]): base.pop(k,None)
        data=base
    try:
        r=s.request(method,url,data=data,headers=st.get('headers'),timeout=int(cfg.get('timeout',60)),allow_redirects=True)
        txt=r.text
    except Exception as e:
        results[st.get('name',f'step{i}')]={'error':repr(e)}
        continue
    if st.get('capture',True):
        last['hidden']=parse_hidden(txt); last['inputs']=parse_inputs(txt)
    rec={'status':r.status_code,'url':r.url,'headers':dict(r.headers),'len':len(r.content),'body':txt[:120000]}
    ct=r.headers.get('Content-Type','')
    if ('octet-stream' in ct) or ('pdf' in ct) or ('attachment' in r.headers.get('Content-Disposition','').lower()):
        import base64; rec['body_b64']=base64.b64encode(r.content).decode(); rec['body']='' 
    results[st.get('name',f'step{i}')]=rec
json.dump(results,open('results.json','w'),ensure_ascii=False)
print('done',{k:(v.get('status'),v.get('len'),v.get('error')) for k,v in results.items()})
