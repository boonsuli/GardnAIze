"""Offline by default; explicit paid calls, independent reviews and persistent evidence."""
import argparse
import base64
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit, quote, urlencode, unquote
from urllib.request import Request, urlopen
from io import BytesIO

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"botanical_id","image_sha256","taxon_verdict","representative","cultivar_status","visible_features","justification"}

def validate(result, identity):
    if not isinstance(result,dict) or set(result)!=FIELDS:
        raise ValueError("Invalid response fields")
    if any(result[k]!=identity[k] for k in ("botanical_id","image_sha256")):
        raise ValueError("Identity mismatch")
    for k, allowed in {"taxon_verdict":{"CONSISTENT","INCONSISTENT","UNCERTAIN"},"representative":{"YES","NO","UNCERTAIN"},"cultivar_status":{"NOT_OBVIOUS","SPECIFIC","UNCERTAIN"}}.items():
        if result[k] not in allowed: raise ValueError(k)
    if not isinstance(result["visible_features"],list) or not all(isinstance(x,str) and x.strip() for x in result["visible_features"]):
        raise ValueError("Invalid features")
    if not isinstance(result["justification"],str) or not result["justification"].strip():
        raise ValueError("Missing justification")
    return result

def write(path, data):
    with path.open("x",encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)

def normalize_commons_url(url):
    if url.startswith("//"):
        url="https:"+url
    elif url.startswith("http://"):
        url="https://"+url[7:]
    parts=urlsplit(url)
    if parts.scheme!="https" or parts.hostname not in {"upload.wikimedia.org","thumb.wikimedia.org"} or parts.username is not None or parts.password is not None or parts.port not in (None,443):
        raise ValueError(f"Untrusted image URL: scheme={parts.scheme!r}, host={parts.hostname!r}")
    return url

def download_image(url):
    url=normalize_commons_url(url)
    req=Request(url,headers={"User-Agent":"GardnAIze image review/1.0 (https://github.com/boonsuli/GardnAIze)"})
    with urlopen(req,timeout=60) as r:
        if normalize_commons_url(r.geturl())!=r.geturl(): raise ValueError("Unexpected redirect")
        raw=r.read(25*1024*1024+1)
    return raw

MAX_JPEG_BYTES = 1_000_000

def normalize_jpeg(raw):
    from PIL import Image, ImageOps
    with Image.open(BytesIO(raw)) as source:
        im=ImageOps.exif_transpose(source).convert("RGB")
        im.thumbnail((1024,1024))
        for quality in (85,75,65,55,45):
            out=BytesIO()
            im.save(out,format="JPEG",quality=quality,optimize=True)
            if out.tell()<=MAX_JPEG_BYTES:
                return out.getvalue()
    raise ValueError("Cannot normalize image within 1 MB")

def image_bytes(url, filename):
    if urlsplit(url).scheme!="https" or urlsplit(url).hostname!="upload.wikimedia.org":
        raise ValueError("Untrusted image URL")
    params=urlencode({"action":"query","titles":"File:"+filename,"prop":"imageinfo","iiprop":"url|size","iiurlwidth":1024,"format":"json","formatversion":2})
    req=Request("https://commons.wikimedia.org/w/api.php?"+params,headers={"User-Agent":"GardnAIze image review/1.0 (https://github.com/boonsuli/GardnAIze)"})
    with urlopen(req,timeout=60) as response:
        info=json.load(response)["query"]["pages"][0]["imageinfo"][0]
    if unquote(normalize_commons_url(info["url"]))!=unquote(url): raise ValueError("Thumbnail source mismatch")
    downloaded_url=info.get("thumburl")
    if not downloaded_url:
        if max(info["width"],info["height"])>1024 or info["size"]>MAX_JPEG_BYTES:
            raise ValueError("No suitable thumbnail available")
        downloaded_url=url
    downloaded_url=normalize_commons_url(downloaded_url)
    raw=download_image(downloaded_url)
    if len(raw)>25*1024*1024: raise ValueError("Thumbnail too large")
    downloaded_hash=hashlib.sha256(raw).hexdigest()
    original_hash=downloaded_hash if downloaded_url==url else None
    return normalize_jpeg(raw),original_hash,downloaded_url,downloaded_hash

def request_review(provider,model,key,prompt,encoded,max_tokens):
    if provider=="gemini":
        url="https://generativelanguage.googleapis.com/v1beta/models/"+quote(model,safe="")+":generateContent"
        payload={"contents":[{"parts":[{"text":prompt},{"inline_data":{"mime_type":"image/jpeg","data":encoded}}]}],"generationConfig":{"responseMimeType":"application/json","maxOutputTokens":max_tokens}}
        headers={"x-goog-api-key":key}
    else:
        url="https://api.anthropic.com/v1/messages"
        payload={"model":model,"max_tokens":max_tokens,"messages":[{"role":"user","content":[{"type":"text","text":prompt},{"type":"image","source":{"type":"base64","media_type":"image/jpeg","data":encoded}}]}]}
        headers={"x-api-key":key,"anthropic-version":"2023-06-01"}
    req=Request(url,data=json.dumps(payload).encode(),headers={**headers,"Content-Type":"application/json"})
    with urlopen(req,timeout=180) as r:
        return json.load(r)

