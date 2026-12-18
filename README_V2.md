# ENSIASD — mise à niveau pédagogique V2 (Odoo 18 Community)

**Projet de Youssef CHLIYAH, MGSI.** Version de prototype pédagogique, données exclusivement fictives. Le code V2 remplace le module V1, sans réinstaller Docker, PostgreSQL ni Ollama. Le port externe reste 18069, le port interne 8069, la base prévue ensiasd. Le rapport de fin de module reste limité à 25 pages.

## 1. Ce qui change

- Années universitaires et inscriptions : niveau 1 (S1–S2), niveau 2 (S3–S4), niveau 3 (S5 uniquement, le PDF ne définit pas S6 / PFE).
- Modules avec éléments et évaluations paramétrables (CC, examen, projet/exposé, autre), coefficients positifs et normalisés. Les poids sont des coefficients relatifs ; la somme n’a pas besoin d’être 100. Les coefficients d’exemple ne sont pas les coefficients officiels.
- Notes normales : présence, absence justifiée, absence injustifiée (0 imposé), note non saisie ; contrôle [0,20]. Les absences représentent le menu filtré des évaluations.
- Validation module : moyenne ≥ 12 et toute note d’élément ≥ 6 ; un rattrapage maximum par module et inscription annuelle, seuls éléments <12 ou incomplets à cause d'une absence justifiée. Les résultats normaux sont verrouillés quand un rattrapage est ouvert ; les corrections exceptionnelles doivent être traitées par l’administration, pas par modification brute SQL.
- Note retenue : si Note1 ≥ 12, garder Note1, sinon min(12,max(Note1,Note2)). Élément repassé : nouvelle note effective pour le contrôle du seuil 6 ; non repassé (note initiale conservée) possible si note initiale connue. Une décision annuelle ne peut être prise tant que des modules ou rattrapages attendus ne sont pas clôturés.
- Résultats annuels (A1/A2) : moyenne simple ≥12, ≤3 modules non validés, minimum ≥8. S5 : ≤2 au lieu de 3. Un module non validé reste non validé même si la période est validée.
- Liste des résultats et relevé imprimable PDF (prototype). Le PDF doit être testé dans Odoo ; aucun PV officiel ni convocation automatique n’est produit. Le tableau de bord graphique avancé reste facultatif/non livré.
- 3 rôles existants préservés. Professeur : uniquement saisie/lecture des évaluations et notes de rattrapage de ses modules ; la scolarité prépare les inscriptions, résultats et rattrapages. Étudiant : lecture de ses propres notes et résultats. Les droits standard d’Odoo Contacts / Employés / Calendrier restent à auditer avant usage réel ; cours et planning restent filtrés par filière (pas par niveau).
- IA : fichier PDF textuel ou TXT, génération Ollama et relecture/publication déjà présentes dans la V1 ; aucune nouvelle clé API nécessaire.

### Hypothèses à faire confirmer par l’enseignant

PDF « Modalités de validation ENSIASD », pages 1–2 : les erreurs de calcul et seuils sont traités. Le document ne décrit pas toutes les situations exceptionnelles. V2 utilise les hypothèses explicites suivantes :
1. Arrondi commercial à deux décimales (ROUND_HALF_UP) pour les moyennes utilisées dans les décisions.
2. Les coefficients sont définis par module/élément/évaluation avant la création des résultats ; ils sont exemples fictifs, pas des valeurs institutionnelles.
3. L'absence injustifiée à une évaluation bloque le rattrapage de son module (portée à confirmer) et vaut 0 dans cette évaluation. Si une absence justifiée rend Note1 inconnue, on calcule Note2 après rattrapage des éléments concernés et retient min(12, Note2) ; aucune note fictive n'est imputée en session normale. Si des absences justifiées et injustifiées coexistent et la moyenne normale est inconnue : « À arbitrer », décision non automatisée.
4. Le contrôle du seuil de 6 utilise les notes effectives des éléments après rattrapage ; une note d’un élément repassé remplace sa valeur normale pour ce contrôle, même si la moyenne du module est protégée par la formule officielle. À confirmer. « Non repassé » conserve une note normale disponible ; si aucune note normale n’existe, saisir une note autorisée après décision humaine, aucune note arbitraire.
5. Pas de règle S6/PFE, pas de traitement national des redoublements ; niveaux et calendrier du prototype configurés localement. L'année démo contient 24 inscrits en A1 et 6 en A3/S5 : A2 utilise le même moteur, unités S3/S4 à configurer pour une autre démonstration. Les catalogues ne sont pas versionnés entre années : la structure/coefficient est verrouillée dès création des résultats. Une évolution officielle nécessite un catalogue versionné (hors prototype).
6. Les cours et contrôles du planning sont des créneaux de démonstration, un horaire par module de chaque type ; les sessions de rattrapage planifiées sont indicatives, elles ne constituent pas automatiquement une convocation d’un étudiant. L’éligibilité pédagogique est calculée séparément.

