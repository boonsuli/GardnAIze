"""Read-only botanical enrichment, independent of model inference."""
import json
from pathlib import Path

class BotanicalMetadata:
    def __init__(self, directory=None):
        self.entries = {}
        if directory is None:
            return
        root = Path(directory)
        data = json.loads((root / "plant-metadata-runtime.json").read_text())
        mapping = json.loads((root / "model-plant-mapping.json").read_text())
        if data["schema_version"] != 1 or mapping["schema_version"] != 1:
            raise ValueError("Unsupported botanical metadata schema")
        plants = {p["botanical_id"]: p for p in data["plants"]}
        if len(plants) != len(data["plants"]):
            raise ValueError("Duplicate botanical identity")
        for m in mapping["mappings"]:
            key = (m["model_id"], m["plant_id"])
            p = plants[m["botanical_id"]]
            if key in self.entries or p["scientific_name"] != m["scientific_name"]:
                raise ValueError("Invalid botanical mapping")
            self.entries[key] = p

    def enrich(self, model_id, results):
        enriched = []
        for result in results:
            item = dict(result)
            p = self.entries.get((model_id, item["plant_id"]))
            if p is not None and p["scientific_name"] == item["scientific_name"]:
                image = p["image"]
                item.update(botanical_id=p["botanical_id"],
                            common_names=p["common_names"],
                            image={k: image[k] for k in ("image_id", "author", "license",
                                   "license_url", "source_page_url", "attribution")} if image else None)
            enriched.append(item)
        return enriched
