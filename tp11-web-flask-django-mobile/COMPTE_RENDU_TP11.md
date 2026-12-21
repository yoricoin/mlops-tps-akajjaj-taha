# Compte-Rendu — TP 11 : Applications web et mobile pour le modèle (Flask, Django, React Native & Flutter)

**Étudiant** : AKAJJAJ Taha — 5IASDR4 (EMSI)  
**Module** : MLOps — Partie 9 du cours  
**Dépôt** : `tp-mlops/tp11-projet/`

---

## Réponses aux 10 questions du compte rendu

### 1. Avec la version 1 du site Flask, un montant de `-5` donne un verdict. Pourquoi le modèle ne proteste-t-il pas ? À quels endroits du projet vérifie-t-on maintenant les données ?
Un modèle de machine learning (`RandomForestClassifier`) ne manipule que des vecteurs numériques : pour lui, `-5.0` est simplement un flottant inférieur aux seuils de ses arbres de décision, il ne connaît pas les règles métier (un montant bancaire ne peut pas être négatif).  
On vérifie désormais les données à **trois niveaux** :
- **Côté client / navigateur** : validation HTML5 générée par le formulaire (`min="0.01"`) et conversion contrôlée dans l'application mobile (`tryParse ?? -1`).
- **Côté serveur web** : bornes explicites `BORNES` dans Flask v2 (`web_flask/app.py`) et validation `TransactionForm` (`min_value` / `max_value`) dans Django (`fraude/forms.py`).
- **Côté API (source de vérité)** : schéma Pydantic `Transaction` (`gt=0, le=1_000_000`, `extra="forbid"`) qui rejette toute donnée invalide avec un code HTTP **422**.

---

### 2. Le site Flask charge `model.pkl`, le site Django appelle l'API. Comparez les deux approches quand une nouvelle version du modèle est livrée.
- **Approche Flask (modèle embarqué)** : le fichier `model.pkl` est copié dans l'application. Si 3 clients existent (web, mobile, guichet), il faut maintenir 3 copies du modèle, 3 jeux de dépendances scikit-learn/pandas, et redéployer chaque application à chaque mise à jour du modèle.
- **Approche Django (client de l'API)** : le modèle vit à un seul endroit (l'API FastAPI). Une nouvelle version du modèle se déploie uniquement côté API sans toucher au code ni redéployer Django ou l'application mobile, tant que le contrat d'API reste respecté.

---

