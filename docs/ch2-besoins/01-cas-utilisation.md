# Ch2 — Cas d'utilisation

```mermaid
flowchart LR
    U([Utilisateur]) --> UC1(Importer un PDF)
    U --> UC2(Consulter la liste et le statut)
    U --> UC3(Poser une question)
    U --> UC4(Consulter les sources / pages)
    U --> UC5(Supprimer un document)
    A([Administrateur - V2]) --> UC6(Gérer utilisateurs et droits)
    A --> UC7(Consulter le dashboard qualité RAG)
    UC3 -.include.-> UC4
```

Besoins fonctionnels (MVP) : import PDF, suivi PENDING→READY/FAILED, recherche sémantique top-k, réponse avec références de pages, échec explicite et récupérable.
Besoins non fonctionnels : asynchronisme, idempotence, aucun contenu binaire dans les événements, contrôle d'accès avant recherche/génération.
