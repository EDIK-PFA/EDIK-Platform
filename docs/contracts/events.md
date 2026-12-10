# Contrat des événements RabbitMQ

Contrat partagé entre **document-service** (Java) et **worker** (Python). Toute modification se fait par PR relue par les deux développeurs.

Règle 2 du cahier des charges : un événement ne contient **jamais** le PDF, seulement des identifiants.

Tous les messages passent par l'échange par défaut (`""`), avec le nom de la file comme clé de routage. Ils sont en JSON UTF-8, `content_type=application/json`, persistants (`delivery_mode=2`).

## Files

| File | Producteur | Consommateur | Déclaration |
|---|---|---|---|
| `document.uploaded` | document-service | worker | durable, `x-dead-letter-exchange=""`, `x-dead-letter-routing-key=document.uploaded.dlq` |
| `document.uploaded.dlq` | RabbitMQ (rejets) | — (inspection manuelle) | durable |
| `document.indexed` | worker | document-service | durable *(US6)* |
| `document.failed` | worker | document-service | durable |

Les deux services déclarent les files avec **exactement les mêmes arguments** : sinon RabbitMQ refuse la déclaration (`PRECONDITION_FAILED`).

## Messages

### `document.uploaded`
Publié **après** l'enregistrement du document en base (statut `PENDING`) et du fichier sur le volume.
```json
{ "documentId": "3f2b8c1e-4d5a-4b6c-9e7f-0a1b2c3d4e5f" }
```
Le worker lit `documents.file_path` en base, puis ouvre le fichier sur le volume partagé (`STORAGE_DIR`). `file_path` peut être absolu (sous `STORAGE_DIR`) ou relatif à `STORAGE_DIR`.

### `document.failed`
Échec attendu et définitif : PDF scanné, protégé par mot de passe, corrompu, fichier ou document introuvable. `error` est un message en français, affichable tel quel à l'utilisateur.
```json
{ "documentId": "3f2b8c1e-…", "error": "Aucun texte exploitable : le PDF est probablement scanné (OCR non pris en charge)." }
```
document-service passe alors le document en `FAILED` et enregistre `error` *(US6)*.

### `document.indexed` *(US6)*
```json
{ "documentId": "3f2b8c1e-…", "pages": 12, "chunks": 48 }
```
document-service passe alors le document en `READY`.

## Erreurs inattendues
Un message illisible (sans `documentId` valide), ou une erreur technique (base indisponible…), est rejeté sans remise en file et part dans `document.uploaded.dlq`. Des tentatives limitées avant la DLQ sont prévues dans US6.