def parse(provider,raw):
    if provider=="gemini":
        c=raw["candidates"][0]
        if c.get("finishReason")!="STOP": raise ValueError("Incomplete Gemini response")
        text="".join(p.get("text","") for p in c["content"]["parts"] if not p.get("thought"))
    else:
        if raw.get("stop_reason")!="end_turn": raise ValueError("Incomplete Claude response")
        text="".join(p["text"] for p in raw["content"] if p["type"]=="text")
    return json.loads(text)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--provider",choices=["gemini","claude"],required=True)
    p.add_argument("--model",required=True)
    p.add_argument("--max-requests",type=int,default=5)
    p.add_argument("--max-output-tokens",type=int,default=2048)
    p.add_argument("--allow-paid-api",action="store_true")
    p.add_argument("--confirm-api-spend")
    a=p.parse_args()
    if not 1<=a.max_requests<=78 or not 256<=a.max_output_tokens<=8192: p.error("Invalid limits")
    key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") if a.provider=="gemini" else os.getenv("ANTHROPIC_API_KEY")
    if a.allow_paid_api and (not key or a.confirm_api_spend!="I_AUTHORIZE_IMAGE_REVIEW_API_COST"): p.error("Missing key or spend confirmation")
    data=json.loads(a.input.read_text())
    template=(ROOT/"prompts"/f"{a.provider}-image-review-v1.md").read_text()
    calls=0
    failures=[]
    for bid,plant in data.items():
        if not re.fullmatch(r"gdai-plant-[0-9]{6}",bid): raise ValueError("Invalid botanical ID")
        if not plant["candidates"]: continue
        f=plant["candidates"][0]
        folder=a.output/bid
        dest=folder/f"{a.provider}-review.json"
        if dest.exists(): continue
        print(bid,plant["scientific_name"],f["filename"])
        if not a.allow_paid_api or calls>=a.max_requests: continue
        folder.mkdir(parents=True,exist_ok=True)
        cache=folder/"review-image.jpg"
        evidence=folder/"image-evidence.json"
        if not cache.exists():
            if a.provider=="claude": raise ValueError("Run Gemini first to cache identical image bytes")
            content,original_hash,downloaded_url,downloaded_hash=image_bytes(f["original_url"],f["filename"])
            cache.write_bytes(content)
            write(evidence,{"filename":f["filename"],"source_page_url":f["source_page_url"],"original_url":f["original_url"],"original_sha256":original_hash,"downloaded_url":downloaded_url,"downloaded_sha256":downloaded_hash,"image_sha256":hashlib.sha256(content).hexdigest()})
        content=cache.read_bytes()
        if len(content)>MAX_JPEG_BYTES: raise ValueError("Cached JPEG exceeds 1 MB; preserve evidence and requalify separately")
        ev=json.loads(evidence.read_text())
        identity={"botanical_id":bid,"image_sha256":hashlib.sha256(content).hexdigest()}
        if ev["image_sha256"]!=identity["image_sha256"] or any(ev[k]!=f[k] for k in ("filename","source_page_url","original_url")): raise ValueError("Cached image mismatch")
        prompt=template+"\n<input_data>\n"+json.dumps({**identity,"scientific_name":plant["scientific_name"]},ensure_ascii=False)+"\n</input_data>"
        run=folder/f"{a.provider}-run"
        attempt=1
        while run.exists():
            attempt+=1
            run=folder/f"{a.provider}-run-{attempt}"
        run.mkdir(exist_ok=False)
        (run/"prompt.txt").write_text(prompt)
        write(run/"request.json",{**identity,"model":a.model,"max_output_tokens":a.max_output_tokens,"prompt_version":"v1"})
        calls+=1
        raw=request_review(a.provider,a.model,key,prompt,base64.b64encode(content).decode(),a.max_output_tokens)
        write(run/"response-raw.json",raw)
        write(run/"usage.json",raw.get("usageMetadata" if a.provider=="gemini" else "usage",{}))
        try:
            result=validate(parse(a.provider,raw),identity)
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            write(run/"review-error.json",{"error_type":type(exc).__name__,"message":str(exc)})
            failures.append(bid)
            print("REVIEW FAILED:",bid,type(exc).__name__,str(exc))
            continue
        write(dest,result)
    print("Paid requests started:",calls)
    print("Failed reviews:",failures)
    if failures:
        raise SystemExit(1)

if __name__=="__main__":
    main()
