import argparse, io, re, time
from html import unescape
from urllib.parse import urlparse
from dataset_common import *
QUERIES={'not_garden':['living room interior','indoor houseplants','flower macro photography','natural forest','mountain landscape','urban street buildings','beach landscape','car parking','plant nursery greenhouse','animal closeup','everyday objects'], 'unusable':['out of focus photograph','motion blur photograph','underexposed photograph','overexposed photograph','camera lens obstruction','blurred outdoor photograph']}
def clean(s): return unescape(re.sub('<[^>]+>','',s or '')).strip()
def license_ok(s): return s.lower().strip() in {'cc0','cc0 1.0','cc by','cc by 2.0','cc by 2.5','cc by 3.0','cc by 4.0','by','public domain','pdm'}
def get(session,url,**kw):
    time.sleep(1); r=session.get(url,timeout=(10,30),**kw); r.raise_for_status(); return r

def candidates(session,provider,q,page):
    if provider=='openverse':
        d=get(session,'https://api.openverse.org/v1/images/',params={'q':q,'license':'cc0,by,pdm','page_size':20,'page':page,'mature':'false'}).json()
        for x in d.get('results',[]):
            yield dict(download=x.get('url'),url=x.get('foreign_landing_url'),author=x.get('creator') or '',license=x.get('license') or '',license_url=x.get('license_url') or '')
    else:
        d=get(session,'https://commons.wikimedia.org/w/api.php',params={'action':'query','format':'json','generator':'search','gsrsearch':q+' filetype:bitmap','gsrnamespace':6,'gsrlimit':20,'gsroffset':(page-1)*20,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':1000}).json()
        for x in d.get('query',{}).get('pages',{}).values():
            for i in x.get('imageinfo',[]):
                m=i.get('extmetadata',{}); v=lambda k:clean(m.get(k,{}).get('value',''))
                yield dict(download=i.get('thumburl') or i.get('url'),url=i.get('descriptionurl'),author=v('Artist'),license=v('LicenseShortName'),license_url=v('LicenseUrl'))
def main():
    p=argparse.ArgumentParser(); p.add_argument('--not-garden',type=int,default=120); p.add_argument('--unusable',type=int,default=40); p.add_argument('--pages',type=int,default=3); p.add_argument('--dry-run',action='store_true'); p.add_argument('--contact',default=''); a=p.parse_args()
    targets={'not_garden':a.not_garden,'unusable':a.unusable}
    if a.dry_run: print(targets,QUERIES); return
    if not a.contact: p.error('--contact requis (email de contact pour User-Agent)')
    session=requests.Session(); session.headers['User-Agent']='GardnAIzeDataset/1.0 ('+a.contact+')'; rows=read_rows(MAN); known=hashes(); errors=[]
    for label,target in targets.items():
        count=lambda:sum(r['label']==label and r['synthetic']!='yes' and (ROOT/r['path']).is_file() for r in rows)
        seen={r['url'] for r in rows}; blocked=set()
        for page in range(1,a.pages+1):
            for q in QUERIES[label]:
                for provider in ('commons','openverse'):
                    if count()>=target: break
                    if provider in blocked: continue
                    try:
                        quota=max(1,(target+len(QUERIES[label])-1)//len(QUERIES[label])//2); added=0
                        for x in candidates(session,provider,q,page):
                            if count()>=target or added>=quota: break
                            if not x['url'] or x['url'] in seen or not license_ok(x['license']) or not x['license_url'] or (x['license'].lower().startswith(('cc by','by')) and not x['author']): continue
                            url=x.pop('download'); seen.add(x['url'])
                            if not url or urlparse(url).scheme!='https': continue
                            try:
                                with get(session,url,stream=True) as response:
                                    buf=bytearray()
                                    for chunk in response.iter_content(65536):
                                        buf.extend(chunk)
                                        if len(buf)>15_000_000: raise ValueError('image too large')
                                with Image.open(io.BytesIO(buf)) as src:
                                    im=ImageOps.exif_transpose(src).convert('RGB'); im.thumbnail((1200,1200))
                                if min(im.size)<160: continue
                                if store(im,dict(x,label=label,source=provider,synthetic='no'),rows,known): added+=1; print(label,count(),'/',target,flush=True)
                            except (requests.RequestException,OSError,ValueError,Image.DecompressionBombError) as e: errors.append(str(e))
                    except requests.RequestException as e:
                        errors.append(str(e)); print(provider,e)
                        if e.response is not None and e.response.status_code in (403,429): blocked.add(provider)
                if count()>=target: break
            if count()>=target: break
        print(label,count(),'/',target)
    report('acquisition_report.json',{'targets':targets,'counts':{k:sum(r['label']==k and r['synthetic']!='yes' and (ROOT/r['path']).is_file() for r in rows) for k in targets},'errors':errors})
if __name__=='__main__': main()
