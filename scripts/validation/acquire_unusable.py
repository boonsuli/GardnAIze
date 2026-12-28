#!/usr/bin/env python3
"""Download Wikimedia Commons candidates for complementary evaluation, not training."""
import argparse
import csv
import hashlib
import html
import io
import re
import time
from pathlib import Path
import requests
from PIL import Image, ImageOps

API = 'https://commons.wikimedia.org/w/api.php'
CATEGORIES = ['Blurred images', 'Underexposed images', 'Overexposed images', 'Photographic errors']
FIELDS = ['path', 'proposed_split', 'label', 'review_status', 'category', 'title', 'source_url', 'download_url', 'author', 'license', 'license_url', 'sha256', 'source_sha256']

def clean(value):
    return html.unescape(re.sub(r'<[^>]+>', ' ', value or '')).strip()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--contact', required=True, help='Contact email for Wikimedia User-Agent')
    p.add_argument('--output', type=Path, default=Path('datasets/validation/resnet18/v3/complementary_run02_candidates'))
    p.add_argument('--existing', type=Path, default=Path('datasets'))
    p.add_argument('--per-category', type=int, default=20)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    manifest = a.output / 'candidates.csv'
    if manifest.exists():
        raise SystemExit('Manifest already exists. Choose a new --output directory to avoid overwriting provenance.')
    session = requests.Session()
    session.headers['User-Agent'] = f'GardnAIzeEvaluation/1.0 ({a.contact})'
    seen = set()
    for f in a.existing.rglob('*'):
        if f.is_file() and f.suffix.lower() in {'.jpg','.jpeg','.png','.webp','.bmp','.gif'}:
            seen.add(hashlib.sha256(f.read_bytes()).hexdigest())
    def get(url, **kwargs):
        for attempt in range(4):
            try:
                r = session.get(url, timeout=60, **kwargs)
                r.raise_for_status()
                return r
            except requests.RequestException:
                if attempt == 3: raise
                time.sleep(5 * (attempt+1))
    total = 0
    with manifest.open('w', newline='', encoding='utf-8') as fp:
        writer = csv.DictWriter(fp, fieldnames=FIELDS)
        writer.writeheader()
        for category in CATEGORIES:
            count = 0
            continuation = {}
            while count < a.per_category:
                params = dict(action='query', generator='categorymembers', gcmtitle='Category:'+category, gcmtype='file', gcmlimit=50, prop='imageinfo', iiprop='url|extmetadata|mime', iiurlwidth=1024, format='json', formatversion=2, maxlag=5, **continuation)
                data = get(API, params=params).json()
                if 'error' in data: raise RuntimeError(data['error'])
                for page in data.get('query', {}).get('pages', []):
                    if count >= a.per_category: break
                    info = next(iter(page.get('imageinfo', [])), {})
                    meta = info.get('extmetadata', {})
                    def m(k): return clean(meta.get(k, {}).get('value', ''))
                    license_name = m('LicenseShortName')
                    if license_name not in {'CC0','CC0 1.0','Public domain','CC BY 4.0','CC BY 3.0','CC BY 2.0','CC BY-SA 4.0','CC BY-SA 3.0','CC BY-SA 2.0'}: continue
                    if info.get('mime') not in {'image/jpeg','image/png','image/webp'}: continue
                    url = info.get('thumburl') or info.get('url')
                    if not url: continue
                    try:
                        time.sleep(1)
                        raw = get(url).content
                        source_hash = hashlib.sha256(raw).hexdigest()
                        if source_hash in seen: continue
                        with Image.open(io.BytesIO(raw)) as im:
                            im = ImageOps.exif_transpose(im).convert('RGB')
                            if min(im.size) < 224: continue
                            buf = io.BytesIO(); im.save(buf, format='JPEG', quality=95)
                        payload = buf.getvalue(); digest = hashlib.sha256(payload).hexdigest()
                        if digest in seen: continue
                        filename = f'unusable_candidate_{digest[:16]}.jpg'
                        (a.output / filename).write_bytes(payload)
                        writer.writerow(dict(path=filename, proposed_split='', label='unusable', review_status='pending', category=category, title=page['title'], source_url=info.get('descriptionurl',''), download_url=url, author=m('Artist'), license=license_name, license_url=m('LicenseUrl'), sha256=digest, source_sha256=source_hash))
                        fp.flush(); seen.update([digest, source_hash]); count += 1; total += 1
                        print(f'{category}: {count}/{a.per_category} — {filename}', flush=True)
                    except (requests.RequestException, OSError, ValueError) as e:
                        print(f'Skipped {page.get("title")}: {e}', flush=True)
                continuation = data.get('continue', {})
                if not continuation: break
                time.sleep(1)
            print(f'Category complete: {category}: {count}')
    print(f'{total} candidates saved in {a.output}. Review visually, verify licenses and near duplicates, then select 18 val and 19 test. No split assigned automatically.')

if __name__ == '__main__':
    main()
