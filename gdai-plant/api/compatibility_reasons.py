"""Post-prediction compatibility indicators, not RF feature attribution."""
def reasons_for(garden, plant):
    reasons = []
    for g, p, code in (
        ("sun_exposure", "sun_exposure", "SUN_EXPOSURE_MATCH"),
        ("soil_drainage", "soil_drainage", "SOIL_DRAINAGE_MATCH"),
        ("soil_texture", "soil_type", "SOIL_TYPE_MATCH"),
        ("planting_context", "planting_context", "PLANTING_CONTEXT_MATCH"),
    ):
        value = garden.get(g)
        if value is not None and value in (plant.get("plant_" + p) or []):
            reasons.append(code)
    winter = garden.get("minimum_winter_temperature_c")
    hardiness = plant.get("plant_hardiness_min_c")
    if winter is not None and hardiness is not None:
        reasons.append("HARDINESS_MATCH" if hardiness <= winter else "HARDINESS_CAUTION")
    levels = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
    for g, p, code in (
        ("water_availability", "water_need", "WATER"),
        ("maintenance_preference", "maintenance_level", "MAINTENANCE"),
    ):
        a, b = garden.get(g), plant.get("plant_" + p)
        if a in levels and b in levels:
            reasons.append(code + ("_MATCH" if levels[b] <= levels[a] else "_CAUTION"))
    for g, p, code in (
        ("maximum_height_cm", "height_cm", "HEIGHT"),
        ("maximum_spread_cm", "spread_cm", "SPREAD"),
    ):
        limit, bounds = garden.get(g), plant.get("plant_" + p)
        if limit is not None and bounds and bounds[-1] is not None:
            reasons.append(code + ("_MATCH" if bounds[-1] <= limit else "_CAUTION"))
    if garden.get("evergreen_preferred") is True:
        evergreen = plant.get("plant_evergreen")
        if evergreen is not None:
            reasons.append("EVERGREEN_MATCH" if evergreen is True else "EVERGREEN_CAUTION")
    return reasons

def add_reasons(results, garden, catalogue):
    plants = {p["plant_id"]: p for p in catalogue}
    return [dict(r, reasons=reasons_for(garden, plants[r["plant_id"]]["features"]))
            for r in results]
