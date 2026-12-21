# Compte-Rendu — TP 10 : Construire, déployer et sécuriser l'API REST du modèle

**Module** : Déploiement d'Applications Intelligentes · MLOps  
**Auteur** : Taha  
**Environnement** : Windows PowerShell, Python 3.12, FastAPI 0.162, Uvicorn, Flask 3.1, Docker  
**Date de réalisation** : Novembre 2026  

---

## 1. Synthèse de l'Expérimentation

Le TP 10 met en pratique l'ensemble des règles de l'art pour l'industrialisation et la sécurisation d'une API REST de Machine Learning :
1. **Partie A (Comparaison des cadres)** : Confrontation directe entre Flask et FastAPI sur la gestion des erreurs de saisie client (erreur non gérée 500 vs validation déclarative Pydantic 422).
2. **Partie B (API industrielle en 6 étapes)** : Mise en production d'une API FastAPI respectant le contrat d'interface, testée avec `pytest`, avec mesure d'impact du rechargement de modèle et passage à l'échelle multi-processus (`--workers 2`).
3. **Partie C (8 Attaques vs 8 Défenses)** : Simulation concrète d'attaques réelles (écoute réseau, dictionnaire sur clé d'API, inspection d'images Docker, données piégées, déni de service par inondation, fuites de traces d'erreur, escalade de privilèges root) et validation des contre-mesures MLOps.

---

## 2. Réponses Détaillées aux 9 Questions du TP

### Question 1 : Pour `montant=abc`, Flask a répondu 500 et FastAPI 422. Lequel aide le développeur de l'application cliente, et pourquoi ?
- **FastAPI avec le code HTTP 422 aide considérablement le développeur client**.
- **Pourquoi** : 
  - FastAPI intercepte l'erreur grâce au schéma Pydantic *avant* que le modèle ne soit sollicité. Il renvoie un objet JSON structuré précisant le champ exact en faute (`loc: ["body", "montant"]`) et la nature précise de l'erreur (`"Input should be a valid number, unable to parse string as a number"`). Le développeur client peut corriger son code ou afficher un message explicite à l'utilisateur final.
  - À l'inverse, Flask transmet `"abc"` au modèle Scikit-Learn qui explose dans NumPy (`ValueError`). Le serveur plante et renvoie un code **500 Internal Server Error** accompagné d'une page HTML générique. Le développeur client n'a aucune information sur la cause du rejet et suppose un dysfonctionnement interne du serveur.

---

### Question 2 : Différence entre les codes 404, 405 et 422 (Étape 4)
- **404 Not Found** : L'adresse URL demandée n'existe pas sur le serveur (ex: appel sur `/predict` alors que la route a été renommée en `/v1/predict`).
- **405 Method Not Allowed** : L'URL demandée existe, mais la méthode HTTP employée n'est pas acceptée par cette route (ex: envoyer un `GET` sur `/v1/predict` qui n'accepte que `POST`).
- **422 Unprocessable Content** : L'URL et la méthode sont correctes, le corps de la requête est un JSON valide, mais les données ne respectent pas le contrat du schéma Pydantic (valeur non numérique, montant négatif, champ obligatoire manquant ou champ imprévu).

---

### Question 3 : Deux médianes de l'Étape 6 et leur rapport & Détection du problème
- **Médiane modèle chargé une seule fois au démarrage** : **65.5 ms** (débit : **14.1 req/s**, p95 : 86.2 ms).
- **Médiane modèle rechargé à chaque requête** : **271.2 ms** (débit : **3.6 req/s**, p95 : 334.2 ms).
- **Rapport de performance** : Recharger le modèle à chaque appel rend le service **4.14 fois plus lent** et divise son débit par 4.
- **Pourquoi les tests de l'étape 5 passent quand même avec `main_lent.py`** :
  Les tests unitaires (`tests/test_api.py`) sont des tests purement **fonctionnels**. Ils vérifient uniquement la conformité de la réponse (`status_code == 200`, probabilité correcte, présence de `id_requete`). Comme `main_lent.py` effectue le calcul mathématique exact et renvoie la bonne prédiction, les assertions fonctionnelles réussissent.
- **Quel type de test aurait détecté le problème ?** :
  Des **tests de performance / charge** (tests de latence sous charge comme `tests/charge.py`) ou des assertions de temps maximal d'exécution (ex: `assert duree < 100` ms dans le cadre d'un contrat de niveau de service SLA/SLO).

