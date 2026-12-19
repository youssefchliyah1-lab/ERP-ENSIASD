# ERP ENSIASD — Gestion intégrée de la scolarité

Projet ERP réalisé dans le cadre du module ERP de la filière Management et Gouvernance des Systèmes d'Information (MGSI), à l'ENSIASD de Taroudant.

| | |
|---|---|
| Établissement | ENSIASD — Taroudant |
| Filière | MGSI |
| Année universitaire | 2026–2027 |
| Encadrement | Pr. Basma SAAD |
| Équipe | Youssef CHLIYAH, Achraf EL GHAJDAOUI et Brahim ZIZI |

## 1. Présentation

Le projet consiste à mettre en place un système de gestion de la scolarité fondé sur Odoo. Il centralise les données pédagogiques, automatise le calcul des résultats et permet aux acteurs de l'établissement de consulter ou de gérer les informations selon leurs habilitations.

La solution couvre la reprise de données Excel, la gestion des référentiels, la planification des activités pédagogiques, le suivi des évaluations et des absences, les rattrapages, les décisions de validation et l'édition des relevés de notes.

Les données utilisées sont des données de démonstration fictives. Les coefficients pédagogiques du jeu d'essai ne constituent pas un catalogue officiel de l'établissement.

## 2. Fonctionnalités

- **Référentiels :** filières, années universitaires, étudiants, enseignants, modules et inscriptions.
- **Planification :** cours, contrôles, examens et créneaux de rattrapage associés au Calendrier Odoo ; contrôle des conflits.
- **Évaluations :** paramétrage des éléments et coefficients, saisie des notes, gestion des absences et traitement des rattrapages.
- **Résultats :** calcul des moyennes pondérées, validation des modules et décisions de période selon les règles paramétrées ; relevé de notes PDF.
- **Habilitations :** profil scolarité, professeur et étudiant, avec contrôle des droits et du périmètre des enregistrements.
- **Cours :** dépôt d'un support TXT ou PDF textuel, génération locale d'un résumé pédagogique, relecture et publication par un utilisateur autorisé.

Trois applications standard d'Odoo sont intégrées au module métier : **Contacts** pour les étudiants, **Employés** pour les enseignants et **Calendrier** pour les séances.

## 3. Architecture

| Composant | Rôle |
|---|---|
| Odoo 18 Community | Interface Web, ORM, logique métier, droits et rapports |
| PostgreSQL 15 | Stockage des données relationnelles |
| Module `ensiasd_school` | Modèles, vues, règles de gestion, sécurité et relevés |
| Python / openpyxl | Génération, extraction, contrôle et transformation des classeurs |
| Ollama / Qwen2.5 3B | Génération locale des résumés de cours |
| Docker Compose | Déploiement et coordination des services |
| Git / GitHub | Gestion du code source et livraison |

L'interface Web communique avec Odoo, qui utilise PostgreSQL pour la persistance et Ollama pour le traitement des supports de cours. Les données et les modèles téléchargés sont conservés dans des volumes Docker.

## 4. Organisation du dépôt

```text
ERP-ENSIASD/
├── addons/
│   └── ensiasd_school/
│       ├── models/          # Modèles métier et calcul des résultats
│       ├── views/           # Interfaces Odoo
│       ├── security/        # Groupes, ACL et règles d'enregistrement
│       ├── report/          # Relevé de notes QWeb/PDF
│       └── migrations/      # Scripts techniques liés au module
├── scripts/
│   ├── data.py              # Génération et nettoyage des sources Excel
│   ├── import_odoo.py       # Chargement transactionnel via l'ORM
│   ├── check_odoo.py        # Vérification des résultats dans Odoo
│   └── tests/               # Tests unitaires du moteur de validation
├── excel_bruts_v2/          # Sept classeurs utilisés par le script
├── migration/v2/            # CSV nettoyés, journal, bilan et données JSON
├── supports_cours/          # Supports de cours de démonstration
├── compose.yaml
├── Dockerfile
├── .env.example
├── .gitignore
└── README.md
```

Les chemins `excel_bruts_v2/` et `migration/v2/` sont les répertoires exploités par les scripts de traitement et d'import. Les commandes ci-dessous utilisent ces chemins tels qu'ils figurent dans le code.

## 5. Installation et démarrage

### Prérequis

- Docker Desktop avec Docker Compose et conteneurs Linux ;
- Python 3.11 ou supérieur ;
- Git ;
- Connexion Internet pour télécharger les images Docker, les dépendances et le modèle Ollama.

Les commandes suivantes sont prévues pour Windows PowerShell et une **nouvelle installation de démonstration**.

```powershell
git clone https://github.com/youssefchliyah1-lab/ERP-ENSIASD.git
cd ERP-ENSIASD

Copy-Item .env.example .env
```

