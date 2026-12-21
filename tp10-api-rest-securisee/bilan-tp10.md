# TP 10 - Bilan

## Mesures (etapes 6 et 7)
| Mesure                          | req/s | mediane | p95 |
|---------------------------------|-------|---------|-----|
| Modele charge une seule fois    | 14.1  | 65.5 ms | 86.2 ms |
| Modele recharge a chaque appel  | 3.6   | 271.2 ms | 334.2 ms |
| 1 processus, 20 clients         | 12.2  | 1632.9 ms | 1974.4 ms |
| 2 processus, 20 clients         | 23.3  | 818.3 ms | 1458.2 ms |

## Securite (etapes 9 a 16)
| Pratique             | Attaque            | Brouillon | Version securisee |
|----------------------|--------------------|-----------|-------------------|
| 1 HTTPS              | espion             | Requete, cle 'admin' et donnees en clair | Chiffre en TLS (octets hexadecimaux), zero donnee lisible |
| 2 Cle d'API          | dictionnaire       | Cle 'admin' decouverte en 11 essais (HTTP 200) | Echec (14 essais rejetes avec HTTP 401) |
| 3 Secrets            | docker history     | Cle visible dans l'image (docker history et printenv) | Aucun secret dans l'image (cle transmise au runtime via .env) |
| 4 Validation         | entrees piegees    | Accepte montant negatif et nuit=7 ; crash 500 sur le reste | Rejette les 6 pieges avec HTTP 422 detaille sans toucher au modele |
| 5 Limite de debit    | 100 requetes       | 100/100 requetes acceptees (HTTP 200) | 60 HTTP 200 puis 40 HTTP 429 (Too Many Requests) |
| 6 Erreurs discretes  | montant = abc      | Fuite de 5420 caracteres (fichiers, lignes de code, librairies) | Bloque en HTTP 422 ; si 500, reponse courte (21 car) sans stacktrace |
| 7 Sans privileges    | touch dans models/ | Utilisateur root : creation de modele_pirate.pkl autorisee | Utilisateur app : creation refusee (Permission denied) |
| 8 Journal            | lecture des logs   | Journalise la cle et les donnees financieres en clair | Journalise uniquement metriques techniques et traces d'attaques (401, 422, 429) |

