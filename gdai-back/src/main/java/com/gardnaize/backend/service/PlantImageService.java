package com.gardnaize.backend.service;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.regex.Pattern;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
public class PlantImageService {
    private static final Pattern ID = Pattern.compile("(gdai-plant-[0-9]{6})-image-v1");
    private final Path root;

    public PlantImageService(@Value("${GDAI_IMAGE_LOCAL_PATH:/var/lib/gardnaize/plant-images}") String directory) {
        this.root = Path.of(directory).toAbsolutePath().normalize();
    }

    public static boolean validId(String id) {
        return id != null && ID.matcher(id).matches();
    }

    public Resource read(String id) {
        if (!validId(id)) throw notFound();
        var match = ID.matcher(id);
        match.matches();
        try {
            Path realRoot = root.toRealPath();
            Path candidate = realRoot.resolve(match.group(1) + ".jpg").toRealPath();
            if (!candidate.startsWith(realRoot) || !Files.isRegularFile(candidate)
                    || !Files.isReadable(candidate)) throw notFound();
            return new FileSystemResource(candidate);
        } catch (IOException e) {
            throw notFound();
        }
    }

    private static ResponseStatusException notFound() {
        return new ResponseStatusException(HttpStatus.NOT_FOUND, "Plant image not found");
    }
}
