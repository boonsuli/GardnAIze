import argparse, csv, hashlib, io, random, zipfile
from pathlib import Path
from PIL import Image, ImageOps, ImageFilter, ImageEnhance, ImageDraw
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("zip",type=Path)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--seed",type=int,default=20261213)
    a=p.parse_args()
    out=a.output
    out.mkdir(parents=True,exist_ok=False)
    (out/"candidates").mkdir()
    rng=random.Random(a.seed)
    rows=[]; seen=set()
    with zipfile.ZipFile(a.zip) as z:
        names=sorted(n for n in z.namelist() if not n.endswith("/") and Path(n).suffix.lower() in {".jpg",".jpeg",".png",".webp"})
        rng.shuffle(names)
        for n in names:
            raw=z.read(n)
            h=sha(raw)
            if h in seen: continue
            seen.add(h)
            im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
            im.thumbnail((1200,1200))
            w,t=im.size
            i=len(rows)
            kind=["gaussian_blur","motion_blur","underexposure","overexposure","obstruction"][i%5]
            if kind=="gaussian_blur":
                r=round(min(w,t)*.15,2); result=im.filter(ImageFilter.GaussianBlur(r)); params=f"radius={r}"
            elif kind=="motion_blur":
                # Average horizontally shifted images, with reflected edge padding.
                import numpy as np
                x=np.asarray(im,dtype=np.float32); k=max(3,int(w*.55))|1
                pad=np.pad(x,((0,0),(k//2,k//2),(0,0)),mode="reflect")
                c=np.concatenate([np.zeros((t,1,3),dtype=np.float64),np.cumsum(pad,axis=1,dtype=np.float64)],axis=1)
                result=Image.fromarray(((c[:,k:]-c[:,:-k])/k).astype("uint8")).filter(ImageFilter.GaussianBlur(min(w,t)*.045))
                params=f"horizontal_kernel={k}; gaussian_radius={min(w,t)*.045}"
            elif kind=="underexposure":
                result=ImageEnhance.Brightness(im).enhance(.035); params="brightness=0.035"
            elif kind=="overexposure":
                result=Image.blend(ImageEnhance.Brightness(im).enhance(3),Image.new("RGB",im.size,"white"),.85); params="brightness=3; white_blend=0.85"
            else:
                mask=Image.new("L",im.size); d=ImageDraw.Draw(mask)
                d.ellipse((-w*.8,-t*.7,w*1.04,t*1.65),fill=255)
                mask=mask.filter(ImageFilter.GaussianBlur(min(w,t)*.055))
                color=(rng.randint(65,145),rng.randint(25,65),rng.randint(20,50))
                result=Image.composite(Image.new("RGB",im.size,color),im,mask); params=f"ellipse=(-.8w,-.7h,1.04w,1.65h); color={color}; feather=.055*min"
            name=f"unusable_{i+1:03d}_{h[:12]}.jpg"
            dest=out/"candidates"/name
            result.save(dest,quality=90)
            rows.append(dict(id=i+1,path=f"candidates/{name}",source_name=n,source_sha256=h,sha256=sha(dest.read_bytes()),transform=kind,parameters=params,seed=a.seed,label="unusable",review_status="pending",proposed_split="",license_status="unverified",origin="user_supplied",synthetic=True))
    with (out/"candidates.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(f"{len(rows)} candidates; human review and historical duplicate checks required.")
if __name__=="__main__": main()
