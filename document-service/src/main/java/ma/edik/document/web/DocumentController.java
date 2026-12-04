package ma.edik.document.web;

import java.util.List;
import ma.edik.document.domain.*;
import org.springframework.web.bind.annotation.*;

/** Skeleton. TODO (S2/S3): POST multipart upload, store PDF, publish document.uploaded. */
@RestController
@RequestMapping("/api/documents")
public class DocumentController {
    private final DocumentRepository repo;
    public DocumentController(DocumentRepository repo) { this.repo = repo; }

    @GetMapping
    public List<Document> list() { return repo.findAll(); }
}
