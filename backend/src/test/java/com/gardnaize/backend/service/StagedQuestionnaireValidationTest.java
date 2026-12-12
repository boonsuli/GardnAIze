package com.gardnaize.backend.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.HashMap;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;
import static org.junit.jupiter.api.Assertions.*;

class StagedQuestionnaireValidationTest {
    private final ObjectMapper mapper = new ObjectMapper();

    @Test void acceptsCatalogValues() throws Exception {
        StagedPhotoIntakeService.validateOptions(mapper.readTree("""
            {"exposure":"FULL_SUN","waterAvailability":"LOW",
             "maintenancePreference":"HIGH","privacyScreeningRequired":"YES",
             "rootSpace":"LIMITED","matureSpread":"UNDER_1M"}
            """));
    }

    @Test void acceptsReducedQuestionnaire() throws Exception {
        StagedPhotoIntakeService.validateOptions(mapper.readTree("""
            {"exposure":"FULL_SUN","soilType":"LOAMY","waterAvailability":"LOW",
             "maintenancePreference":"HIGH","evergreenPreferred":"YES",
             "desiredHeight":"LOW","matureSpread":"UNDER_1M","preferredColors":"WHITE"}
            """));
    }

    @Test void contextNeverRequestsDeferredQuestions() throws Exception {
        var selector = new GardenContextQuestionSelector();
        var answers = mapper.createObjectNode();
        var vision = mapper.readTree("""
            {"isGarden":true,"isAnalyzable":true,
             "description":{"features":{"fence":true,"slope":true,"terrace":false}}}
            """);
        assertTrue(selector.select(vision, answers).isEmpty());
        ((com.fasterxml.jackson.databind.node.ObjectNode) vision.path("description").path("features"))
                .put("terrace", true);
        assertEquals("matureSpread", selector.select(vision, answers).orElseThrow().key());
        answers.put("matureSpread", "UNDER_1M");
        assertTrue(selector.select(vision, answers).isEmpty());
    }

    @Test void rejectsInvalidValuesAndTypes() throws Exception {
        for (String json : new String[]{
                "{\"privacyScreeningRequired\":true}",
                "{\"rootSpace\":\"INVALID\"}",
                "{\"exposure\":null}",
                "{\"_contextQuestion\":{}}",
                "{\"waterAvailability\":\"\"}"}) {
            var node = mapper.readTree(json);
            var ex = assertThrows(ResponseStatusException.class,
                    () -> StagedPhotoIntakeService.validateOptions(node));
            assertEquals(400, ex.getStatusCode().value());
        }
    }

    @Test void mapsPreferencesWithoutInventingNoPreference() {
        var profile = new HashMap<String,Object>();
        PlantRecommendationWorker.putPreference(profile, "yes", mapper.getNodeFactory().textNode("YES"));
        PlantRecommendationWorker.putPreference(profile, "no", mapper.getNodeFactory().textNode("NO"));
        PlantRecommendationWorker.putPreference(profile, "unset", mapper.getNodeFactory().textNode("NO_PREFERENCE"));
        assertEquals(true, profile.get("yes"));
        assertEquals(false, profile.get("no"));
        assertFalse(profile.containsKey("unset"));
    }
}
