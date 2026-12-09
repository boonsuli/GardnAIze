package com.gardnaize.backend.api;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.gardnaize.backend.service.PlantImageService;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

class PlantImageControllerTest {
    @TempDir Path root;

    @Test
    void servesLocalImageAndRejectsMissingOrInvalidIds() throws Exception {
        byte[] bytes = {(byte) 0xff, (byte) 0xd8, (byte) 0xff, (byte) 0xd9};
        Files.write(root.resolve("gdai-plant-000001.jpg"), bytes);
        var mvc = MockMvcBuilders.standaloneSetup(
                new PlantImageController(new PlantImageService(root.toString()))).build();
        mvc.perform(get("/api/v1/plants/images/gdai-plant-000001-image-v1"))
                .andExpect(status().isOk()).andExpect(content().contentType("image/jpeg"))
                .andExpect(content().bytes(bytes));
        mvc.perform(get("/api/v1/plants/images/gdai-plant-999999-image-v1"))
                .andExpect(status().isNotFound());
        mvc.perform(get("/api/v1/plants/images/invalid"))
                .andExpect(status().isNotFound());
    }

    @Test
    void rejectsTraversalAndExternalSymlink() throws Exception {
        var service = new PlantImageService(root.toString());
        assertThrows(org.springframework.web.server.ResponseStatusException.class,
                () -> service.read("../secret"));
        Path outside = Files.createTempFile("outside-plant-", ".jpg");
        try {
            Files.createSymbolicLink(root.resolve("gdai-plant-000001.jpg"), outside);
            assertThrows(org.springframework.web.server.ResponseStatusException.class,
                    () -> service.read("gdai-plant-000001-image-v1"));
        } finally {
            Files.deleteIfExists(outside);
        }
    }

    @Test
    void addsUrlWithoutChangingPredictionOrHistoricalResults() throws Exception {
        var results = new ObjectMapper().readTree("""
                [{"plant_id":1,"score":0.92,"reasons":["WATER_MATCH"],
                  "image":{"image_id":"gdai-plant-000001-image-v1","author":"Author"}},
                 {"plant_id":2,"image":null},{"plant_id":3}]
                """);
        PlantRecommendationController.addImageUrls(results);
        assertEquals("/api/v1/plants/images/gdai-plant-000001-image-v1",
                results.get(0).path("image").path("image_url").asText());
        assertEquals("Author", results.get(0).path("image").path("author").asText());
        assertEquals(0.92, results.get(0).path("score").asDouble());
        assertEquals("WATER_MATCH", results.get(0).path("reasons").get(0).asText());
        assertTrue(results.get(1).path("image").isNull());
        assertFalse(results.get(2).has("image"));
    }
}
