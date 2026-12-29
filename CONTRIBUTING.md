# Organisation du travail (Scrum)

Équipe : 2 développeurs. Product Owner : l'encadrant. Scrum Master : tournant à chaque sprint.

**Board :** [EDIK — Scrum Board](https://github.com/orgs/EDIK-PFA/projects/1) (colonnes Product Backlog → Sprint Backlog → In Progress → In Review → Done).

## Sprints (1 semaine, lundi → dimanche)
| Sprint | Objectif | Dates |
|---|---|---|
| S1 | Cadrage, UML | 23/11 → 29/11 |
| S2 | API et base | 30/11 → 06/12 |
| S3 | PDF + file | 07/12 → 13/12 |
| S4 | Indexation | 14/12 → 20/12 |
| S5 | RAG + sources | 21/12 → 27/12 |
| S6 | Tests, Docker | 28/12 → 03/01 |
| S7 | Extensions V2 | 04/01 → 10/01 |
| S8 | Rapport et démo | 11/01 → 17/01 |

Les labels `S1`…`S8` indiquent le sprint **prévu** ; le champ *Sprint* du board indique le sprint **réel**. L'écart alimente le tableau prévu/réel du rapport (Ch1 §3).

## Cérémonies
- **Sprint planning** (lundi, 30 min) : choisir les stories, découper en tâches, estimer (story points 1-2-3-5-8).
- **Daily** (asynchrone) : un message par jour — fait / à faire / bloqué.
- **Sprint review + rétro** (dimanche, 30 min) : démo de ce qui marche, une amélioration retenue, mise à jour du planning réel.

## Répartition
| Développeur | Périmètre principal |
|---|---|
| Yassine | Java / Spring : document-service, upload, liste, événements, statut, suppression, OpenAPI |
| Zakaria | Python / IA : gateway, ai-service (ingestion, embeddings, RAG), chat UI, Docker |

Chacun prend en charge la partie frontend de ses stories. Tests, UML et rapport sont partagés.
**Contrats à figer d'abord :** API REST (OpenAPI), événement `document.uploaded` (`documentId` uniquement), schéma SQL (`infra/postgres/init.sql`).

## Workflow Git
1. Déplacer l'issue en *In Progress* et créer une branche depuis `main` : `feat/<n>-<slug>` (ou `fix/`, `docs/`, `chore/`).
2. Commits courts, au présent : `feat(document): upload PDF endpoint`.
3. Ouvrir une PR avec `Closes #<n>` → l'issue passe en *In Review*.
4. L'autre développeur relit et approuve ; la CI doit être verte.
5. Merge (squash) dans `main` → *Done*.

## Intégration continue
À chaque PR et à chaque push sur `main`, [ci.yml](.github/workflows/ci.yml) lance :
- `java` : compilation et tests des trois services Spring ;
- `python` : tests de `ai-service` ;
- `frontend` : vérification TypeScript et build ;
- `compose` : validation de `docker-compose.yml` avec `.env.example`.

## Definition of Ready
Story rédigée « En tant que… je veux… afin de… », critères d'acceptation testables, estimée, dépendances connues.

## Definition of Done
Critères d'acceptation cochés, tests passés, CI verte, démarre avec `docker compose up --build`, documentation à jour, PR relue et mergée.
