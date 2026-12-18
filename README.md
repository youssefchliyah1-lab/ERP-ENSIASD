# ENSIASD — ERP de scolarité, prototype pédagogique
Odoo 18 Community + PostgreSQL 15 + Ollama Qwen2.5 3B. Données fictives exclusivement. Code de départ, non testé dans un véritable serveur Odoo dans cet environnement. Vérifier chaque étape et consigner les écarts dans le rapport.

## 1. Préparer Windows
Installer Docker Desktop (moteur WSL 2, conteneurs Linux), VS Code, Python 3.11+ et Git. Dans PowerShell administrateur : `wsl --install --no-distribution` (si nécessaire), `wsl --update`, redémarrer puis lancer Docker Desktop. Vérifier `docker version`, `docker compose version`, `py --version`, `git --version`. Décompresser le ZIP dans un dossier simple, ouvrir PowerShell dans le dossier contenant compose.yaml.

## 2. Démarrer
```powershell
# mot de passe de démonstration local uniquement ; personnaliser AVANT le premier démarrage
Copy-Item .env.example .env
# éditer .env si souhaité ; ne jamais le publier
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs --tail=80 odoo
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama run qwen2.5:3b "Résume en français : Un ERP centralise les données."
```
Ouvrir http://localhost:8069. Créer la base `ensiasd` (mot de passe maître selon écran, mot de passe administrateur personnel, langue français, pays Maroc, pas de données de démonstration). Conserver le mot de passe maître et le compte admin hors du dépôt.
Activer le mode développeur via Paramètres ou `?debug=1`. Applications > Mettre à jour la liste des applications > rechercher ENSIASD > Activer. Les dépendances Contacts, Employés, Calendrier sont installées automatiquement. Paramètres > Utilisateurs > administrateur : ajouter le rôle ENSIASD Administration scolarité. Se reconnecter. Régler le fuseau horaire Africa/Casablanca.

