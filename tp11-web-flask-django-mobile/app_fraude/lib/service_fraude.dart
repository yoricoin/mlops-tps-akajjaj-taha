import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

/// Resultat type : l'ecran ne manipule jamais du JSON brut.
class Prediction {
  final bool fraude;
  final double probabilite;
  final String versionModele;
  final String idRequete;

  Prediction.depuisJson(Map<String, dynamic> j)
      : fraude = j['fraude'],
        probabilite = (j['probabilite'] as num).toDouble(),
        versionModele = j['version_modele'],
        idRequete = j['id_requete'];
}

/// Erreur dont le message peut etre montre tel quel a l'utilisateur.
class ErreurService implements Exception {
  final String message;
  ErreurService(this.message);
  @override
  String toString() => message;
}

/// Toute la communication avec l'API est ici, et nulle part ailleurs.
class ServiceFraude {
  final String urlBase;
  final String cle;
  final Duration delai;
  ServiceFraude(
    this.urlBase,
    this.cle, {
    this.delai = const Duration(seconds: 8),
  });

  Future<Prediction> predire(Map<String, num> transaction) async {
    final http.Response r;
    try {
      r = await http
          .post(
            Uri.parse('$urlBase/v1/predict'),
            headers: {'Content-Type': 'application/json', 'X-API-Key': cle},
            body: jsonEncode(transaction),
          )
          .timeout(delai); // sans delai, l'ecran attend sans fin
    } on TimeoutException {
      throw ErreurService('Le service ne repond pas, reessayez.');
    } on http.ClientException {
      throw ErreurService('Pas de connexion au service.');
    }
    switch (r.statusCode) {
      case 200:
        return Prediction.depuisJson(jsonDecode(r.body));
      case 401:
        throw ErreurService('Application non autorisee.');
      case 422:
        throw ErreurService('Donnees saisies invalides.');
      case 429:
        throw ErreurService('Trop de demandes, patientez une minute.');
      default:
        throw ErreurService('Erreur du service (${r.statusCode}).');
    }
  }
}
