"""Remove nonconforming documentary URLs without inventing evidence."""
from copy import deepcopy
import re


def normalize_sources(payload):
    result = deepcopy(payload)
    corrections = []
    for plant in result["profiles"]:
        for key, trait in plant["traits"].items():
            urls = trait["source_urls"]
            if not isinstance(urls, list) or not all(isinstance(u, str) for u in urls):
                continue  # Let strict schema validation reject malformed types.
            valid = [u for u in urls if re.match(r"^https?://[^\s/]+/[^\s]+", u)]
            if valid == urls:
                continue
            corrections.append({"plant": plant["scientific_name"], "trait": key,
                                "removed_urls": [u for u in urls if u not in valid]})
            trait["source_urls"] = valid
            trait["evidence_status"] = "UNKNOWN"
            if key == "french_nursery_availability":
                trait["value"] = None
            trait["notes"] += " Non-specific source removed during offline structural repair."
    return result, corrections