Avant le premier démarrage, personnaliser le mot de passe de PostgreSQL dans `.env`. Ne pas publier ce fichier ni utiliser les identifiants d'exemple en production.

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

1. Accéder à [http://localhost:18069](http://localhost:18069). Si le port hôte a été modifié, utiliser celui défini dans `compose.yaml`.
2. Créer une base de démonstration vide nommée `ensiasd`, en choisissant ses propres mots de passe administrateur et maître. Ne pas charger les données de démonstration standard d'Odoo.
3. Dans Applications, activer le mode développeur si nécessaire, mettre à jour la liste des applications, rechercher **ENSIASD - Scolarité et IA**, puis activer le module. Les dépendances Odoo sont installées automatiquement.
4. Attribuer au compte d'administration le groupe **ENSIASD / Administration scolarité** et régler le fuseau horaire sur Africa/Casablanca.

Sur une installation déjà utilisée, conserver les volumes et la configuration existants. Effectuer une sauvegarde de la base avant toute opération de maintenance.

## 6. Reprise et qualité des données

Le traitement repose sur sept classeurs Excel. Le script lit les sources, normalise les identifiants et formats, contrôle les plages de notes, vérifie les références et détecte les doublons ou incohérences. Les anomalies sont consignées dans un journal qui indique le fichier, la ligne et le motif.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install openpyxl tzdata
.\.venv\Scripts\python.exe scripts\data.py

Import-Csv .\migration\v2\bilan.csv | Format-Table
Import-Csv .\migration\v2\journal.csv |
    Where-Object { $_.statut -eq "REJETÉ" } | Format-Table -AutoSize
```

Pour recréer les classeurs fictifs fournis, lancer `python scripts/data.py generate` avec l'environnement virtuel actif. Cette commande remplace les sept classeurs de `excel_bruts_v2/` ; ne pas l'utiliser pour retraiter des fichiers déjà modifiés.

### Bilan de référence

| Source | Lignes brutes | Retenues | Rejetées |
|---|---:|---:|---:|
| Étudiants | 31 | 30 | 1 |
| Professeurs | 9 | 8 | 1 |
| Modules, filières, éléments et évaluations | 120 | 120 | 0 |
| Horaires | 30 | 30 | 0 |
| Contrôles | 30 | 30 | 0 |
| Examens et rattrapages | 60 | 60 | 0 |
| Notes | 1 117 | 1 114 | 3 |
| **Total** | **1 397** | **1 392** | **5** |

Le taux de lignes acceptées est de **99,64 %**. Les 120 lignes du référentiel correspondent à 30 modules, 60 éléments et 120 évaluations configurées, et non à 120 modules distincts.

### Import dans Odoo

Après installation du module et validation du bilan :

```powershell
"exec(open('/scripts/import_odoo.py', encoding='utf-8').read())" |
    docker compose run --rm -T odoo odoo shell -d ensiasd --no-http
```

L'import utilise l'ORM d'Odoo. Les objets sont identifiés par leurs références métier ; les résultats calculés dans Odoo sont comparés aux données de contrôle avant validation de la transaction.

```powershell
"exec(open('/scripts/check_odoo.py', encoding='utf-8').read())" |
    docker compose run --rm -T odoo odoo shell -d ensiasd --no-http
```

Le script de contrôle fonctionne en lecture seule. Après des saisies manuelles dans Odoo, des différences avec le jeu de référence peuvent être normales. Ne pas relancer un import pour écraser une saisie existante.

## 7. Règles pédagogiques

Les moyennes d'éléments sont calculées à partir des notes et des coefficients de leurs évaluations. La moyenne d'un module est ensuite calculée à partir des moyennes et coefficients de ses éléments.

Un module est validé lorsque la note retenue est au moins égale à 12/20 et que chacun de ses éléments atteint au moins 6/20. Une seule session de rattrapage est gérée par module et inscription ; seuls les éléments éligibles peuvent être repassés.

| Situation | Note retenue du module |
|---|---|
| Note normale ≥ 12 | Note normale conservée |
| Note normale < 12 et rattrapage complet | Minimum de 12 et du maximum entre note normale et note recalculée |
| Note normale absente après absence justifiée | Note recalculée plafonnée à 12, selon l'hypothèse retenue |
| Résultat incomplet | En attente de traitement |

La validation d'une année A1/A2 ou du semestre S5 suppose la clôture des modules attendus et le respect des critères suivants :

| Critère | A1 / A2 | S5 |
|---|---:|---:|
| Moyenne minimale de période | 12/20 | 12/20 |
| Maximum de modules non validés | 3 | 2 |
| Note minimale d'un module | 8/20 | 8/20 |

La compensation de période ne modifie pas le statut individuel des modules non validés. Les cas d'absence et le seuil d'élément après rattrapage font l'objet d'hypothèses explicites dans le moteur ; les situations non définies par le règlement doivent être soumises à l'administration. Le prototype ne couvre pas les règles du S6/PFE.

## 8. Utilisation

| Profil | Principales actions |
|---|---|
| Administration scolarité | Gestion des référentiels, inscriptions, séances, préparation des évaluations et rattrapages, consultation des résultats et édition des relevés |
| Professeur | Consultation des modules attribués, saisie des évaluations et notes de rattrapage autorisées, préparation et publication des résumés de cours |
| Étudiant | Consultation de ses propres notes, décisions et relevés ainsi que du planning et des cours publiés de sa filière |

Pour tester les habilitations, créer des comptes internes séparés, leur attribuer un unique groupe métier ENSIASD et associer chaque compte à sa fiche professeur ou étudiant. Ne pas attribuer les droits d'administration technique aux comptes de test.

Pour éditer un relevé, ouvrir **ENSIASD → Résultats / inscriptions**, sélectionner l'inscription et utiliser l'action **Relevé PDF**.

### Résumé de cours

```powershell
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama list
```

Dans **Cours et résumés IA**, créer un cours lié à un module, joindre un support TXT UTF-8 ou PDF textuel, enregistrer puis lancer la génération. Relire et corriger le texte avant sa publication. L'étudiant autorisé peut ensuite consulter le résumé publié.

Le prototype accepte un fichier de 10 Mo maximum, un PDF de 30 pages maximum et un texte extrait de 12 000 caractères maximum. L'OCR des documents numérisés n'est pas intégré ; la qualité de la synthèse reste soumise à une validation humaine.

## 9. Résultats et recette

Le jeu de référence chargé lors de la démonstration comprend :

| Indicateur | Nombre |
|---|---:|
| Filières | 2 |
| Étudiants / inscriptions | 30 |
| Professeurs | 8 |
| Modules / éléments | 30 / 60 |
| Évaluations configurées | 120 |
| Séances synchronisées avec le calendrier | 120 |
| Résultats de modules | 270 |
| Évaluations individuelles normales | 1 080 |
| Dossiers / lignes de rattrapage importés | 18 / 34 |

Avant les modifications manuelles de recette, le contrôle Odoo a comptabilisé 253 modules validés, 16 non validés et 1 en attente ; pour les inscriptions, 24 périodes validées, 5 non validées et 1 en attente.

Les tests unitaires s'exécutent indépendamment du serveur Odoo :

```powershell
python -m unittest discover -s scripts/tests -v
```

La recette du moteur comporte 20 tests. Parmi les scénarios fonctionnels figurent :

| Cas | Résultat attendu |
|---|---|
| E002 / M01 | Moyenne normale 9,50 ; recalcul 14,50 ; note retenue 12 |
| E003 / M01 | Moyenne normale 10,50 ; recalcul 8,50 ; note retenue 10,50 |
| E008 / M01 | Résultat initial en attente ; saisie du rattrapage puis recalcul |
| E009 / E010 | Décisions A1 distinctes avec 3 et 4 modules non validés |
| E013 / E014 | Décisions S5 distinctes avec 2 et 3 modules non validés |

Des contrôles d'interface ont également porté sur le rejet d'une note hors plage, les doublons, les conflits de planning, les accès selon le profil, l'ouverture du relevé PDF et la publication d'un résumé ERP.

## 10. Sauvegarde et limites

Pour sauvegarder la démonstration, utiliser le gestionnaire Odoo à l'adresse `/web/database/manager` et le format ZIP incluant le filestore. Pour tester une restauration ou modifier des notes dans le cadre de la recette, utiliser une base séparée, par exemple `ensiasd_recette`.

```powershell
docker compose stop
# Reprise des services
docker compose up -d
```

Ne pas supprimer les volumes Docker. Le dépôt contient les sources du projet et le jeu fictif, pas une sauvegarde de base ni les identifiants locaux.

Le projet est un prototype académique. Un déploiement institutionnel exige notamment la validation officielle des paramètres pédagogiques, l'audit des droits des applications standard, la qualification des cas réglementaires non couverts, la sécurité de l'infrastructure et la protection des données personnelles.

## Références

- [Documentation Odoo 18](https://www.odoo.com/documentation/18.0/)
- [ORM Odoo](https://www.odoo.com/documentation/18.0/developer/reference/backend/orm.html)
- [Docker Compose](https://docs.docker.com/compose/)
- [Ollama — Qwen2.5](https://ollama.com/library/qwen2.5)
- Cahier des charges du projet ERP ENSIASD et document des modalités de validation transmis dans le cadre du module.
