import argparse,csv,hashlib,io,zipfile
from pathlib import Path
from PIL import Image,ImageOps,ImageEnhance

def sha(b): return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('sources',type=Path);p.add_argument('folder',type=Path);a=p.parse_args()
 manifest=a.folder/'candidates.csv'; rows=list(csv.DictReader(manifest.open(encoding='utf-8')))
 assert len(rows)==51 and len({r['path'] for r in rows})==51
 for r in rows: assert sha((a.folder/r['path']).read_bytes())==r['sha256'],r['path']
 updates=[]
 with zipfile.ZipFile(a.sources) as z:
  for r in rows:
   if r['transform']!='overexposure': continue
   raw=z.read(r['source_name']); assert sha(raw)==r['source_sha256']
   im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB');im.thumbnail((1200,1200))
   result=Image.blend(ImageEnhance.Brightness(im).enhance(8),Image.new('RGB',im.size,'white'),.98)
   b=io.BytesIO();result.save(b,format='JPEG',quality=90);data=b.getvalue()
   r['sha256']=sha(data);r['parameters']='brightness=8; white_blend=0.98';r['review_status']='pending';r['proposed_split']='';updates.append((a.folder/r['path'],data))
 assert len(updates)==10
 assert len({r['sha256'] for r in rows})==51
 for path,data in updates:path.write_bytes(data)
 with manifest.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 for r in rows:assert sha((a.folder/r['path']).read_bytes())==r['sha256']
 print('10 updated; 51 hashes verified')
if __name__=='__main__':main()
