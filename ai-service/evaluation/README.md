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

## Référence du 29/12/2026
Modèle `all-MiniLM-L6-v2`, passages de 150 mots, recouvrement de 30.

| Questions | Nombre | Recall@1 | Recall@3 | Recall@5 | MRR |
|---|---|---|---|---|---|
| toutes | 24 | 58 % | 71 % | 79 % | 0,68 |
| directe | 8 | 75 % | 88 % | 100 % | 0,82 |
| reformulée | 10 | 30 % | 40 % | 50 % | 0,42 |
| code ou sigle | 6 | 83 % | 100 % | 100 % | 0,92 |

Temps de recherche : médiane 17 ms, maximum 27 ms (MacBook M2, Docker).

**Constat :** la recherche trouve les mots proches de ceux du document, mais échoue une fois sur deux quand la question est reformulée. Le modèle a surtout été entraîné sur de l'anglais.

## Seuil de pertinence

| Seuil | Bonne page gardée (top 5) | Questions sans réponse écartées |
|---|---|---|
| 0,25 (ancien) | 19/24 | 0/6 |
| **0,35 (retenu)** | 19/24 | 1/6 |
| 0,40 | 19/24 | 2/6 |
| 0,45 | 16/24 | 3/6 |

L'ancien seuil n'écartait aucune question sans réponse. 0,35 ne perd aucune bonne page et garde une marge : dès 0,45, trois bonnes pages disparaissent. Le seuil seul ne suffit pas : il est complété par la consigne donnée au LLM de dire quand la réponse manque. Il se règle avec `MIN_SCORE` et doit être mesuré à nouveau à chaque changement de modèle.

## Limites
- Corpus petit (16 passages) et fictif : les scores seraient sans doute plus bas sur un grand nombre de documents.
- Avec 24 questions, une question vaut environ 4 points : ignorer les petits écarts.
- Seule la recherche est mesurée, pas la réponse du LLM (voir T12).
