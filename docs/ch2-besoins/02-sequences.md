# Ch2 — Diagrammes de séquence

## A. Import et indexation

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant F as React
    participant G as Gateway
    participant D as Document Service
    participant Q as RabbitMQ
    participant W as Worker
    participant P as PostgreSQL+pgvector
    U->>F: choisit un PDF
    F->>G: POST /api/documents
    G->>D: route
    D->>D: stocke le fichier, statut PENDING
    D->>Q: document.uploaded {documentId}
    D-->>F: 202 {id, PENDING}
    Q->>W: consomme
    W->>W: extrait, découpe, embeddings
    W->>P: INSERT chunks + vecteurs
    W->>Q: document.indexed / document.failed
    Q->>D: met à jour READY / FAILED
    F->>G: GET /api/documents/{id} (polling)
```

## B. Question RAG

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant G as Gateway
    participant A as AI API
    participant P as pgvector
    participant L as LLM
    U->>G: POST /api/chat {question}
    G->>A: route
    A->>A: embedding de la question
    A->>P: top-k (filtre documents autorisés)
    P-->>A: passages + document + page
    A->>L: prompt + contexte
    L-->>A: réponse
    A-->>U: réponse + sources (ou "preuve insuffisante")
```
