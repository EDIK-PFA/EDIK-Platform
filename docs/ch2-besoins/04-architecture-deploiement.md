# Architecture par couches et déploiement

## Architecture en 7 couches

```mermaid
flowchart TB
    subgraph L1[01 Présentation]
      FE[React + TypeScript :5173]
    end
    subgraph L2[02 Accès / Sécurité]
      GW[Spring Cloud Gateway :8080<br/>routage, CORS, JWT V2]
    end
    subgraph L3[03 Services métier]
      DS[Document Service :8081]
      SS[Search Service :8082 - V2]
      AI[AI API FastAPI :8000]
    end
    subgraph L4[04 Traitement asynchrone]
      MQ[(RabbitMQ :5672)]
      WK[Worker Python]
    end
    subgraph L5[05 Persistance]
      PG[(PostgreSQL + pgvector :5432)]
      FS[(Volume PDF / MinIO V2)]
    end
    subgraph L6[06 Export analytique - V2]
      EX[Événements JSON / Parquet]
    end
    subgraph L7[07 Data Lakehouse - V2]
      DB[Databricks Bronze → Silver → Gold]
    end
    FE -->|HTTP REST| GW
    GW --> DS & SS & AI
    DS -->|document.uploaded| MQ --> WK
    WK -->|document.indexed / failed| MQ --> DS
    DS --> PG & FS
    WK --> PG
    WK --> FS
    AI --> PG
    AI -->|API| LLM[LLM externe ou local]
    DS -.-> EX -.-> DB
```

## Déploiement (Docker Compose, développement)

```mermaid
flowchart LR
    Dev([Navigateur]) --> FE[frontend :5173]
    FE --> GW[gateway :8080]
    GW --> DS[document-service :8081]
    GW --> SS[search-service :8082]
    GW --> AI[ai-service :8000]
    DS --> PG[(postgres :5432)]
    DS --> MQ[(rabbitmq :5672 / UI :15672)]
    MQ --> WK[worker]
    WK --> PG
    AI --> PG
    DS --- V[(volume pdfs)]
    WK --- V
```
