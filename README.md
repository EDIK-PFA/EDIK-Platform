# EDIK Platform
EDIK — Enterprise Document Intelligence and Knowledge: assistant de recherche documentaire (RAG) sur PDF.

Architecture en 7 couches (cf. cahier des charges). MVP : React → Spring Cloud Gateway → Document Service / AI API → RabbitMQ → Worker → PostgreSQL + pgvector.

## Structure
| Dossier | Rôle | Port |
|---|---|---|
| `frontend/` | React + TypeScript (Vite) | 5173 |
| `gateway/` | Spring Cloud Gateway | 8080 |
| `document-service/` | Spring Boot : métadonnées, upload, statut | 8081 |
| `search-service/` | Spring Boot (V2, stub) | 8082 |
| `ai-service/` | FastAPI : RAG | 8000 |
| `worker/` | Python : indexation (RabbitMQ consumer) | — |
| `infra/` | Schéma PostgreSQL/pgvector | 5432 |
| `docs/` | Plan du rapport + UML | — |

Routes Gateway : `/api/documents/**`, `/api/search/**`, `/api/chat/**`.

## Démarrage
```bash
cp .env.example .env      # puis changer les mots de passe
docker compose up -d postgres rabbitmq   # infra seule
docker compose up --build                # tout (les services sont des squelettes)
cd frontend && npm install && npm run dev
```
RabbitMQ UI : http://localhost:15672

## Règles d'architecture
1. Le frontend n'accède jamais directement à la base ni au broker.
2. Les événements ne contiennent jamais le PDF (uniquement `documentId`).
3. ACL appliquées avant recherche et génération.
4. Le Lakehouse n'est pas dans le chemin critique du RAG.
5. Versions des dépendances vérifiées et figées au démarrage de l'implémentation.
