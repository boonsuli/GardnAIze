"""Collect Commons file metadata for Wikidata P18 candidates; never approve images automatically."""
import argparse
import json
import time
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from html.parser import HTMLParser

LICENSES = {
    "cc0-1.0":"https://creativecommons.org/publicdomain/zero/1.0/",
    **{f"cc-{kind}-{version}":f"https://creativecommons.org/licenses/{kind}/{version}/"
       for kind in ("by","by-sa") for version in ("2.0","2.5","3.0","4.0")}
}

class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
    def handle_data(self,data):
        self.parts.append(data)

def plain(value):
    p=PlainText()
    p.feed(value or "")
    return " ".join(" ".join(p.parts).split())

def screen(info):
    ext=info.get("extmetadata",{})
    def val(k):
        return ext.get(k,{}).get("value","")
    license_id=val("License").lower()
    license_url=val("LicenseUrl")
    author=plain(val("Artist"))
    reasons=[]
    if license_id not in LICENSES or license_url.rstrip("/") != LICENSES.get(license_id,"").rstrip("/"):
        reasons.append("LICENSE_NOT_ALLOWLISTED")
    if not author or author.lower() in {"unknown","unknown author","not provided"}:
        reasons.append("AUTHOR_MISSING")
    if val("Restrictions").strip():
        reasons.append("ADDITIONAL_RESTRICTIONS")
    if info.get("mime") not in {"image/jpeg","image/png","image/webp"}:
        reasons.append("UNSUPPORTED_FORMAT")
    if min(info.get("width",0),info.get("height",0))<400:
        reasons.append("LOW_RESOLUTION")
    if not info.get("url") or not info.get("descriptionurl"):
        reasons.append("SOURCE_MISSING")
    return dict(status="REJECTED_OR_REVIEW" if reasons else "LICENSE_SCREEN_PASSED",reasons=reasons,author=author,license=license_id,license_url=license_url,original_url=info.get("url"),source_page_url=info.get("descriptionurl"),width=info.get("width"),height=info.get("height"),taxon_match_status="PENDING_VISUAL_REVIEW")

def lookup(filename):
    url="https://commons.wikimedia.org/w/api.php?"+urlencode({"action":"query","titles":"File:"+filename,"prop":"imageinfo","iiprop":"url|size|mime|sha1|extmetadata","format":"json","formatversion":"2","redirects":"1","maxlag":"5"})
    req=Request(url,headers={"User-Agent":"GardnAIze botanical metadata research/1.0 (https://github.com/boonsuli/GardnAIze)"})
    with urlopen(req,timeout=40) as response:
        raw=json.load(response)
    if "error" in raw:
        raise ValueError(str(raw["error"]))
    pages=raw.get("query",{}).get("pages",[])
    info=pages[0].get("imageinfo",[]) if len(pages)==1 else []
    result=screen(info[0]) if info else {"status":"FILE_NOT_FOUND"}
    return dict(filename=filename,source_url=url,retrieved_at=datetime.now(timezone.utc).isoformat(),raw=raw,**result)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--online",action="store_true")
    parser.add_argument("--limit",type=int,default=5)
    args=parser.parse_args()
    if args.output.exists(): parser.error("Output already exists")
    if not 1<=args.limit<=78: parser.error("Invalid limit")
    data=json.loads(args.input.read_text(encoding="utf-8"))
    report={}
    for botanical_id,entry in list(data.items())[:args.limit]:
        files=[]
        if args.online and entry.get("status")=="MATCHED":
            for filename in dict.fromkeys(entry.get("images",[])):
                try:
                    files.append(lookup(filename))
                except (OSError,ValueError) as exc:
                    files.append(dict(filename=filename,status="LOOKUP_ERROR",error=str(exc)))
                time.sleep(.5)
        report[botanical_id]={"qid":entry.get("qid"),"files":files,"commons_categories":entry.get("commons_categories",[])}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8") as fh:
        json.dump(report,fh,ensure_ascii=False,indent=2)
    from collections import Counter
    print("Plants:",len(report))
    print(Counter(f["status"] for p in report.values() for f in p["files"]))
    print("Plants with screened candidates:",sum(any(f["status"]=="LICENSE_SCREEN_PASSED" for f in p["files"]) for p in report.values()))

if __name__=="__main__":
    main()
