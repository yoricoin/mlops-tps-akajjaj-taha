# TP 11 - Bilan
Parcours mobile : React Native (`app_mobile/`) et Flutter (`app_fraude/`)
Appareil : navigateur (ports 8081 / 8082) et tests sans ecran (`essai.mjs`, `bin/essai.dart`)
Adresse IP locale relevee (etape 3) : `192.168.223.1` (`GET http://192.168.223.1:8000/health` -> `200 OK`)

## Contrat (etape 3)
Codes HTTP : `200` (OK), `401` (cle d'API absente ou invalide), `422` (validation Pydantic echouee), `429` (limite de debit depassee, 60 req/min).

| Champ envoye | Type  | Bornes               | | Champ renvoye  | Type  |
|--------------|-------|----------------------|-|----------------|-------|
| `montant`    | float | `0 < x <= 1_000_000` | | `fraude`       | bool  |
| `anciennete` | int   | `0 <= x <= 600`      | | `probabilite`  | float |
| `freq_24h`   | int   | `0 <= x <= 500`      | | `version_modele` | str |
| `nuit`       | int   | `0 <= x <= 1`        | | `id_requete`   | str   |

## Flask et Django (etapes 4 a 9)
| Test         | Flask v1                                     | Flask v2                           | Django                                                          |
|--------------|----------------------------------------------|------------------------------------|-----------------------------------------------------------------|
| Mme Benali   | Fraude probable : probabilite `0.6738`       | Fraude probable : `0.6738`         | Fraude probable : `0,6738` - modele `1.0.0`, ref `b81f821d`     |
| montant = -5 | Transaction normale : `0.0011` (absurde !)   | `Valeur hors bornes : montant`     | Refuse par le formulaire (0 appel API, absent de SQLite)        |
| API arretee  | (sans objet : modele charge dans Flask)      | (sans objet)                       | `Service de prediction indisponible, reessayez plus tard.`      |

Autres dossiers verifies dans Django (enregistres dans SQLite `Verification`) :
- `(250, 84, 1, jour)` -> `Transaction normale : probabilite 0,0 - modele 1.0.0, reference ef669491`
- `(12000, 2, 15, nuit)` -> `Fraude probable : probabilite 1,0 - modele 1.0.0, reference 590e8071`

## Plan de tests (etape 17)
| # | Test                  | Message attendu                          | Obtenu                                                           | Statut |
|---|-----------------------|------------------------------------------|------------------------------------------------------------------|--------|
| 1 | Mme Benali            | verdict, proba, version, reference       | RN: `fraude=true proba=0.6738 ref=e15cc654` / Flut: `ref=f670465d` | OK     |
| 2 | montant = -5          | Donnees saisies invalides.               | `Donnees saisies invalides.` (422, ~5-10 ms)                     | OK     |
| 3 | mauvaise cle          | Application non autorisee.               | `Application non autorisee.` (401, ~3-5 ms)                      | OK     |
| 4 | API / conteneur arrete| Pas de connexion / Service indisponible  | Mobile: `Pas de connexion au service.` / Django: `Service...`    | OK     |
| 5 | API muette (8998)     | Le service ne repond pas, reessayez.     | `Le service ne repond pas, reessayez.` (~3020 ms sur test 3 s)   | OK     |
| 6 | sans CORS (web)       | Pas de connexion au service.             | Conteneur `sans-cors`: `ORIGINES=AUCUNE`, 8081/8082/9999 -> `400 REFUSEE` | OK |
| 7 | Django, montant -5    | refuse, aucune ligne dans le journal     | Refuse par `TransactionForm`, aucune entree en base              | OK     |
| 8 | mode avion (tel.)     | Pas de connexion au service.             | (test sur telephone reel avec Expo Go / APK)                     | Optionnel |

## Trace (etape 16 - conteneur Docker `fraude-tp11`)
- Image construite : `fraude-api:tp11` (`691 MB`), conteneur actif `fraude-tp11` (`0.0.0.0:8000->8000/tcp`)
- Reference application mobile : `39a9ab0a` -> `2026-12-02 17:44:25,273 INFO prediction id=39a9ab0a version=1.0.0 proba=0.6738 duree_ms=14.6`
- Reference Django             : `7360328c` -> `2026-12-02 17:44:26,493 INFO prediction id=7360328c version=1.0.0 proba=0.6738 duree_ms=14.8`
- Test `docker stop fraude-tp11` : Mobile affiche `Pas de connexion au service.`
- Test conteneur `sans-cors`     : `INFO origines web autorisees (CORS) : AUCUNE`, pre-verification `OPTIONS /v1/predict` -> `400 Bad Request`