## 2. Sauvegarder avant toute modification

**Sur ton PC Windows**, ne fais jamais `docker compose down -v`, ne supprime pas la base, ne désinstalle pas le module, ne change pas de nom de dossier projet. Ne touche pas à ton ancien Odoo natif sur 8069.

1. Docker Desktop démarré. Ouvre http://localhost:18069/web/database/manager
2. Backup de la base ensiasd au format ZIP (filestore inclus). Conserve le mot de passe maître privé. Si le gestionnaire est inaccessible, ne continue pas avant d'avoir une sauvegarde ; demander assistance.
3. Extraire MAJ_ERP_ENSIASD_V2.zip dans C:\Projets\MAJ_ERP_ENSIASD_V2 (le dossier doit contenir A_COPIER).
4. Ouvrir PowerShell et exécuter les commandes une par une :

```powershell
cd C:\Projets\erp_ensiasd
docker compose ps
$backup = "C:\Projets\Backup_ENSIASD_V1_" + (Get-Date -Format yyyyMMdd_HHmmss)
New-Item -ItemType Directory -Path $backup
Copy-Item .\addons, .\scripts, .\migration, .\excel_bruts, .\compose.yaml, .\Dockerfile, .\README.md -Destination $backup -Recurse -Force
if (Test-Path .env) { Copy-Item .env $backup -Force }
```

Si un dossier source manque, sauvegarder les autres présents ; ne pas confondre cet instantané des fichiers avec la sauvegarde ZIP de la BDD. La V1 originelle est fournie dans ORIGINAUX_V1 et le ZIP d'origine. Ta configuration personnelle (notamment port 18069, .env) prévaut.

## 3. Copier les fichiers prêts

Toujours depuis C:\Projets\erp_ensiasd :

```powershell
$maj = "C:\Projets\MAJ_ERP_ENSIASD_V2"
docker compose stop odoo
Copy-Item "$maj\A_COPIER\addons\ensiasd_school\*" .\addons\ensiasd_school -Recurse -Force
Copy-Item "$maj\A_COPIER\scripts\*" .\scripts -Recurse -Force
Copy-Item "$maj\A_COPIER\README_V2.md" .\README_V2.md -Force
Get-Content .\addons\ensiasd_school\__manifest__.py
docker compose config --quiet
```

Le manifeste doit indiquer 18.0.2.0.0. Ne remplace PAS compose.yaml ni .env ni Dockerfile : ta configuration fonctionne déjà. Un exemplaire de compose.yaml avec port 18069 est fourni dans REFERENCE seulement. Son volume ./scripts doit être monté sur /scripts:ro, et ./migration sur /migration:ro (ils figuraient déjà dans la V1).

## 4. Tester et mettre à niveau Odoo

Vérifier la syntaxe Python/règles sans serveur Odoo :

```powershell
python -m unittest discover -s scripts\tests -v
```

Attendu : 20 tests OK. Lancer la mise à niveau, pas une réinstallation :

```powershell
docker compose run --rm odoo odoo -d ensiasd -u ensiasd_school --stop-after-init --no-http
```

Attendre la fin ; si une erreur s'affiche, **ne lance pas l'import**, envoie la sortie complète. En cas de succès :

```powershell
docker compose up -d odoo
docker compose ps
docker compose logs --tail=80 odoo
```

