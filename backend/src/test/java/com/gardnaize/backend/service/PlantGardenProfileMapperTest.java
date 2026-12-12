package com.gardnaize.backend.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class PlantGardenProfileMapperTest {
    private final ObjectMapper json = new ObjectMapper();
    private final PlantGardenProfileMapper mapper = new PlantGardenProfileMapper(json);

    @Test
    void mapsActualMvpQuestionnaire() throws Exception {
        var result = mapper.map(json.readTree("""
            {"exposure":"FULL_SUN","waterAvailability":"MODERATE",
             "maintenancePreference":"MODERATE","soilType":"UNKNOWN",
             "matureSpread":"FROM_2_TO_4M","evergreenPreferred":"YES",
             "privacyScreeningRequired":"YES"}
            """));
        assertEquals("EUROPE", result.get("continent"));
        assertEquals("FR", result.get("country"));
        assertEquals("Île-de-France", result.get("region"));
        assertEquals("TEMPERATE_TRANSITIONAL", result.get("climate_zone"));
        assertEquals("FULL_SUN", result.get("sun_exposure"));
        assertEquals("MEDIUM", result.get("water_availability"));
        assertEquals("MEDIUM", result.get("maintenance_preference"));
        assertEquals("MODERATE", result.get("soil_drainage"));
        assertEquals(-5.0, result.get("minimum_winter_temperature_c"));
        assertEquals(400, result.get("maximum_spread_cm"));
        assertEquals(true, result.get("evergreen_preferred"));
        assertEquals(true, result.get("privacy_screening_required"));
        assertFalse(result.containsKey("soil_texture"));
        assertEquals(5, mapper.limit());
        assertEquals("rf-fr-idf-v1", mapper.modelId());
    }

    @Test
    void mapsReducedQuestionnaireWithoutPrivacyPreference() throws Exception {
        var result = mapper.map(json.readTree("""
            {"exposure":"FULL_SUN","waterAvailability":"LOW","maintenancePreference":"HIGH",
             "matureSpread":"UNDER_1M","evergreenPreferred":"YES"}
            """));
        assertFalse(result.containsKey("privacy_screening_required"));
        assertEquals(100, result.get("maximum_spread_cm"));
        assertEquals(true, result.get("evergreen_preferred"));
    }

    @Test
    void normalizesShadeAndUsesExplicitDrainage() throws Exception {
        var result = mapper.map(json.readTree("""
            {"exposure":"SHADE","waterAvailability":"LOW","soilType":"SANDY",
             "soilDrainage":"GOOD","evergreenPreferred":"NO_PREFERENCE"}
            """));
        assertEquals("FULL_SHADE", result.get("sun_exposure"));
        assertEquals("SAND", result.get("soil_texture"));
        assertEquals("GOOD", result.get("soil_drainage"));
        assertFalse(result.containsKey("evergreen_preferred"));
    }

    @Test
    void rejectsUnknownExposure() throws Exception {
        var answers = json.readTree("{\"exposure\":\"UNKNOWN\",\"waterAvailability\":\"LOW\"}");
        assertThrows(IllegalArgumentException.class, () -> mapper.map(answers));
    }
}
