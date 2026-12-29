# Évaluation de la recherche

Mesure si la recherche trouve la bonne page, avec le vrai pipeline (extraction, découpage, embeddings, pgvector).

## Contenu
- `corpus/` : 4 documents **fictifs** de 4 pages (RH, sécurité, achats, support), transformés en PDF au lancement. Tout PDF ajouté dans ce dossier est aussi indexé.
- `questions.json` : 30 questions. 24 ont une page attendue et un extrait qui le prouve : 8 directes, 10 reformulées, 6 avec un code ou un sigle. 6 n'ont pas de réponse dans les documents, dont 3 proches du sujet.

Les questions ont été écrites avant la première mesure.

## Lancer

```bash
docker compose up -d --build ai-service
docker compose exec ai-service python -m evaluation.run
```

Les documents sont indexés sous un propriétaire temporaire, puis supprimés. Aucun LLM n'est appelé. `--json fichier.json` enregistre le détail.

## Indicateurs
- **Recall@k** : part des questions dont la bonne page est dans les k premiers résultats.
- **MRR** : moyenne de 1/rang. Vaut 1 si la bonne page est toujours première.

## Résultats du 29/12/2026
Passages de 150 mots, recouvrement de 30. Avant : `all-MiniLM-L6-v2` (384 dimensions). Après : `bge-m3` (1024 dimensions).

| Questions | Nombre | Recall@1 avant | Recall@1 après | Recall@5 avant | Recall@5 après | MRR avant | MRR après |
|---|---|---|---|---|---|---|---|
| toutes | 24 | 58 % | **88 %** | 79 % | **100 %** | 0,68 | **0,94** |
| directe | 8 | 75 % | 100 % | 100 % | 100 % | 0,82 | 1,00 |
| reformulée | 10 | 30 % | **80 %** | 50 % | **100 %** | 0,42 | **0,90** |
| code ou sigle | 6 | 83 % | 83 % | 100 % | 100 % | 0,92 | 0,92 |

Temps de recherche médian : 17 ms avant, 61 ms après (MacBook M2, Ollama hors de Docker).

### Choix du modèle
Deux modèles multilingues plus légers, utilisables sans Ollama, ont été essayés sur les mêmes questions (similarité calculée hors de l'application) :

| Modèle | Dimensions | Recall@1 | Recall@5 | Codes et sigles, Recall@1 |
|---|---|---|---|---|
| paraphrase-multilingual-MiniLM-L12-v2 | 384 | 54 % | 88 % | 33 % |
| paraphrase-multilingual-mpnet-base-v2 | 768 | 75 % | 96 % | 67 % |
| **bge-m3 (retenu)** | 1024 | **88 %** | **100 %** | **83 %** |

`bge-m3` est retenu pour sa qualité. En contrepartie, la recherche dépend d'Ollama.

## Seuil de pertinence
Mesuré avec `bge-m3` :

| Seuil | Bonne page gardée (top 5) | Questions sans réponse écartées |
|---|---|---|
| 0,25 | 24/24 | 1/6 |
| **0,35 (retenu)** | 24/24 | 2/6 |
| 0,40 | 23/24 | 3/6 |
| 0,50 | 18/24 | 5/6 |

0,35 est le plus haut seuil testé qui ne perd aucune bonne page. Les questions proches du sujet mais sans réponse passent encore : le LLM doit dire quand la réponse manque. Le seuil se règle avec `MIN_SCORE` et doit être mesuré à nouveau à chaque changement de modèle.

## Limites
- Corpus petit (16 passages) et fictif : les scores seraient sans doute plus bas sur un grand nombre de documents.
- Avec 24 questions, une question vaut environ 4 points : ignorer les petits écarts.
- Seule la recherche est mesurée, pas la réponse du LLM (voir T12).
