package com.gardnaize.backend.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import org.springframework.core.io.ClassPathResource;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/** Fixed experimental IDF scope; never infer soil properties from a photo. */
final class PlantGardenProfileMapper {
    private static final Logger log = LoggerFactory.getLogger(PlantGardenProfileMapper.class);
    private final JsonNode scope;

    PlantGardenProfileMapper(ObjectMapper mapper) {
        try (var stream = new ClassPathResource("config/plant-geographic-profiles.json").getInputStream()) {
            JsonNode config = mapper.readTree(stream);
            JsonNode selected = null;
            for (JsonNode candidate : config.path("profiles")) {
                if (candidate.path("profile_id").asText().equals(config.path("active_profile").asText())) {
                    if (selected != null) throw new IllegalStateException("Duplicate active PLANT profile");
                    selected = candidate;
                }
            }
            if (selected == null) throw new IllegalStateException("Missing active PLANT profile");
            scope = selected;
        } catch (IOException ex) {
            throw new IllegalStateException("Cannot load PLANT geographic profile", ex);
        }
    }

    int limit() { return scope.path("recommendation_limit").asInt(); }
    String modelId() { return scope.path("model_id").asText(); }

    Map<String,Object> map(JsonNode answers) {
        Map<String,Object> profile = new LinkedHashMap<>();
        for (String key : Set.of("continent", "country", "region", "climate_zone")) {
            profile.put(key, scope.path(key).asText());
        }
        profile.put("minimum_winter_temperature_c", scope.path("minimum_winter_temperature_c").asDouble());
        String exposure = answers.path("exposure").asText();
        if ("SHADE".equals(exposure)) exposure = "FULL_SHADE";
        if (!Set.of("FULL_SUN", "PARTIAL_SHADE", "FULL_SHADE").contains(exposure))
            throw new IllegalArgumentException("PLANT requires known exposure");
        profile.put("sun_exposure", exposure);
        String water = level(answers.path("waterAvailability").asText());
        if (!Set.of("LOW", "MEDIUM", "HIGH").contains(water))
            throw new IllegalArgumentException("PLANT requires known water availability");
        profile.put("water_availability", water);
        String maintenance = level(answers.path("maintenancePreference").asText());
        if (Set.of("LOW", "MEDIUM", "HIGH").contains(maintenance))
            profile.put("maintenance_preference", maintenance);
        String soil = switch (answers.path("soilType").asText()) {
            case "SANDY" -> "SAND";
            case "LOAMY" -> "LOAM";
            case "CLAY" -> "CLAY";
            default -> null;
        };
        if (soil != null) profile.put("soil_texture", soil);
        String drainage = answers.path("soilDrainage").asText();
        if (drainage.isBlank() || "UNKNOWN".equals(drainage)) {
            drainage = scope.path("demo_default_soil_drainage").asText();
            log.warn("event=PLANT_EXPERIMENTAL_DRAINAGE_ASSUMPTION profile={} drainage={}",
                    scope.path("profile_id").asText(), drainage);
        }
        if (!Set.of("GOOD", "MODERATE", "POOR").contains(drainage))
            throw new IllegalArgumentException("PLANT requires valid drainage");
        profile.put("soil_drainage", drainage);
        Integer spread = switch (answers.path("matureSpread").asText()) {
            case "UNDER_1M" -> 100;
            case "FROM_1_TO_2M" -> 200;
            case "FROM_2_TO_4M" -> 400;
            default -> null;
        };
        if (spread != null) profile.put("maximum_spread_cm", spread);
        PlantRecommendationWorker.putPreference(profile, "evergreen_preferred", answers.path("evergreenPreferred"));
        PlantRecommendationWorker.putPreference(profile, "privacy_screening_required", answers.path("privacyScreeningRequired"));
        return profile;
    }

    private static String level(String value) {
        return "MODERATE".equals(value) ? "MEDIUM" : value;
    }
}