### 3. Dans Django, à quoi servent `models.py`, `forms.py`, `views.py`, `urls.py` et `admin.py` ? Que garde la base du site que le journal de l'API ne garde pas, et pourquoi ?
- `models.py` : définit la structure de la table SQLite `Verification` (une ligne par vérification).
- `forms.py` : définit les champs du formulaire HTML et leurs règles de validation (`min_value`, `max_value`).
- `views.py` : orchestre le traitement HTTP (valide le formulaire, appelle l'API avec `X-API-Key` et `timeout=5`, enregistre la vérification en base, gère les erreurs réseau).
- `urls.py` : associe les routes URL (`""`, `"admin/"`) aux vues correspondantes.
- `admin.py` : expose la table `Verification` dans l'interface d'administration `/admin/` avec colonnes et filtres.

La base Django conserve les **données métier de la transaction** (`montant`, `anciennete`, `freq_24h`, `nuit`) ainsi que la prédiction et `id_requete`, tandis que le journal de l'API ne logue **aucune donnée personnelle/métier** (uniquement `id_requete`, `version_modele`, `proba`, `duree_ms`) afin de respecter la confidentialité (RGPD / sécurité des logs) tout en permettant la corrélation via `id_requete`.

---

### 4. Pourquoi l'application dans le navigateur (ports 8081 et 8082) a-t-elle besoin de CORS, alors que le site Django ou l'application sur un téléphone n'en ont pas besoin ? Que faire si une nouvelle page web tourne sur le port 8090 ?
**CORS (Cross-Origin Resource Sharing)** est une politique de sécurité appliquée **uniquement par les navigateurs web** lorsqu'une page d'une origine (`http://localhost:8081`) appelle une API sur une autre origine (`http://localhost:8000`).  
- Le site **Django** appelle l'API de **serveur à serveur** (`requests.post` en Python) : aucun navigateur n'intervient.
- Une application **mobile native** (Android/iOS) fait des requêtes HTTP directes hors navigateur.

Si une nouvelle page web tourne sur le port `8090`, il faut ajouter `http://localhost:8090` à la variable `ORIGINES_WEB` dans `api/.env`, puis **redémarrer l'API** (car `.env` n'est lu qu'au démarrage) et vérifier avec `verifier_cors.py`.

---

### 5. Que désigne `localhost` dans l'émulateur Android ? Pourquoi `10.0.2.2` échoue-t-il dans Chrome, et comment `kIsWeb` règle-t-il le problème ? Quelle adresse met-on pour un vrai téléphone ?
- Dans l'émulateur Android, `localhost` (`127.0.0.1`) désigne **l'émulateur lui-même**, et non l'ordinateur hôte qui exécute l'API.
- `10.0.2.2` est un alias réseau spécial créé uniquement par l'émulateur Android pour joindre le poste hôte. Dans Chrome sur Windows, cette adresse n'existe pas : la requête attend jusqu'au timeout puis échoue.
- En Flutter, `kIsWeb` vaut `true` dans un navigateur et `false` sur mobile/émulateur, ce qui permet de choisir automatiquement `http://localhost:8000` sur le web et `http://10.0.2.2:8000` sur l'émulateur.
- Sur un **vrai téléphone** connecté au même Wi-Fi, on met l'**adresse IPv4 locale du poste** (ici `http://192.168.223.1:8000`).

---

### 6. Pourquoi teste-t-on la couche service (étape 12) avant d'écrire l'écran ? Que se passerait-il au cas 5 sans délai d'attente ?
Tester la couche service sans écran (`essai.mjs` / `bin/essai.dart`) permet de vérifier rapidement et de façon reproductible la gestion réseau, la sérialisation JSON et les codes d'erreur (200, 401, 422, réseau coupé, timeout) en isolant les bugs réseau des bugs d'interface graphique.  
Au **cas 5 (serveur muet)**, sans délai d'attente (`.timeout(delai)` en Dart ou `AbortController` + `setTimeout` en JS), la promesse HTTP ne se résoudrait jamais : le bouton resterait grisé indéfiniment et l'écran serait bloqué.

---

### 7. Citez les quatre états de l'écran et expliquez pourquoi le bouton est désactivé pendant l'appel.
Les quatre états de l'écran sont :
1. **Formulaire / initial** : saisie des champs, bouton actif.
2. **Chargement (`enCours = true`)** : indicateur de progression (`ActivityIndicator` / `CircularProgressIndicator`).
3. **Résultat (`resultat != null`)** : affichage du verdict, de la probabilité, de la version du modèle et de `id_requete`.
4. **Erreur (`erreur != null`)** : affichage d'un message clair sans crash ni trace technique.

Le bouton est désactivé (`disabled={enCours}` / `onPressed: enCours ? null : verifier`) pendant l'appel pour éviter les **doubles clics / doubles envois** vers l'API, qui créeraient des requêtes concurrentes, fausseraient l'affichage et gaspilleraient le quota de débit.

---

### 8. À l'étape 15, l'API est passée d'uvicorn à un conteneur sans modification des applications. Qu'est-ce qui l'a rendu possible ?
C'est le **contrat d'API** : même protocole HTTP, même port exposé (`8000:8000`), même route (`POST /v1/predict`), mêmes en-têtes (`Content-Type`, `X-API-Key`), même schéma JSON d'entrée/sortie et même politique CORS chargée via `--env-file .env`. Les clients sont découplés de l'infrastructure d'exécution.

---

### 9. La clé `cle-app-mobile-tp11` est lue par Django dans `.env`, mais écrite dans la configuration de l'application mobile. Dans quel cas reste-t-elle secrète ? Que mettre en place pour une application grand public ?
- Elle reste **secrète uniquement côté serveur Django**, car le code et le fichier `.env` ne quittent jamais le serveur (le navigateur ne voit jamais la clé).
- Dans une application mobile (ou web SPA), tout ce qui est livré au client peut être extrait (décompilation APK, onglet Réseau F12) : la clé n'est donc pas un secret mais un simple identifiant d'application.
- Pour une application grand public, il faut mettre en place une **authentification par utilisateur** (OAuth 2.0 / OpenID Connect avec jetons JWT à durée de vie courte), un **backend-for-frontend (BFF)** ou une **API Gateway** avec limitation de débit par utilisateur/IP.

---

### 10. Android refuse le HTTP en clair par défaut. Que faut-il changer avant de publier l'application, côté API et côté application ?
- **Côté API** : exposer l'API en **HTTPS** avec un certificat TLS valide (via un reverse proxy comme Nginx/Caddy/Traefik ou un service cloud managé) et n'autoriser que les origines HTTPS.
- **Côté application** : remplacer `http://...` par `https://...` dans `config.dart` / `config.js`, et **retirer** `android:usesCleartextTraffic="true"` du `AndroidManifest.xml`.
