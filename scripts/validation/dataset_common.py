import csv, hashlib, io, json, os, time
from pathlib import Path
import requests
from PIL import Image, ImageOps
import imagehash
ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'datasets/validation/resnet18/v3'
MAN=DATA/'acquisition_manifest.csv'
FIELDS='path sha256 label source url author license license_url group_id parent_sha256 synthetic transformation'.split()
EXT={'.jpg','.jpeg','.png','.webp'}
Image.MAX_IMAGE_PIXELS=40_000_000

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read_rows(p):
    if not p.exists(): return []
    with p.open(newline='',encoding='utf-8') as f: return list(csv.DictReader(f))
def save_rows(rows):
    DATA.mkdir(parents=True,exist_ok=True)
    tmp=MAN.with_suffix('.tmp')
    with tmp.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    tmp.replace(MAN)
def hashes():
    out=[]
    for folder in [ROOT/'ai-service/plant-ingestion/inputs/images',ROOT/'ai-service/plant-ingestion/inputs/images-other',DATA/'incoming']:
        for p in folder.rglob('*'):
            if p.is_file() and p.suffix.lower() in EXT:
                try:
                    with Image.open(p) as im: out.append((sha(p),imagehash.phash(ImageOps.exif_transpose(im).convert('RGB'))))
                except (OSError,ValueError): continue
    return out

def store(im,meta,rows,known,near=True):
    b=io.BytesIO(); im.convert('RGB').save(b,format='JPEG',quality=90); raw=b.getvalue()
    h=hashlib.sha256(raw).hexdigest(); ph=imagehash.phash(im)
    if any(h==s or (near and ph-q<=6) for s,q in known): return False
    p=DATA/'incoming'/meta['label']/(h+'.jpg'); p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists(): return False
    tmp=p.with_suffix('.tmp'); tmp.write_bytes(raw); tmp.replace(p)
    meta.update(path=str(p.relative_to(ROOT)),sha256=h); meta['group_id']=meta.get('group_id') or h
    rows.append({k:meta.get(k,'') for k in FIELDS}); save_rows(rows); known.append((h,ph)); return True

def report(name, data):
    DATA.mkdir(parents=True,exist_ok=True); (DATA/name).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
