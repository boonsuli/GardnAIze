#!/usr/bin/env python3
"""Acquire independent garden sources and generate a synthetic robustness candidate pool."""
import argparse, csv, hashlib, io, random, re, html, time
from pathlib import Path
import requests
from PIL import Image, ImageOps, ImageFilter, ImageEnhance, ImageDraw, ImageChops

API = 'https://commons.wikimedia.org/w/api.php'
LICENSES = {'CC0','CC0 1.0','Public domain','CC BY 4.0','CC BY 3.0','CC BY 2.0','CC BY-SA 4.0','CC BY-SA 3.0','CC BY-SA 2.0'}
KINDS = ['gaussian_blur','motion_blur','underexposure','overexposure','obstruction']
FIELDS = ['path','proposed_split','label','review_status','category','title','source_url','download_url','author','license','license_url','sha256','source_sha256','source_path','source_pixel_sha256','source_pageid','transform_parameters','seed']
def sha(b): return hashlib.sha256(b).hexdigest()
def clean(s): return html.unescape(re.sub(r'<[^>]+>', ' ', s or '')).strip()
def pixels(im): return sha(str(im.size).encode()+im.tobytes())
def degrade(im, kind, rng):
    w,h=im.size
    if kind=='gaussian_blur':
        r=round(min(w,h)*rng.uniform(.10,.18),2); return im.filter(ImageFilter.GaussianBlur(r)),f'radius={r}'
    if kind=='motion_blur':
        n=41; dx=round(w*rng.uniform(.25,.45)); dy=round(h*rng.uniform(.10,.30)); out=im.copy()
        for i in range(1,n):
            shifted=im.transform(im.size,Image.Transform.AFFINE,(1,0,dx*(i/(n-1)-.5),0,1,dy*(i/(n-1)-.5)),fillcolor=(90,90,90))
            out=Image.blend(out,shifted,1/(i+1))
        return out,f'samples={n};dx={dx};dy={dy}'
    if kind=='underexposure':
        f=round(rng.uniform(.008,.035),4); return ImageEnhance.Brightness(im).enhance(f),f'factor={f}'
    if kind=='overexposure':
        f=round(rng.uniform(.94,.985),4); return Image.blend(im,Image.new('RGB',im.size,'white'),f),f'white_blend={f}'
    color=(rng.randint(45,110),rng.randint(20,65),rng.randint(15,50)); mask=Image.new('L',im.size,0); d=ImageDraw.Draw(mask); d.ellipse((-w,-h,w*1.12,h*1.25),fill=255); mask=mask.filter(ImageFilter.GaussianBlur(min(w,h)*.07)); return Image.composite(Image.new('RGB',im.size,color),im,mask),f'ellipse_obstruction;color={color}'

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--contact',required=True); p.add_argument('--count',type=int,default=60); p.add_argument('--seed',type=int,default=20261213); p.add_argument('--output',type=Path,default=Path('datasets/validation/resnet18/v3/complementary_run02_synthetic_candidates')); p.add_argument('--existing',type=Path,default=Path('datasets')); a=p.parse_args()
    if a.count<37: p.error('--count must be at least 37')
    if a.output.exists(): p.error('Output already exists; choose a fresh --output directory')
    rng=random.Random(a.seed); seen=set(); pix=set(); titles=set()
    for f in a.existing.rglob('*'):
        if f.is_file() and f.suffix.lower() in {'.jpg','.jpeg','.png','.webp','.bmp'}:
            try:
                seen.add(sha(f.read_bytes()))
                with Image.open(f) as im: pix.add(pixels(ImageOps.exif_transpose(im).convert('RGB')))
            except OSError: pass
        elif f.is_file() and f.suffix.lower()=='.csv':
            try:
                with f.open(encoding='utf-8-sig',newline='') as fp:
                    for row in csv.DictReader(fp):
                        for k in ('sha256','source_sha256'):
                            if row.get(k): seen.add(row[k])
                        if row.get('title'): titles.add(row['title'].casefold())
            except (OSError,UnicodeError,csv.Error): pass
    a.output.mkdir(parents=True); sources=a.output/'sources'; sources.mkdir()
    s=requests.Session(); s.headers['User-Agent']=f'GardnAIzeEvaluation/2.0 ({a.contact})'
    def get(url,**kw):
        for attempt in range(4):
            try:
                r=s.get(url,timeout=60,**kw); r.raise_for_status(); return r
            except requests.RequestException:
                if attempt==3: raise
                time.sleep(5*(attempt+1))
    queries=['private garden lawn shrubs','residential backyard garden','cottage garden flowers path','home garden patio plants','small urban garden lawn','domestic garden flower beds']
    count=0; pages=set(); kinds=KINDS*(a.count//5+1); kinds=kinds[:a.count]; rng.shuffle(kinds)
    with (a.output/'candidates.csv').open('w',newline='',encoding='utf-8') as fp:
        writer=csv.DictWriter(fp,fieldnames=FIELDS); writer.writeheader()
        for query in queries:
            continuation={}; quota=min(a.count,count+(a.count+len(queries)-1)//len(queries)) if query!=queries[-1] else a.count
            while count<quota:
                params=dict(action='query',generator='search',gsrsearch=query+' filetype:bitmap',gsrnamespace=6,gsrlimit=40,prop='imageinfo',iiprop='url|extmetadata|mime',iiurlwidth=1024,format='json',formatversion=2,**continuation)
                data=get(API,params=params).json()
                if 'error' in data: raise RuntimeError(data['error'])
                for page in data.get('query',{}).get('pages',[]):
                    if count>=quota: break
                    if page['pageid'] in pages or page['title'].casefold() in titles: continue
                    pages.add(page['pageid']); info=next(iter(page.get('imageinfo',[])),{}); meta=info.get('extmetadata',{})
                    def m(k): return clean(meta.get(k,{}).get('value',''))
                    lic=m('LicenseShortName'); url=info.get('thumburl') or info.get('url')
                    if lic not in LICENSES or not url or info.get('mime') not in {'image/jpeg','image/png','image/webp'} or (lic.startswith('CC BY') and not m('Artist')): continue
                    try:
                        time.sleep(1); raw=get(url).content; digest=sha(raw)
                        if digest in seen: continue
                        with Image.open(io.BytesIO(raw)) as src: im=ImageOps.exif_transpose(src).convert('RGB')
                        if min(im.size)<224 or pixels(im) in pix: continue
                        ph=pixels(im); im.thumbnail((1024,1024)); kind=kinds[count]; result,params=degrade(im,kind,rng)
                        buf=io.BytesIO(); result.save(buf,'JPEG',quality=95); payload=buf.getvalue(); outsha=sha(payload)
                        if outsha in seen: continue
                        name=f'unusable_candidate_{outsha[:16]}.jpg'; source=sources/f'{digest[:16]}.png'; im.save(source)
                        (a.output/name).write_bytes(payload)
                        writer.writerow(dict(path=name,proposed_split='',label='unusable',review_status='pending',category=kind,title=page['title'],source_url=info.get('descriptionurl',''),download_url=url,author=m('Artist'),license=lic,license_url=m('LicenseUrl'),sha256=outsha,source_sha256=digest,source_path=str(source.relative_to(a.output)),source_pixel_sha256=ph,source_pageid=page['pageid'],transform_parameters=params,seed=a.seed)); fp.flush(); seen.update([digest,outsha]); pix.add(ph); count+=1; print(f'{count}/{a.count}: {kind} {name}',flush=True)
                    except (OSError,ValueError,requests.RequestException) as e: print('Skipped:',e,flush=True)
                continuation=data.get('continue',{})
                if not continuation: break
            if count>=a.count: break
    print(f'{count} synthetic candidates. Review original garden sources, degraded images, licenses and near duplicates before assigning splits.')
    if count<a.count: raise SystemExit('Target not reached; review available candidates before another acquisition.')
if __name__=='__main__': main()