Navigateur : http://localhost:18069 puis Ctrl+F5 ; vérifier les menus ENSIASD, Années, Éléments, Coefficients, Évaluations, Absences, Rattrapages, Notes rattrapage, Résultats / inscriptions, Cours et résumés IA. Certains menus peuvent être regroupés sous « … » selon largeur. Si besoin, vérifier que le compte Administrator appartient toujours au groupe ENSIASD / Administration scolarité.

Le changement de version conserve les modèles, identifiants et groupes V1. Les anciens résultats sans inscription sont conservés et marqués « Ancienne note V1 » (hors décisions V2), pas convertis automatiquement. L'import démo refuse explicitement une base contenant déjà des données scolaires V1 : aucune donnée n'est supprimée. Si le refus apparaît, arrêter et demander une migration adaptée ou créer une nouvelle base vierge de démo (ne pas effacer ensiasd).

## 5. Générer, nettoyer et comprendre les 7 fichiers Excel V2

Ton dossier excel_bruts V1 est conservé. Le nouveau script crée **excel_bruts_v2** et **migration/v2**. Exemples déjà générés inclus dans EXEMPLES_V2, mais faire la génération toi-même pour le CR.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install openpyxl tzdata
.\.venv\Scripts\python.exe scripts\data.py generate
explorer .\excel_bruts_v2
Import-Csv .\migration\v2\bilan.csv | Format-Table
Import-Csv .\migration\v2\journal.csv | Where-Object {$_.statut -eq "REJETÉ"} | Format-Table -AutoSize
```

Si tu as déjà créé .venv et installé les bibliothèques : garde-les, passe directement à data.py generate. Le mot generate régénère les sept fichiers V2 (pas la V1), donc après édition des Excel utilise `data.py` sans generate pour nettoyer.

| Fichier | Brut | Valide | Rejeté |
|---|---:|---:|---:|
| Étudiants | 31 | 30 | 1 |
| Professeurs | 9 | 8 | 1 |
| Modules/filières/éléments/évaluations | 120 | 120 | 0 |
| Horaires | 30 | 30 | 0 |
| Contrôles | 30 | 30 | 0 |
| Examens et créneaux rattrapage | 60 | 60 | 0 |
| Notes | 1117 | 1114 | 3 |
| Total | 1397 | 1392 | 5 |

Les 120 lignes du référentiel sont dénormalisées (1 ligne par évaluation configurée) : 30 modules, 60 éléments, 120 évaluations configurées, et non 120 modules. Les 1114 notes se composent de 1080 notes normales et 34 notes de rattrapage. 24 étudiants en A1 × 10 modules + 6 étudiants en S5 × 5 modules = 270 résultats de module. 18 dossiers de rattrapage ont des notes importées, 1 dossier (E008/M01) reste en attente d'ouverture/traitement. Les décisions attendues sont 24 validées, 5 non validées, 1 en attente. Les chiffres reflètent l'exécution du script hors Odoo, pas encore une recette du serveur.

Les 30 modules (15 par filière) permettent de montrer S1/S2 et S5. Des intitulés et coefficients fictifs sont utilisés. Le précédent bilan V1 233/228/5 est conservé en tant que baseline du premier prototype.

Pour prouver que la transformation est réelle : sauvegarder 07_notes.xlsx V2, modifier une note normale valide de l'étudiant E016 dans M06 (colonne H) en 25, enregistrer, fermer Excel, relancer `data.py` sans generate. Attendu 1 rejet supplémentaire et résultat en attente. Restaurer le fichier sauvegardé et relancer data.py avant import. Contrôler que 1397/1392/5 est rétabli. Le journal peut contenir plusieurs événements par ligne (avertissement et/ou correction) : ne pas confondre nombre de lignes corrigées et nombre d'événements.

## 6. Importer via l’ORM et vérifier

Même dossier PowerShell, après module mis à niveau et nettoyage validé :
```powershell
"exec(open('/scripts/import_odoo.py', encoding='utf-8').read())" | docker compose run --rm -T odoo odoo shell -d ensiasd --no-http
```

Ce script crée les filières, enseignants + Employés, étudiants + Contacts, année/inscriptions, modules, éléments et évaluations paramétrées, séances + Calendrier, résultats et notes normales puis rattrapages. Il compare **tous** les résultats et décisions aux calculs issus du nettoyage avant le commit. S'il rencontre une incohérence, il interrompt l'import. Si une base V1 contient des enregistrements, il refuse le chargement démonstration ; ne supprime pas les données pour forcer.

Attendu au premier passage sur la base initialement vide : 2 filières, 8 professeurs, 30 étudiants, 1 année, 30 inscriptions, 30 modules, 60 éléments, 120 évaluations configurées, 120 séances, 270 résultats de modules, 1080 évaluations individuelles, 18 rattrapages, 34 lignes de rattrapage. Après import, l'indication « IMPORT V2 VALIDÉ ET COMMIT EFFECTUÉ » doit apparaître. Ne pas prétendre à la réussite si elle n'apparaît pas.

Vérifier de manière indépendante (lecture seule) :
```powershell
"exec(open('/scripts/check_odoo.py', encoding='utf-8').read())" | docker compose run --rm -T odoo odoo shell -d ensiasd --no-http
```
Si aucune modification manuelle n'est faite, une seconde exécution de import_odoo.py doit être sans duplication. Elle ne doit pas écraser les notes normales déjà saisies et différentes. Après des modifications manuelles en Odoo, check_odoo signale les écarts par rapport au jeu de référence ; ce n'est pas nécessairement une anomalie si les modifications sont voulues.

## 7. Utiliser les menus et réaliser la recette métier

1. **Années** : ouvrir 2026-2027 (démo).
2. **Filières / Professeurs / Étudiants / Modules** : vérifier les effectifs et liens. Contacts/Employés/Calendrier doivent être alimentés.
3. **Éléments / Coefficients** : M01 ERP contient 2 éléments de coefficient 50, chacun CC 40 et examen 60. Les autres modules ont des coefficients 60/40, à titre fictif. Pour créer manuellement un nouveau module, enregistrer le module (semestre obligatoire pour l'utiliser), puis ses éléments, puis les évaluations. Les coefficients sont verrouillés après création des résultats.
4. **Résultats / inscriptions** : ouvrir une inscription. Pour une nouvelle inscription, sélectionner étudiant, année, niveau ; cliquer « Préparer tous les modules » : création des résultats et évaluations non saisies du niveau. Les notes en attente ne constituent pas des zéros acquis. Les boutons/actions de configuration sont réservés au groupe administration.
5. **Évaluations** : rechercher E001, M01, ouvrir une note. Présence = présent, score 0–20 ; absence justifiée = moyenne normale de l'élément indisponible, absence injustifiée = 0 ; « Non saisi » = en attente. Le menu Absences n’est qu’un filtre sur ces mêmes fiches. Les évaluations normales des dossiers dont un rattrapage est déjà ouvert sont verrouillées.
6. **Notes / modules** : consulter la normale, la moyenne recalculée, la note retenue, les éléments et le statut. Pour un dossier en attente de rattrapage (E008/M01), sélectionner le dossier et cliquer « Ouvrir / consulter rattrapage » ; la scolarité prépare les seuls éléments éligibles.
7. **Notes rattrapage** : choisir la ligne de E008 pour l'élément concerné ; statut Note saisie, entrer le score (par ex. 14/20). Répéter pour l'autre élément si éligible, vérifier Note1/Note2/retenue/statut. Faire ce test après check_odoo, puisqu'il modifie la baseline. Aucun second dossier pour le même module/inscription.
8. **Résultats / inscriptions** : ouvrir E009 (3 non-validés mais période validée), E010 (4 non-validés, échec), E011 (note minimale <8, échec), E013 (S5, 2 non-validés : validé), E014 (S5, 3 : non validé). E008 avant rattrapage : période en attente. Le relevé PDF se déclenche via « Relevé PDF » ; vérifier son ouverture et son contenu.
9. **Rôles** : dans Paramètres > mode développeur > Utilisateurs & Sociétés > Groupes, créer/affecter un groupe unique ENSIASD par compte interne (pas de privilèges techniques pour étudiants/professeurs). Dans la fiche Professeur P01 associer le compte prof, et dans Étudiants E001 et E016 associer deux comptes distincts. Ouvrir des fenêtres privées. Prof P01 peut consulter/éditer les évaluations des modules affectés seulement ; il ne modifie ni les coefficients ni les dossiers de rattrapage eux-mêmes. L'étudiant ne lit que ses notes/inscriptions/rattrapages et ses résumés de filière publiés ; il ne crée aucune note. Vérifier aussi les applications standard (hors règles spécifiques).
10. **IA** : conserver la procédure V1 : `docker compose exec ollama ollama pull qwen2.5:3b`, `docker compose exec ollama ollama list`, ouvrir Cours et résumés IA, créer un cours M01 avec support TXT/PDF textuel ≤10 Mo, 30 pages, 12 000 caractères ; enregistrer, générer, relire, publier. Connecter le compte étudiant associé et vérifier la lecture. Évaluer trois cours, durée et fidélité. Cette phase n’est pas testée ici.

### Cas de recette attendus AVANT saisis manuelles

| Cas | Attendu |
|---|---|
| E001 / M01 | Note1=12,5 mais élément=5 ; rattrapage E1=13 ; Note finale=12,5, module validé |
| E002 / M01 | 9,5 → nouvelle 14,5 → retenue 12 |
| E003 / M01 | 10,5 → 8,5 → 10,5 ; non validé |
| E004 / M01 | Élément 6 et 18 ; moyenne 12 ; validé |
| E006 / M01 | Absence justifiée ; Note1 non disponible ; résultat recalculé puis plafonné par hypothèse |
| E007 / M01 | Absence injustifiée ; 0 à une évaluation et rattrapage bloqué |
| E008 / M01 | Rattrapage non encore traité ; module + période en attente |
| E009 | A1, 3 non-validés, moyenne et minimum suffisants : validé |
| E010 | A1, 4 non-validés : non validé |
| E011 | A1, minimum 7 : non validé malgré moyenne globale suffisante |
| E013 | S5, 2 non-validés : validé |
| E014 | S5, 3 non-validés : non validé |
| E015 | S5, minimum 7 : non validé |

## 8. Captures et rapport (25 pages maximum)

Conserver : (1) module mis à jour et menus, (2) exemple élément/coefficients, (3) bilan V2 + journal des rejets, (4) contrôle import/recette Odoo, (5) résultats normaux, (6) rattrapage plafonné et seuil élément, (7) absence injustifiée, (8) résultat A1 3 vs 4 non-validés et S5 2 vs 3, (9) relevé PDF réel si fonctionnel, (10) rôles et tests, (11) IA et ses limites. Ne pas supprimer tes captures V1 ; elles montrent la démarche incrémentale. Inclure les trois modules standards réellement utilisés, la répartition et lien GitHub, plan de formation et conduite du changement. Les données des captures doivent être fictives, et masquer les mots de passe.

## 9. Si une erreur intervient

Consulter `docker compose logs --tail=100 odoo` ; en cas d'erreur durant `docker compose run`, conserver la sortie de cette commande (conteneur temporaire supprimé à la fin). Ne pas relancer la mise à niveau/import plusieurs fois au hasard. Ne jamais supprimer les volumes. Si nécessaire, conserver l'état en erreur et demander assistance. Pour revenir à V1, **restaurer la sauvegarde ZIP de base dans une base distincte** (nom ensiasd_v1_restauree), et restaurer les sources personnelles V1 dans un dossier de travail distinct ; éviter d'exécuter une V1 sur une base déjà mise à niveau. Une sauvegarde de fichiers seule ne restaure pas le schéma de la base.

## 10. Vérifications faites hors Odoo

- Code original téléchargé de la bibliothèque, V1 conservé.
- Analyse syntaxique Python et XML/CSV/YAML.
- 20 tests unitaires Python de validation réussis.
- Génération/extraction/nettoyage réels des sept Excel exécutés : 1397/1392/5.
- Mutation d'une note valide en 25 → 1 rejet de plus ; restauration et retour au bilan initial.
- Le serveur Odoo et Docker ne sont pas disponibles dans l'environnement de préparation : mise à niveau, import ORM, règles réelles, interface et PDF restent à vérifier sur ton PC. Ne pas les présenter comme déjà validés.

Références techniques : https://www.odoo.com/documentation/18.0/developer/reference/backend/orm.html ; https://www.odoo.com/documentation/18.0/developer/reference/backend/reports.html ; PDF des modalités fourni par l'étudiant.
