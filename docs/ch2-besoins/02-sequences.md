# Ch2 — Diagrammes de séquence

## 1. Du dépôt du PDF à pgvector

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant F as React
    participant G as Gateway
    participant D as Document Service
    participant S as Stockage partagé
    participant P as PostgreSQL + pgvector
    participant Q as RabbitMQ
    participant A as AI Service
    U->>F: Choisir un PDF
    F->>G: POST /api/documents (file + JWT)
    G->>D: PDF et identité vérifiée
    D->>D: Vérifier le préfixe PDF et la taille (50 Mo max)
    D->>S: Écrire le fichier sous un nom aléatoire
    D->>P: INSERT documents (propriétaire, chemin, PENDING)
    D->>Q: document.uploaded (UUID seul)
    D-->>G: 202 Accepted avec identifiant
    G-->>F: Document en attente
    Q->>A: Livrer l'UUID
    A->>P: Passer à PROCESSING et lire le chemin
    A->>S: Lire le PDF
    A->>A: Extraire le texte par page
    A->>A: Nettoyer, découper et vectoriser les passages
    alt Indexation réussie
        A->>P: Remplacer les chunks et passer à READY en une transaction
    else Trois tentatives en échec
        A->>P: Enregistrer FAILED avec une erreur
        A->>Q: document.uploaded.failed (UUID)
    end
    A->>Q: Accuser réception
    F->>G: GET /api/documents toutes les 4 secondes
    G->>D: Lister les documents du propriétaire
    D-->>G: Titres et statuts
    G-->>F: Actualiser la bibliothèque
```

**ETL** — Dans [pipeline.py](../../ai-service/app/pipeline.py), `extract` lit chaque page avec PyMuPDF, normalise les espaces et découpe le texte en passages de 150 mots maximum avec 30 mots de recouvrement. `embed` ([embeddings.py](../../ai-service/app/embeddings.py)) demande à `bge-m3`, un modèle multilingue, un vecteur de 1024 dimensions par passage. `ingest` écrit le texte, la page, l'ordre, l'identifiant du document et le vecteur dans `chunks`. Un document déjà READY est ignoré en cas de nouvelle livraison.

## 2. De la question aux pages sources

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant F as React
    participant G as Gateway
    participant A as AI Service
    participant P as PostgreSQL + pgvector
    participant L as LLM facultatif
    U->>F: Poser une question
    F->>G: POST /api/chat (question, JWT)
    G->>A: Question et identité vérifiée
    A->>A: Calculer le vecteur de la question avec le même modèle (bge-m3)
    A->>P: Filtrer par propriétaire et statut READY, puis classer par similarité cosinus
    P-->>A: Meilleurs passages avec titre, page et score
    A->>A: Écarter les scores inférieurs à 0,25
    alt Aucun passage retenu
        A-->>G: insufficient_evidence = true
    else Clé LLM configurée
        A->>L: Question et extraits numérotés
        L-->>A: Réponse avec citations
        A-->>G: Réponse et sources
    else Sans clé LLM
        A-->>G: Extraits et sources
    end
    G-->>F: Résultat JSON
    F-->>U: Afficher les résultats et les pages
```

Exemple de requête sur `POST /api/chat` avec un jeton Bearer Keycloak

```json
{"question":"Quel est le rôle de RabbitMQ ?", "top_k":5}
```

La recherche utilise 5 passages par défaut, entre 1 et 10. Le seuil de 0,25 est expérimental. Le vecteur de la question sert uniquement à la recherche.
