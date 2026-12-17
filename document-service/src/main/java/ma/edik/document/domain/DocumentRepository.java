package ma.edik.document.domain;

import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface DocumentRepository extends JpaRepository<Document, UUID> {
    java.util.List<Document> findByOwnerIdOrderByCreatedAtDesc(String ownerId);
    java.util.Optional<Document> findByIdAndOwnerId(UUID id, String ownerId);
}
