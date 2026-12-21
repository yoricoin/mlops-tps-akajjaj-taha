# Fiche modele - detection-fraude (foret du TP 3)
## Usage prevu
Signaler une transaction pour verification humaine. Le client recoit une raison et un contrefactuel.
## Usages exclus
Blocage definitif sans revue humaine (loi 09-08, art. 11). Octroi de credit.
## Donnees
transactions.csv, 5 000 lignes, 11,4 % de fraudes, version DVC du TP 4.
## Performances (test, 1 250 transactions)
F1 0.8636 - precision 0.8769 - rappel 0.8507.
## Explicabilite
SHAP (TreeExplainer) par decision ; graphiques globaux journalises dans MLflow.
Variables les plus influentes : montant, puis anciennete, nuit, freq_24h.
## Equite (groupe A/B fictif du TP)
Fausses alertes : A 1,08 % ; B 2,13 %. Variable proxy identifiee : anciennete.
## Alternatives interpretables mesurees
Logistique + log(montant) : F1 0.8593. EBM : F1 0.8538.
## Limites connues
- Risque accru de fausses alertes sur les nouveaux clients (< 24 mois d'anciennete) du groupe B (2.13 % contre 1.08 %). L'anciennete agit comme un proxy induisant une disparite d'impact.
- Instabilite des explications locales LIME sur les variables secondaires (anciennete et frequence 24h changent de signe selon les graines et la taille du voisinage).
- Sensibilite forte des transactions nocturnes : le passage a nuit = 1 augmente significativement le risque de blocage pour les montants moyens.
- Absence d'informations contextuelles etudiees (geolocalisation, type de terminal, adresses IP).
- Obligation de revue humaine : la decision automatique ne peut constituer un refus definitif conforme a la loi 09-08 (art. 11).
## Revue
Auteurs : Taha Akajjaj - revue prevue dans 6 mois.

