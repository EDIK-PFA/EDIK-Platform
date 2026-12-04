# Ch2 — Diagramme de classes / modèle de données

```mermaid
classDiagram
    class Document {
      UUID id
      String title
      String filePath
      long size
      DocumentStatus status
      String error
      Instant createdAt
    }
    class Chunk {
      UUID id
      UUID documentId
      String content
      int pageNumber
      int chunkIndex
      vector embedding
      Instant createdAt
    }
    class DocumentStatus {
      <<enumeration>>
      PENDING
      PROCESSING
      READY
      FAILED
    }
    Document "1" --> "*" Chunk
    Document --> DocumentStatus
```

Schéma SQL de référence : [`infra/postgres/init.sql`](../../infra/postgres/init.sql).
