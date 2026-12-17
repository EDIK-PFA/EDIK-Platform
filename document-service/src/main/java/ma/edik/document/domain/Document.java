package ma.edik.document.domain;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "documents")
public class Document {
    @Id @GeneratedValue private UUID id;
    private String ownerId;
    public void setOwnerId(String id) { ownerId = id; }
    private String title;
    private String filePath;
    private long size;
    @Enumerated(EnumType.STRING) private DocumentStatus status = DocumentStatus.PENDING;
    private String error;
    private Instant createdAt = Instant.now();

    public UUID getId() { return id; }
    public String getTitle() { return title; }
    public void setTitle(String t) { this.title = t; }
    @com.fasterxml.jackson.annotation.JsonIgnore
    public String getFilePath() { return filePath; }
    public void setFilePath(String p) { this.filePath = p; }
    public long getSize() { return size; }
    public void setSize(long s) { this.size = s; }
    public DocumentStatus getStatus() { return status; }
    public void setStatus(DocumentStatus s) { this.status = s; }
    public String getError() { return error; }
    public void setError(String e) { this.error = e; }
    public Instant getCreatedAt() { return createdAt; }
}
