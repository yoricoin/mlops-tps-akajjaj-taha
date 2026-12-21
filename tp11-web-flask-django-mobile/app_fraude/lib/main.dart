import 'dart:math';
import 'package:flutter/material.dart';

import 'config.dart';
import 'service_fraude.dart';

void main() => runApp(const MaterialApp(home: EcranVerification()));

class EcranVerification extends StatefulWidget {
  const EcranVerification({super.key});
  @override
  State<EcranVerification> createState() => _EtatEcran();
}

class _EtatEcran extends State<EcranVerification> {
  final service = ServiceFraude(urlApi, cleApi); // adresse et cle : lib/config.dart
  final _rng = Random();
  final montant = TextEditingController(text: '1800');
  final anciennete = TextEditingController(text: '30');
  final freq24h = TextEditingController(text: '4');
  bool nuit = true;
  bool enCours = false; // etat 2 : chargement
  Prediction? resultat; // etat 3 : resultat
  String? erreur;       // etat 4 : erreur

  void simuler() {
    final risque = _rng.nextBool();
    setState(() {
      montant.text = (risque ? 1500 + _rng.nextInt(15000) : 50 + _rng.nextInt(800)).toString();
      anciennete.text = (risque ? 1 + _rng.nextInt(24) : 24 + _rng.nextInt(120)).toString();
      freq24h.text = (risque ? 4 + _rng.nextInt(15) : _rng.nextInt(3)).toString();
      nuit = risque ? true : _rng.nextDouble() < 0.2;
      resultat = null;
      erreur = null;
    });
  }

  Future<void> verifier() async {
    setState(() {
      enCours = true;
      resultat = null;
      erreur = null;
    });
    try {
      // saisie non numerique -> -1 -> refusee par l'API (422)
      final p = await service.predire({
        'montant': num.tryParse(montant.text) ?? -1,
        'anciennete': int.tryParse(anciennete.text) ?? -1,
        'freq_24h': int.tryParse(freq24h.text) ?? -1,
        'nuit': nuit ? 1 : 0,
      });
      setState(() => resultat = p);
    } on ErreurService catch (e) {
      setState(() => erreur = e.message);
    } finally {
      if (mounted) setState(() => enCours = false);
    }
  }

  Widget champ(String libelle, TextEditingController c) => TextField(
        controller: c,
        keyboardType: TextInputType.number,
        decoration: InputDecoration(labelText: libelle),
      );

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
          backgroundColor: const Color(0xFF1B2A5B),
          foregroundColor: Colors.white,
          title: const Row(
            children: [
              Text('Controle de fraude', style: TextStyle(fontWeight: FontWeight.bold)),
              SizedBox(width: 10),
              Text('application mobile Flutter',
                  style: TextStyle(fontSize: 14, color: Color(0xFF7FE3CD))),
            ],
          ),
        ),
        body: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            champ('Montant (MAD)', montant),
            champ('Anciennete du compte (mois)', anciennete),
            champ('Operations sur 24 h', freq24h),
            SwitchListTile(
              title: const Text('Operation de nuit'),
              value: nuit,
              onChanged: (v) => setState(() => nuit = v),
            ),
            Row(
              children: [
                Expanded(
                  child: FilledButton(
                    style: FilledButton.styleFrom(backgroundColor: const Color(0xFF00B396)),
                    onPressed: enCours ? null : verifier, // bouton bloque pendant l'appel
                    child: enCours
                        ? const CircularProgressIndicator(color: Colors.white)
                        : const Text('Verifier'),
                  ),
                ),
                const SizedBox(width: 10),
                FilledButton(
                  style: FilledButton.styleFrom(backgroundColor: const Color(0xFF1B2A5B)),
                  onPressed: enCours ? null : simuler,
                  child: const Text('Simuler'),
                ),
              ],
            ),
            const SizedBox(height: 16),
            if (resultat != null)
              Text(
                '${resultat!.fraude ? 'Fraude probable' : 'Transaction normale'} : '
                'probabilite ${resultat!.probabilite}\n'
                'modele ${resultat!.versionModele} - ref. ${resultat!.idRequete}',
              ),
            if (erreur != null)
              Text(erreur!, style: const TextStyle(color: Colors.red)),
          ],
        ),
      );
}
