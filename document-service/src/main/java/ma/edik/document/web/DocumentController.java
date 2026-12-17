package ma.edik.document.web;

import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import ma.edik.document.domain.*;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api/documents")
public class DocumentController {
    private final DocumentRepository repo;
    private final RabbitTemplate rabbit;
    private final Path storage;

    public DocumentController(DocumentRepository repo, RabbitTemplate rabbit,
                              @Value("${edik.storage-dir}") String directory) {
        this.repo = repo;
        this.rabbit = rabbit;
        storage = Path.of(directory);
    }

    @Bean
    Queue uploads() { return new Queue("document.uploaded", true); }

    @GetMapping
    public List<Document> list(@RequestHeader("X-User-Id") String owner) {
        return repo.findByOwnerIdOrderByCreatedAtDesc(owner);
    }

    @GetMapping("/{id}")
    public Document get(@RequestHeader("X-User-Id") String owner, @PathVariable UUID id) {
        return repo.findByIdAndOwnerId(id, owner)
            .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
    }

    @PostMapping
    @ResponseStatus(HttpStatus.ACCEPTED)
    public Document upload(@RequestHeader("X-User-Id") String owner,
                           @RequestParam MultipartFile file) throws IOException {
        try (var input = file.getInputStream()) {
            if (!Arrays.equals(input.readNBytes(5), "%PDF-".getBytes(java.nio.charset.StandardCharsets.US_ASCII)))
                throw new ResponseStatusException(HttpStatus.UNSUPPORTED_MEDIA_TYPE);
        }
        Files.createDirectories(storage);
        Path path = storage.resolve(UUID.randomUUID() + ".pdf");
        var doc = new Document();
        doc.setOwnerId(owner);
        doc.setTitle(Objects.requireNonNullElse(file.getOriginalFilename(), "document.pdf"));
        doc.setFilePath(path.getFileName().toString());
        doc.setSize(file.getSize());
        try {
            file.transferTo(path);
            repo.save(doc);
        } catch (IOException | RuntimeException e) {
            Files.deleteIfExists(path);
            throw e;
        }
        // Publish only after the database commit so the consumer can read the row.
        try {
            rabbit.convertAndSend("document.uploaded", doc.getId().toString());
        } catch (org.springframework.amqp.AmqpException e) {
            doc.setStatus(DocumentStatus.FAILED);
            doc.setError("Queue unavailable");
            repo.save(doc);
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
        }
        return doc;
    }
}
