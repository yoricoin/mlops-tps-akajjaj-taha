import { useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Switch, Text, TextInput, View } from 'react-native';
import { API } from './src/config';
import { predire } from './src/service';

export default function App() {
  const [champs, setChamps] = useState({ montant: '1800', anciennete: '30', freq_24h: '4' });
  const [nuit, setNuit] = useState(true);
  const [enCours, setEnCours] = useState(false); // etat 2 : chargement
  const [resultat, setResultat] = useState(null); // etat 3 : resultat
  const [erreur, setErreur] = useState(null);     // etat 4 : erreur

  function simuler() {
    const risque = Math.random() < 0.5;
    setChamps({
      montant: String(risque ? Math.floor(1500 + Math.random() * 15000) : Math.floor(50 + Math.random() * 800)),
      anciennete: String(risque ? Math.floor(1 + Math.random() * 24) : Math.floor(24 + Math.random() * 120)),
      freq_24h: String(risque ? Math.floor(4 + Math.random() * 15) : Math.floor(Math.random() * 3)),
    });
    setNuit(risque ? true : Math.random() < 0.2);
    setResultat(null);
    setErreur(null);
  }

  async function verifier() {
    setEnCours(true); setResultat(null); setErreur(null);
    try {
      setResultat(await predire(API, {
        montant: Number(champs.montant), anciennete: Number(champs.anciennete),
        freq_24h: Number(champs.freq_24h), nuit: nuit ? 1 : 0,
      }));
    } catch (e) {
      setErreur(e.message);
    } finally {
      setEnCours(false);
    }
  }

  const champ = (nom, libelle) => (
    <View key={nom}>
      <Text style={s.libelle}>{libelle}</Text>
      <TextInput style={s.saisie} keyboardType="numeric" value={champs[nom]}
        onChangeText={(v) => setChamps({ ...champs, [nom]: v })} />
    </View>
  );

  return (
    <View style={s.ecran}>
      <View style={s.entete}>
        <Text style={s.titre}>Controle de fraude</Text>
        <Text style={s.sousTitre}>application mobile React Native (Expo)</Text>
      </View>
      <View style={s.corps}>
        {champ('montant', 'Montant (MAD)')}
        {champ('anciennete', 'Anciennete du compte (mois)')}
        {champ('freq_24h', 'Operations sur 24 h')}
        <View style={s.ligne}>
          <Text style={s.libelle}>Operation de nuit</Text>
          <Switch value={nuit} onValueChange={setNuit} />
        </View>
        <View style={s.actions}>
          <Pressable style={[s.bouton, s.flex1, enCours && s.inactif]} disabled={enCours} onPress={verifier}>
            {enCours ? <ActivityIndicator color="#fff" /> : <Text style={s.texteBouton}>Verifier</Text>}
          </Pressable>
          <Pressable style={[s.bouton, s.boutonSim]} disabled={enCours} onPress={simuler}>
            <Text style={s.texteBouton}>Simuler</Text>
          </Pressable>
        </View>
        {resultat && (
          <View style={[s.carte, resultat.fraude ? s.rouge : s.vert]}>
            <Text style={s.verdict}>{resultat.fraude ? 'Fraude probable' : 'Transaction normale'}</Text>
            <Text>Probabilite : {resultat.probabilite}</Text>
            <Text style={s.petit}>modele {resultat.version_modele} - ref. {resultat.id_requete}</Text>
          </View>
        )}
        {erreur && <View style={[s.carte, s.rouge]}><Text style={s.verdict}>{erreur}</Text></View>}
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  ecran: { flex: 1, backgroundColor: '#F2F5FB' },
  entete: { backgroundColor: '#1B2A5B', paddingTop: 42, paddingBottom: 14, paddingHorizontal: 20,
    flexDirection: 'row', alignItems: 'baseline', gap: 10 },
  titre: { color: '#fff', fontSize: 20, fontWeight: 'bold' },
  sousTitre: { color: '#7FE3CD', fontSize: 14 },
  corps: { padding: 20 },
  libelle: { fontWeight: 'bold', color: '#22304F', marginTop: 12, marginBottom: 4 },
  saisie: { backgroundColor: '#fff', borderWidth: 1, borderColor: '#C9D4EC', borderRadius: 6,
    padding: 10, fontSize: 17 },
  ligne: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 },
  actions: { flexDirection: 'row', gap: 10, marginTop: 22 },
  flex1: { flex: 1 },
  bouton: { backgroundColor: '#00B396', borderRadius: 8, padding: 14, alignItems: 'center' },
  boutonSim: { backgroundColor: '#1B2A5B', paddingHorizontal: 20 },
  inactif: { backgroundColor: '#7FC9BB' },
  texteBouton: { color: '#fff', fontSize: 17, fontWeight: 'bold' },
  carte: { marginTop: 20, padding: 14, borderRadius: 8 },
  vert: { backgroundColor: '#D6F1EA' },
  rouge: { backgroundColor: '#FDF1F0' },
  verdict: { fontWeight: 'bold', fontSize: 17, marginBottom: 4, color: '#22304F' },
  petit: { color: '#6B7791', marginTop: 4, fontSize: 13 },
});
