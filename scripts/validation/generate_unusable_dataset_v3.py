import argparse, random
from PIL import ImageFilter, ImageEnhance, ImageDraw
import numpy as np
from dataset_common import *
KINDS=['blur','motion','dark','bright','obstruction','pixel','noise']
def degrade(im,kind,rng):
    im=im.copy(); im.thumbnail((1000,1000)); w,h=im.size
    if kind=='blur': return im.filter(ImageFilter.GaussianBlur(max(8,min(w,h)*.055)))
    if kind=='motion':
        arr=np.asarray(im,dtype=np.float32); n=max(15,w//12); padded=np.pad(arr,((0,0),(n//2,n-n//2),(0,0)),mode='edge'); return Image.fromarray(np.mean([padded[:,i:i+w] for i in range(n)],axis=0).astype('uint8'))
    if kind=='dark': return ImageEnhance.Brightness(im).enhance(.035)
    if kind=='bright': return Image.blend(im,Image.new('RGB',im.size,'white'),.94)
    if kind=='obstruction':
        ImageDraw.Draw(im).ellipse((-w,-h, int(w*.95),int(h*1.6)),fill=(85,48,35)); return im
    if kind=='pixel': return im.resize((12, max(1,round(12*h/w))),Image.Resampling.BOX).resize(im.size,Image.Resampling.NEAREST)
    arr=np.asarray(im,dtype=float); return Image.fromarray(np.clip(arr+np.random.default_rng(rng.randrange(2**32)).normal(0,100,arr.shape),0,255).astype('uint8'))
def main():
    p=argparse.ArgumentParser(); p.add_argument('--count',type=int,default=80); p.add_argument('--seed',type=int,default=42); p.add_argument('--dry-run',action='store_true'); a=p.parse_args(); rng=random.Random(a.seed)
    rows=read_rows(MAN); parents=[r for r in read_rows(DATA/'human_review.csv') if r['decision']=='ACCEPT' and r['rights_confirmed']=='yes' and r['label'] in ('garden','not_garden') and r['group_id'] and (ROOT/r['path']).is_file() and sha(ROOT/r['path'])==r['sha256']]; rng.shuffle(parents)
    existing=[r for r in rows if r['synthetic']=='yes' and (ROOT/r['path']).is_file()]; used={r['group_id'] for r in existing}; print('Parents eligible:',len(parents),'Existing:',len(existing),'Target:',a.count)
    if a.dry_run: return
    known=hashes(); n=len(existing)
    for r in parents:
        if n>=a.count: break
        if r['group_id'] in used: continue
        kind=KINDS[n%len(KINDS)]
        with Image.open(ROOT/r['path']) as src: im=degrade(ImageOps.exif_transpose(src).convert('RGB'),kind,rng)
        if store(im,dict(label='unusable',source='local_derivative',url=r['path'],license='parent rights confirmed in review; verify derivative permission',group_id=r['group_id'],parent_sha256=r['sha256'],synthetic='yes',transformation=kind),rows,known,near=False):
            n+=1; used.add(r['group_id'])
    print('Generated total:',n,'/',a.count); report('generation_report.json',{'target':a.count,'count':n,'seed':a.seed})
if __name__=='__main__': main()
