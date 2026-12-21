// Essai de la couche service sans ecran : les memes appels que l'application Flutter.
import 'dart:io';

import 'package:app_fraude/service_fraude.dart';

const benali = {'montant': 1800, 'anciennete': 30, 'freq_24h': 4, 'nuit': 1};

Future<void> essayer(String cas, ServiceFraude service, Map<String, num> t) async {
  final chrono = Stopwatch()..start();
  try {
    final p = await service.predire(t);
    print('$cas -> fraude=${p.fraude} probabilite=${p.probabilite} '
        'version=${p.versionModele} ref=${p.idRequete}');
  } on ErreurService catch (e) {
    print('$cas -> message affiche : "$e"');
  }
  print('                     (${chrono.elapsedMilliseconds} ms)');
}

Future<void> main() async {
  const url = 'http://localhost:8000', cle = 'cle-app-mobile-tp11';
  await essayer('1. dossier Benali  ', ServiceFraude(url, cle), benali);
  await essayer('2. montant = -5    ', ServiceFraude(url, cle), {...benali, 'montant': -5});
  await essayer('3. mauvaise cle    ', ServiceFraude(url, 'cle-perdue'), benali);
  await essayer('4. API arretee     ', ServiceFraude('http://localhost:8999', cle), benali);
  await essayer('5. API muette (3 s)',
      ServiceFraude('http://localhost:8998', cle, delai: const Duration(seconds: 3)), benali);
  exit(0); // ne pas attendre la connexion restee ouverte vers le serveur muet
}