---

### Question 4 : Deux débits de l'Étape 7 & Respect de la limite de 60 req/min avec 2 workers
- **Débit 1 processus (20 clients)** : **12.2 req/s** (médiane : 1632.9 ms, p95 : 1974.4 ms).
- **Débit 2 processus (20 clients)** : **23.3 req/s** (médiane : 818.3 ms, p95 : 1458.2 ms).
  *(Le débit est quasiment doublé (+91%) et le temps de réponse médian est divisé par 2).*
- **Respect de la limite de 60 requêtes/minute avec `--workers 2`** :
  **Non, elle n'est plus respectée exactement**. Dans l'implémentation de l'étape 13, le dictionnaire `appels` est stocké en mémoire locale du processus Python (`defaultdict(deque)`). Avec 2 workers, chaque processus possède son propre espace mémoire indépendant. Le système d'exploitation répartissant les requêtes entre les deux processus, un attaquant peut théoriquement faire passer jusqu'à 60 requêtes sur le worker 1 ET 60 requêtes sur le worker 2, soit **120 requêtes par minute**.
  *Pour une application multi-processus ou distribuée, le compteur de débit doit être centralisé dans un cache partagé (Redis) ou géré en amont par une API Gateway.*

---

### Question 5 : Protection d'une clé de 43 caractères en HTTP et combinaison obligatoire
- **Une clé de 43 caractères aléatoires aurait-elle été protégée en HTTP ?** :
  **Absolument pas**. En HTTP, les en-têtes réseau circulent en texte clair sans chiffrement. Même une clé d'une complexité cryptographique maximale générée par `secrets.token_urlsafe(32)` est interceptée et lue immédiatement par l'espion dès la première transaction (comme démontré à l'étape 9).
- **Combinaison obligatoire** :
  Il faut **toujours combiner HTTPS et Clé d'API forte** :
  - **HTTPS (TLS)** protège les données et la clé en vol contre l'écoute et l'interception sur le réseau (*Man-in-the-Middle*).
  - **La clé d'API forte** protège contre les attaques de devinette par dictionnaire ou force brute.

---

### Question 6 : Attaques sur la clé d'API non comptabilisées par `limiter_debit` & Protection
- **Problème constaté** : Dans la signature FastAPI, `limiter_debit` dépend de `verifier_cle`. Si la clé fournie est invalide, `verifier_cle` lève immédiatement une exception HTTP 401 avant même que l'appel ne soit enregistré dans l'historique de débit. L'attaquant peut donc tester des millions de clés sans jamais être bloqué par le code 429.
- **Protection proposée** :
  1. **Limiter le débit par adresse IP** (`request.client.host`) *avant* de valider la clé : bloquer temporairement toute IP qui accumule plus de 5 échecs 401 consécutifs (principe de Fail2ban).
  2. Mettre en place un délai de temporisation exponentiel (*exponential backoff / rate limit backoff*) sur les réponses 401.
  3. Déléguer la protection anti-brute-force à un reverse-proxy / WAF (Web Application Firewall) ou une passerelle cloud.

---

### Question 7 : `.env` dans `.gitignore` et `.dockerignore` & Placement en production
- **Pourquoi `.gitignore`** : Évite de pousser les secrets dans le système de gestion de versions (Git), ce qui exposerait la clé d'API à toute personne ayant accès à l'historique ou en cas de fuite du code source.
- **Pourquoi `.dockerignore`** : Évite d'embarquer accidentellement le fichier `.env` dans le système de fichiers de l'image Docker lors de l'étape de construction (`COPY . .`). Si le fichier était dans l'image, n'importe quel utilisateur disposant de l'image pourrait lire la clé en exécutant `docker run ... cat .env`.
- **Où placer la clé en production** :
  La clé doit résider dans un coffre-fort de secrets dédié (ex: **HashiCorp Vault**, **AWS Secrets Manager**, **Google Secret Manager**, ou **Kubernetes Secrets**) et être injectée dynamiquement en variable d'environnement au démarrage du conteneur sans jamais être écrite sur le disque.

---

### Question 8 : Dangerosité d'une probabilité pour `nuit = 7` par rapport à une erreur 500
- Une **erreur 500** est un échec bruyant et visible : le serveur s'arrête, l'incident est consigné dans les alertes de supervision et l'équipe technique intervient.
- Renvoyer un code **200 OK avec une probabilité pour `nuit = 7` ou `montant = -5000`** est une **défaillance silencieuse** (*silent failure*). Le modèle Scikit-Learn extrapole mathématiquement en dehors de son domaine de validité. Il produit un score dénué de tout sens économique sans que personne ne s'en rende compte : des fraudes critiques peuvent être validées silencieusement et des virements normaux rejetés à tort. Les erreurs silencieuses sont les plus coûteuses et destructrices en environnement bancaire.

---

### Question 9 : Répartition des 8 pratiques (Code API vs Déploiement)

| Pratique de Sécurité | Assurée par le Code de l'API | Assurée par le Déploiement (Serveur, Conteneur, Réseau) |
| :--- | :---: | :---: |
| **1. HTTPS** | | **X** (Terminaison TLS gérée par le serveur web, Nginx ou l'Ingress Kubernetes) |
| **2. Clé d'API forte** | **X** (Vérification à temps constant `secrets.compare_digest`) | |
| **3. Gestion des Secrets** | | **X** (Clé injectée via variables d'environnement au runtime, `.gitignore`, `.dockerignore`) |
| **4. Validation stricte** | **X** (Schéma Pydantic : types, bornes `gt=0, le=1M` et `extra="forbid"`) | |
| **5. Limite de débit** | **X** (Logique applicative en mémoire) | **X** (Gestion globale recommandée via API Gateway ou Redis) |
| **6. Erreurs discrètes** | **X** (`debug=False`, interception propre des exceptions) | |
| **7. Conteneur sans privilèges** | | **X** (`RUN useradd` et `USER app` dans le Dockerfile / `securityContext` k8s) |
| **8. Journalisation saine** | **X** (Filtrage des données sensibles : journaliser identifiants et métriques, jamais de PII) | |

---

## 3. Bilan Récapitulatif Officiel

### Mesures de Performance (Étapes 6 & 7)
| Configuration | Débit (req/s) | Latence Médiane | Latence p95 |
| :--- | :---: | :---: | :---: |
| **Modèle chargé une seule fois (démarrage)** | **14.1** | **65.5 ms** | **86.2 ms** |
| **Modèle rechargé à chaque requête (lent)** | **3.6** | **271.2 ms** | **334.2 ms** |
| **1 processus Uvicorn (20 clients)** | **12.2** | **1632.9 ms** | **1974.4 ms** |
| **2 processus Uvicorn (20 clients)** | **23.3** | **818.3 ms** | **1458.2 ms** |

### Tableau Comparatif Sécurité (Étapes 9 à 16)
| Pratique | Attaque Simulée | Brouillon Vulnérable | Version Sécurisée |
| :--- | :--- | :--- | :--- |
| **1. HTTPS** | Écoute espion réseau | Requête, clé `admin` et données en clair | Flux TLS chiffré (octets hexadécimaux indéchiffrables) |
| **2. Clé d'API** | Dictionnaire de mots de passe | Clé `admin` trouvée en 11 essais (HTTP 200) | Échec total (14 essais rejetés avec HTTP 401) |
| **3. Secrets** | `docker history` / `printenv` | Clé `k3y-ex3mple-2026` exposée dans l'image | Aucun secret dans l'image (injecté au runtime) |
| **4. Validation** | 6 dossiers piégés | Accepte valeurs absurdes, crash 500 sur le reste | Rejette les 6 pièges avec HTTP 422 sans toucher au modèle |
| **5. Débit** | Inondation 100 requêtes | 100/100 requêtes traitées (risque de DoS) | 60 HTTP 200 puis 40 HTTP 429 (*Too Many Requests*) |
| **6. Erreurs** | Saisie `montant="abc"` | Fuite de 5420 caractères (chemins, code, libs) | Réponse 422 sans trace interne ; si 500, texte neutre 21 car |
| **7. Privilèges** | `touch models/modele_pirate.pkl` | Utilisateur root : création pirate autorisée | Utilisateur `app` : création rejetée (*Permission denied*) |
| **8. Journal** | Audit des logs | Fuite de la clé et données financières en clair | Traces anonymes (`id`, `duree_ms`, alertes 401/422/429) |