## 3. Produire les sept fichiers Excel et les nettoyer
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install openpyxl tzdata
.\.venv\Scripts\python.exe scripts\data.py generate
```
Ouvrir `excel_bruts` et `migration` : les sept Excel contiennent des doublons, email incohérent, téléphone absent, date non uniforme, note finale fausse, note hors plage, référence inconnue. Ne pas modifier les originaux après capture. `journal.csv` contient la ligne Excel et le motif; `bilan.csv` compare brut/valide/rejeté. Pour rejouer le nettoyage sans écraser les sources : ` .\.venv\Scripts\python.exe scripts\data.py `. Le jeu initial attendu donne 233 lignes brutes, 228 conservées (30 étudiants, 8 enseignants, 10 modules, 30 séances et 150 notes), 5 rejets. Deux filières distinctes sont déduites du fichier modules. Une valeur de téléphone facultative reste vide. Le script ne devine pas les corrections des références inconnues ni des notes impossibles. Les dates locales sont converties en UTC.

## 4. Importer
```powershell
Get-Content -Raw -Encoding UTF8 .\scripts\import_odoo.py | docker compose run --rm -T odoo odoo shell -d ensiasd --no-http
```
L'ORM met à jour les données par code ou couple étudiant/module et crée les liens Contacts, Employés et Calendrier. Sur une base vide : 2 filières, 30 étudiants, 8 professeurs, 10 modules, 30 séances, 150 notes. Les événements privés standard sont créés pour l'administration ; les utilisateurs consultent le planning personnalisé filtré. Un seul commit final est effectué ; en cas d'erreur vérifier le journal console, corriger et relancer. Pour tester un import manuel distinct, exporter depuis une liste Odoo avec l'option compatible import, utiliser un CSV conforme et identifiants externes stables (voir documentation Odoo 18). Ne pas doubler l'import principal.

## 5. Paramétrer et tester les rôles
Créer trois comptes internes distincts (en plus de l'administrateur technique) dans Paramètres > Utilisateurs : admin_scolarite (Administration scolarité), prof_test (Professeur), etudiant_test (Étudiant). Affecter un seul rôle ENSIASD par compte ; ne pas donner les droits administration à prof/étudiant. Ajouter un second étudiant pour le test de cloisonnement. Dans ENSIASD > Professeurs, associer prof_test à P01 ; Étudiants, associer etudiant_test à E001 et le second à E016 (autre filière). Connexion via fenêtres privées séparées. M01 est affecté à P01. Les rôles sont des ACL et règles d'enregistrement du module personnalisé ; les ACL des applications standard ne sont pas redéfinies. Vérifier aussi les accès aux menus standard et à leurs données avant toute utilisation réelle (les utilisateurs internes peuvent avoir accès à des contacts). Ce prototype n'est pas un déploiement de production. Ne pas utiliser de vraies données personnelles.

## 6. Tester l'IA
Créer trois TXT UTF-8 pédagogiques (ERP, bases de données, réseaux), ou PDF contenant du texte, max 10 Mo, 30 pages et 12 000 caractères. Compte prof_test : ENSIASD > Cours et résumés IA > Nouveau, nom, module M01, joindre TXT/PDF, enregistrer > Générer le résumé IA > relire et corriger si besoin > Enregistrer > Publier après relecture. Vérifier que le modèle et la date sont enregistrés. Déconnexion > étudiant E001 : résumé consultable. E016 : non accessible. Pour d'autres modules, utiliser l'administrateur scolarité ou affecter les comptes enseignants correspondants. Tester le PDF image et un fichier trop long (refus), puis `docker compose stop ollama` (erreur contrôlée) et `docker compose start ollama`. Ne pas publier avant relecture. Chronométrer 3 générations et noter fidélité, couverture, clarté /5, erreurs, limites. En cas de lenteur, allouer davantage de RAM, réduire la taille du cours ; le prototype utilise un appel synchrone limité à 100 s côté HTTP et le serveur peut aussi imposer ses propres délais. Pas d'OCR, pas de résumé de très longs supports, pas de garantie de fidélité.

## 7. Recette et mise à jour
Tester notes hors [0,20], étudiant d'une autre filière, doublon, créneau chevauché, cloisonnement des notes et cours, absence de droits de création pour étudiant. Mesurer les résultats réels. Pour mettre à jour après modification du module :
```powershell
docker compose stop odoo
docker compose run --rm odoo odoo -d ensiasd -u ensiasd_school --stop-after-init --no-http
docker compose up -d odoo
```
Ne pas supprimer les volumes. Pour arrêter : `docker compose stop`, pour reprendre : `docker compose up -d`. `docker compose down -v` détruit les données et modèles : à éviter.

## 8. Sauvegarder et livrer
Dans le gestionnaire de bases Odoo `/web/database/manager` > Backup > ZIP (base + filestore) avec mot de passe maître. Tester restauration vers une base distincte. Déposer code dans dépôt GitHub privé ou public uniquement avec données fictives, sans secrets ni sauvegarde de base. Ajouter `.venv/` à .gitignore si absent. `git init`, `git add .`, `git commit -m "Prototype ERP ENSIASD"`, `git branch -M main`, `git remote add origin <URL_REELLE>`, `git push -u origin main`. Donner accès au professeur si privé. Rapport PDF <=25 pages, captures réelles, tableau des contributions effectives, lien GitHub accessible. Formation : admin 1h30, prof 1h, étudiants 30 min. Prévoir pilote, référent, collecte des retours, procédure de retour au système initial.

## Sources
- https://github.com/docker-library/docs/tree/master/odoo
- https://www.odoo.com/documentation/18.0/applications/essentials/export_import_data.html
- https://www.odoo.com/documentation/18.0/developer/reference/backend/security.html
- https://ollama.com/library/qwen2.5
- https://docs.ollama.com/api/generate
