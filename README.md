# EDIK Platform

EDIK recherche des passages dans les PDF privés d'un utilisateur et indique les pages sources. Sans clé LLM, la réponse affiche les extraits. Avec une clé, la question et les passages sélectionnés sont envoyés au fournisseur configuré.

React (5173) utilise Keycloak (9090) avec le flux code et PKCE. La Gateway (8080) valide le JWT et remplace `X-User-Id` par le sujet du jeton. Document Service (8081) gère les fichiers et les métadonnées. AI Service (8000) démarre son [consommateur RabbitMQ](ai-service/app/ingestion.py) dans un fil dédié au lancement de FastAPI. L'API et l'ingestion partagent le modèle dans un seul processus.

## Démarrage avec Docker (Mac, Linux, Windows)

Prérequis : Docker avec Compose, et environ 4 Go de mémoire pour Docker.

```bash
cp .env.example .env
docker compose up --build
```

Ouvrir http://localhost:5173 lorsque le service `frontend` est démarré, puis créer un compte. Le premier démarrage construit les images et peut durer plusieurs minutes. Au premier document, le modèle d'embedding est téléchargé puis conservé dans le volume `models`.

| Adresse | Service |
|---|---|
| http://localhost:5173 | Application. nginx transmet `/api` à la Gateway |
| http://localhost:8080 | Gateway, port modifiable avec `GATEWAY_PORT` |
| localhost:5432 | PostgreSQL, port modifiable avec `POSTGRES_PORT` |
| http://localhost:9090 | Keycloak |
| http://localhost:15672 | Interface RabbitMQ |

Si un port est déjà utilisé, modifier `GATEWAY_PORT` ou `POSTGRES_PORT` dans `.env`. Les ports 5173 et 9090 sont fixes, car ils font partie de la configuration de connexion Keycloak.

```bash
docker compose ps        # état de santé de chaque service
docker compose down      # arrêter en conservant les données
docker compose down -v   # arrêter et supprimer toutes les données
```

Pour modifier l'interface avec rechargement automatique, arrêter le conteneur `frontend` et lancer Vite. Il utilise `GATEWAY_PORT` du fichier `.env`.

```bash
docker compose stop frontend
npm --prefix frontend ci
npm --prefix frontend run dev
```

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

**ETL** — Dans [pipeline.py](ai-service/app/pipeline.py), `extract` lit chaque page avec PyMuPDF, normalise les espaces et découpe le texte en passages de 150 mots maximum avec 30 mots de recouvrement. `embed` produit un vecteur MiniLM de 384 dimensions par passage. `ingest` écrit le texte, la page, l'ordre, l'identifiant du document et le vecteur dans `chunks`. Un document déjà READY est ignoré en cas de nouvelle livraison.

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
    A->>A: Calculer le vecteur de la question avec le même MiniLM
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

## Démarrage local sous Windows

Prérequis : Java 21, Maven, Python 3.12, Node 22 récent, PostgreSQL avec pgvector, RabbitMQ et Keycloak 26. Utiliser des instances de développement. Créer une base edik et un compte edik sur PostgreSQL et RabbitMQ avec les permissions nécessaires. Activer l'extension vector dans la base avec un rôle autorisé, puis exécuter le schéma avec le compte applicatif.

Depuis la racine, copier .env.example dans .env si nécessaire et adapter les identifiants. Dans chaque terminal PowerShell, charger les variables avec `. ./local-env.ps1`. La valeur STORAGE_DIR doit être commune aux deux services.

```powershell
psql -h localhost -U edik -d edik -f infra/postgres/init.sql
python -m venv .local-python
.local-python/Scripts/python -m pip install -r ai-service/requirements.txt
npm.cmd --prefix frontend ci
# KEYCLOAK_HOME désigne le dossier de la distribution locale
Copy-Item infra/keycloak/edik.json "$env:KEYCLOAK_HOME/data/import/edik.json"
& "$env:KEYCLOAK_HOME/bin/kc.bat" start-dev --http-port=9090 --http-host=127.0.0.1 --import-realm
```

Lancer chaque ligne dans un terminal distinct depuis la racine après chargement des variables.

```powershell
mvn -f gateway/pom.xml spring-boot:run
mvn -f document-service/pom.xml spring-boot:run
.local-python/Scripts/python -m uvicorn app.main:app --app-dir ai-service
npm.cmd --prefix frontend run dev
```

Ouvrir http://localhost:5173, créer un compte, déposer un PDF texte et attendre READY. Le premier calcul télécharge le modèle. Poser une question et comparer les citations aux pages. Vérifier avec un deuxième compte que le premier PDF est invisible. Les anciens documents sans owner_id restent invisibles.

## Tests locaux

```powershell
mvn -f gateway/pom.xml test
mvn -f document-service/pom.xml test
.local-python/Scripts/python -m unittest discover -s ai-service
npm.cmd --prefix frontend run build
```

Les tests isolent les dépendances externes. Le test Gateway utilise un décodeur JWT simulé et un serveur HTTP local. Les tests Python simulent la base et le modèle. Le parcours manuel ci-dessus complète ces tests.

Limites du prototype : pas d'OCR, pas de publication transactionnelle entre PostgreSQL et RabbitMQ, pas de partage entre utilisateurs. Le service search-service reste prévu pour la V2. Le stockage et la base partagés simplifient l'apprentissage. Réserver la machine à des utilisateurs de confiance, car un client local peut contacter les services internes directement.
