package com.gardnaize.backend.api;

import com.gardnaize.backend.service.PlantImageService;
import org.springframework.core.io.Resource;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class PlantImageController {
    private final PlantImageService images;

    public PlantImageController(PlantImageService images) {
        this.images = images;
    }

    @GetMapping(value = "/api/v1/plants/images/{imageId}", produces = MediaType.IMAGE_JPEG_VALUE)
    public ResponseEntity<Resource> get(@PathVariable String imageId) {
        return ResponseEntity.ok().contentType(MediaType.IMAGE_JPEG)
                .header("X-Content-Type-Options", "nosniff")
                .body(images.read(imageId));
    }
}
