# TP 7 — Synthèse et Comparaison : Automatisation des Workflows MLOps

## Étape 9 — Tableau Comparatif des Paradigmes d'Automatisation

| Dimension | Orchestrateur de données (Prefect) | Automatisation Low-Code / Événementielle (Node-RED) | Chaîne d'Intégration Continue (CI/CD : GitHub Actions / GitLab CI) |
| :--- | :--- | :--- | :--- |
| **Ce qui déclenche l'exécution** | Planification temporelle (`cron`), file de travail (`work-pool`), appel d'API ou déclencheur d'événement Prefect | Événements asynchrones en temps réel (clic utilisateur, minuterie d'intervalle, webhook HTTP, message MQTT, erreur interceptée) | Événement sur le dépôt Git (`git push`, `pull request`, création de release/tag) |
| **Qui peut la modifier** | Développeurs / Data Engineers / Data Scientists à l'aise avec Python | Profils métier, ingénieurs d'exploitation, techniciens, développeurs souhaitant prototyper visuellement sans code | DevOps, ingénieurs logiciels via des fichiers de configuration déclaratifs YAML |
| **Ce qui se passe en cas d'échec** | Politique de réessais configurables (`retries`, `retry_delay_seconds`), bascule en état `Failed`, arrêt sécurisé du flux avant promotion | Routage visuel des exceptions (`catch`), déclenchement de branches de secours, journalisation d'alertes (`alertes.log`), notifications | Échec du build/job, blocage du merge ou du déploiement, notification par e-mail ou Slack |
| **Comment on la versionne** | Comme du code source standard en Python (`flow_mlops.py`) tracké dans Git | Export/Import en fichiers structurés JSON (`nodered/flows.json`) versionnés dans Git | Fichiers YAML déclaratifs versionnés à la racine du dépôt Git (`.github/workflows/*.yml`) |
| **Type de tâche adapté** | Pipelines de données lourds, calcul scientifique, réentraînement régulier, validation métrique, orchestration de tâches avec graphe DAG | Surveillance continue (Synthetic monitoring), glue API, passerelles IoT, alertes temps réel, tableaux de bord interactifs légers | Tests unitaires, validation de syntaxe (linter), packaging de conteneurs Docker, tests d'intégration, déploiement continu |

**Conclusion attendue :** Prefect exécute et surveille des **traitements récurrents** écrits en Python ; Node-RED branche ces traitements sur des **événements** (un bouton, une minuterie, une erreur) sans code ; une chaîne CI valide le **code** à chaque modification. Les trois approches sont hautement complémentaires.

---

## Réponses aux Questions du Compte Rendu

### 1. Quelle différence de rôle entre un orchestrateur (Prefect), un outil d'automatisation low-code (Node-RED) et une chaîne d'intégration continue ?
- **L'orchestrateur (Prefect) :** Il gère le cycle de vie, la dépendance et l'état des **données et des modèles**. Il pilote l'exécution ordonnée des étapes d'un pipeline ML complexe (ingestion, entraînement, évaluation, validation), gère la résilience (réessais en cas d'aléa réseau), et trace l'historique d'exécution dans une interface d'observabilité.
- **L'outil low-code (Node-RED) :** Il joue le rôle d'**aiguilleur événementiel et de superviseur temps réel**. Il permet d'interconnecter des API hétérogènes sans écrire de code lourd, de déclencher des actions sur des événements externes (clic sur un bouton métier, réception d'un webhook), et d'assurer une sonde continue de santé du modèle en production.
- **La chaîne CI/CD (GitHub Actions / GitLab CI) :** Elle valide et déploie le **code**. Son rôle est de s'assurer que toute modification du code source respecte les normes de qualité (tests unitaires, formatage, audit de sécurité) et de construire les artéfacts livrables (images Docker, paquets Python).

### 2. Le workflow échoue à 6 h du matin un lundi. Comment l'équipe l'apprend-elle, et que doit-elle trouver ? Comment Node-RED pourrait-il aider ?
- **Constat de l'équipe :**
  - Dans l'interface de Prefect, l'exécution apparaît en **rouge** (`Failed`).
  - L'équipe y trouve immédiatement le journal d'exécution précisant la tâche défaillante : ici la tâche `valider` avec l'exception levée (ex : `ValueError: F1 0.2013 < seuil 0.82 : modele refuse`).
  - L'équipe constate également qu'aucun modèle n'a été promu en production, garantissant l'intégrité du service.
- **Apport de Node-RED :**
  - Node-RED peut interroger l'API de Prefect ou recevoir un webhook Prefect à l'issue du flow. Dès qu'un statut `Failed` est détecté, Node-RED peut envoyer instantanément une alerte enrichie (Slack, Teams, SMS ou e-mail) à l'équipe d'astreinte, contenant le lien direct vers le run et la métrique en cause, évitant que l'équipe ne découvre l'échec plusieurs heures plus tard.

