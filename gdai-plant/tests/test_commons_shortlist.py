import pytest
from enrichment.rescreen_commons import normalize_license, rescreen
from enrichment.shortlist_commons import shortlist

@pytest.mark.parametrize("kind",["by","by-sa"])
@pytest.mark.parametrize("version",["2.0","2.5","3.0","4.0"])
def test_license_versions(kind,version):
    identifier=f"cc-{kind}-{version}"
    url=f"https://creativecommons.org/licenses/{kind}/{version}/"
    assert normalize_license(identifier,url)==(identifier,url)

def test_cc0_alias():
    assert normalize_license("cc0","http://creativecommons.org/publicdomain/zero/1.0/deed.en")==("cc0-1.0","https://creativecommons.org/publicdomain/zero/1.0/")

@pytest.mark.parametrize("identifier,url",[
    ("cc-by-nc-4.0","https://creativecommons.org/licenses/by-nc/4.0/"),
    ("cc-by-4.0","https://example.org/licenses/by/4.0/"),
    ("cc-by-4.0","https://creativecommons.org/licenses/by-sa/4.0/"),
])
def test_reject_invalid_license(identifier,url):
    assert normalize_license(identifier,url) is None

def candidate(filename, restriction=""):
    info={"extmetadata":{"License":{"value":"cc-by-2.5"},"LicenseUrl":{"value":"https://creativecommons.org/licenses/by/2.5/"},"Artist":{"value":"Test author"},"Restrictions":{"value":restriction}},"mime":"image/jpeg","width":800,"height":600,"url":"https://upload.wikimedia.org/example.jpg","descriptionurl":"https://commons.wikimedia.org/wiki/File:Example.jpg"}
    return {"filename":filename,"status":"SCHEMA_EXTENSION_REQUIRED","raw":{"query":{"pages":[{"imageinfo":[info]}]}}}

def test_rescreen_old_license():
    assert rescreen(candidate("Acer campestre.jpg"))["status"]=="LICENSE_SCREEN_PASSED"

def test_shortlist_never_approves_and_keeps_restrictions():
    plant={"scientific_name":"Acer campestre","taxonomy":{"match_status":"EXACT_ACCEPTED","accepted_name":"Acer campestre","synonyms":[]}}
    rows=shortlist(plant,[candidate("promotional.jpg"),candidate("Acer campestre.jpg"),candidate("restricted.jpg","restricted")])
    assert len(rows)==2
    assert rows[0]["filename"]=="Acer campestre.jpg"
    assert all(r["review_status"]=="PENDING" and r["taxon_match_status"]=="PENDING_VISUAL_REVIEW" for r in rows)
    assert "POSSIBLY_UNREPRESENTATIVE" in rows[1]["review_flags"]
