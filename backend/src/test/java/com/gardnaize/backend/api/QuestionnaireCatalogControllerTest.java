package com.gardnaize.backend.api;

import static org.junit.jupiter.api.Assertions.*;
import java.util.List;
import org.junit.jupiter.api.Test;

class QuestionnaireCatalogControllerTest {
    @Test
    void questionnaireV2IncludesOnlyActiveQuestions() {
        var catalog = new QuestionnaireCatalogController().get();
        assertEquals(2, catalog.schemaVersion());
        var spread = catalog.questions().stream().filter(q -> q.key().equals("matureSpread")).findFirst().orElseThrow();
        assertEquals(List.of("exposure", "soilType", "waterAvailability", "maintenancePreference",
                "evergreenPreferred", "desiredHeight", "matureSpread", "preferredColors"),
                catalog.questions().stream().map(QuestionnaireCatalogController.Question::key).toList());
        assertEquals(List.of("UNDER_1M","FROM_1_TO_2M","FROM_2_TO_4M","OVER_4M","NO_PREFERENCE"),
                spread.options().stream().map(QuestionnaireCatalogController.Option::value).toList());

    }
}
