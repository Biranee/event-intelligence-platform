# Contexte Du Projet

## 1) Problème

Dans un contexte industriel, on reçoit des événements techniques en continu:

- logs applicatifs,
- mesures capteurs virtuels (température, pression, vibration, taux d'erreur),
- états systèmes (`ok`, `warning`, `error`).

Le problème est que ces données arrivent dans des formats hétérogènes, parfois bruités, avec des unités différentes. Sans pipeline, il est difficile:

- de détecter rapidement un comportement anormal,
- de prioriser les incidents,
- de fournir des indicateurs fiables à une équipe opérationnelle.

## 2) Objectif

Construire un **prototype simple mais réaliste** de plateforme d'intelligence événementielle qui fait:

1. ingestion des événements,
2. nettoyage/normalisation,
3. transformation métier,
4. détection d'anomalies,
5. exposition des résultats par API REST.

## 3) Solution Technique

Le prototype suit une chaîne claire:

1. **Ingestion**  
   L'API reçoit un batch d'événements (`/events/ingest`) ou génère des événements simulés (`/events/simulate`).

2. **Normalisation**  
   Les unités sont harmonisées (ex: `bar` vers `kPa`, `F` vers `C`) et les statuts sont standardisés.

3. **Transformation Métier**  
   Chaque événement est enrichi avec:
   - un score de criticité (0 à 100),
   - une latence d'ingestion,
   - une latence de traitement.

4. **Détection d'Anomalies**
   - Règles métier: valeur hors plage, statut `error`, saut brutal.
   - Méthode statistique légère: z-score sur l'historique récent.

5. **Stockage + API d'Exploitation**
   - PostgreSQL stocke les événements bruts, normalisés, anomalies, incidents et snapshots de métriques.
   - Endpoints pour consulter anomalies, incidents et KPI (`/anomalies`, `/incidents`, `/metrics/summary`).

## 4) Choix Des Outils (Crédibles Et Accessibles)

- **Python**: rapide pour prototyper un pipeline data clair.
- **FastAPI**: API REST moderne, validation automatique, documentation Swagger.
- **SQLAlchemy**: mapping objet-relationnel simple à maintenir.
- **PostgreSQL**: base SQL robuste, standard industriel.
- **Docker Compose**: exécution reproductible en local sans dépendre d'une infra complexe.

Aucun matériel physique spécifique n'est requis: les flux sont simulés dans le projet.

## 5) Valeur Du Prototype

Ce prototype démontre une logique de bout en bout:

- acquisition de données techniques,
- qualité et transformation,
- détection de signaux anormaux,
- exploitation opérationnelle via API.

Il est volontairement compact pour rester explicable à un niveau L3, tout en reprenant des patterns proches d'un cas industriel réel.