### 3. Pourquoi avoir mis deux réessais sur la tâche de pipeline, mais aucun sur la tâche de validation ?
- **Sur `rejouer_pipeline` (`retries=2`) :** Le pipeline DVC effectue des opérations d'E/S (lecture de gros fichiers, synchronisation cache, accès réseau aux données distantes). Ces étapes sont sujettes à des défaillances transitoires (latence disque, coupure réseau momentanée). Réessayer 2 fois permet de surmonter un bug d'infrastructure sans intervention humaine.
- **Sur `valider` (aucun réessai) :** La validation est une vérification **déterministe et sémantique**. Les métriques d'évaluation (`metrics.json`) sont calculées et fixes. Si le score F1 est inférieur au seuil de 0.82, réexécuter la comparaison mathématique $F1 < 0.82$ produira inévitablement le même résultat décevant. Réessayer serait inutile et masquerait la cause réelle qui est la dégradation de la performance du modèle.

### 4. Le bouton du flux 1 permet à n'importe qui de relancer le réentraînement. Quels risques voyez-vous, et quelles protections ajouteriez-vous ?
- **Risques :**
  1. **Déni de service (DoS) et surcharge de calcul :** Des clics multiples ou malveillants peuvent saturer le work-pool Prefect et monopoliser le CPU/GPU du serveur.
  2. **Coûts d'infrastructure :** Si l'entraînement utilise des instances cloud facturées à l'usage, les coûts peuvent exploser.
  3. **Concurrence d'accès aux modèles :** Risque de conflits d'écritures simultanées sur le cache DVC ou le registre MLflow.
- **Protections à ajouter :**
  1. **Authentification et contrôle d'accès (RBAC) :** Protéger l'accès au tableau de bord Node-RED par un login/mot de passe ou token JWT.
  2. **Limitation de débit (Rate Limiting / Debounce) :** Utiliser un nœud `delay` ou `rate limit` dans Node-RED pour interdire plus d'un déclenchement par heure ou par jour.
  3. **Vérification d'état (Concurrency limit) :** Empêcher le lancement si une exécution est déjà en cours dans le pool Prefect.

### 5. Expliquez l'incident de la règle « otherwise » (étape 8). Quelle leçon en tirer pour toute surveillance automatique ?
- **Explication de l'incident :** Lorsque le modèle était indisponible, le nœud HTTP retournait un message d'erreur réseau (ex: `connect ECONNREFUSED`). Ce message n'avait pas de clé `predictions[0]`. Dans une logique `switch` avec une branche par défaut (`otherwise`), toute sortie différente de 1 tombait dans le cas par défaut. Le système interprétait donc l'erreur critique de service comme une... « Transaction normale » !
- **Leçon fondamentale :** En supervision automatique, **ne jamais utiliser une branche par défaut laxiste pour désigner un état sain**. Les états sains doivent être confirmés par des assertions positives strictes et explicites (`predictions[0] === 0`). Toute situation anormale, inattendue ou absente doit obligatoirement être traitée comme un état d'erreur ou d'alerte.

### 6. Quels avantages et quels risques voyez-vous à configurer un flux dans une interface graphique plutôt que dans un fichier versionné ? L'export JSON règle-t-il tous les problèmes ?
- **Avantages de l'interface graphique :**
  - Prise en main immédiate, lisibilité visuelle des flux, accessibilité aux profils non-développeurs, prototypage ultra-rapide.
- **Risques :**
  - Manque de traçabilité des modifications intermédiaires effectuées à la volée.
  - Risque d'altération en direct sur l'environnement de production (« click-ops »).
  - Absence de revue de code avant déploiement.
- **Rôle de l'export JSON :**
  - L'export JSON permet d'archiver la configuration dans Git, assurant ainsi la sauvegarde et l'historisation.
  - Cependant, il ne règle pas tout : les `diffs` Git sur un gros JSON monolithe de nœuds graphiques (avec coordonnées spatiales x/y, identifiants aléatoires) sont très difficiles à relire lors d'une Pull Request comparé à un code Python ou un fichier YAML modulaire.

### 7. Quel événement, autre qu'une date ou un clic, pourrait déclencher le réentraînement ? Comment le détecteriez-vous ?
- **Événements déclencheurs :**
  1. **Dérive des données (Data Drift) :** La distribution statistique des transactions entrantes change (ex: hausse massive des montants due à l'inflation ou une promotion).
  2. **Dérive du concept (Concept Drift / Dégradation de performance) :** Les fraudeurs adoptent de nouvelles techniques, et le taux de faux négatifs constatés par la banque augmente.
  3. **Arrivée d'un volume seuil de nouvelles données annotées :** Réentraînement dès que 1 000 nouvelles transactions vérifiées par les analystes sont injectées.
- **Méthode de détection :**
  - En calculant périodiquement des tests statistiques (test de Kolmogorov-Smirnov, divergence de Wasserstein ou calcul du PSI - Population Stability Index via des outils comme Evidently AI ou Great Expectations). Si le PSI d'une variable dépasse 0.2, un webhook est envoyé à Prefect pour déclencher automatiquement le réentraînement.
