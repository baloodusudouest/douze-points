// Athènes, « Le théâtre sous les étoiles » : des gradins au-dessus de la mer, des constellations pour drapeaux. Un point, une étoile.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'athenes-theatre', nuit: '01', jour: '11', police: 'Cinzel', titres: ['#ffffff', '#dfe8ff'], c: { enc: '#12245a', bord: '#f2ead8', or: '#ffe08a', creme: '#f6f9ff' }, vol: 'spirale', volPorteurs: 'eclot', passage: 'brume', voile: '#0a1640', seuil: 'bas',
  objet: { geo: O.etoile, mat: { rough: 0.3, metal: 0.2, env: 1.2, lueur: 0.85 }, pal: ['#fff6d8', '#ffe08a', '#cfe0ff'], eclat: 0.9, serre: 1.3, pas: 1.15, tourne: 0 }, porteur: O.mosaique({ nx: 18, onde: 0.35, scintille: 0.14, fond: '#0c1a44' }),
  air: { genre: 'poussiere', c: ['#ffffff', '#ffe9b0'], n: 130, k: 1.3 }, faisceaux: ['#cfe0ff', '#ffe2b0'], lettres: { k: 0.4, flanc: '#b9a98a' },
  photos: { '01': { k: 1 }, '02': { texte: 320 }, '03': { k: 1.15 }, '05': { vh: 0.79, k: 1.5 }, '06': { k: 0.75 }, '07': { vh: 0.62, k: 1.1 }, '08': { k: 0.95 }, '09': { k: 1.05 }, 10: { k: 1.4 } },
  mots: { bienvenue: 'Bienvenue au théâtre', passage: 'Constellation', tous: 'Levez les yeux !' },
  soir: { v: 0.52 }, defile: { vx: 0.45, v: 0.44 }, invites: { us: [0.18, 0.5, 0.82], v: 0.60, l: 1.45, z: 1.45, cy: 0.5 }, douze: { photo: '05', v: 0.44 },
  stop: { photo: '06', genre: 'portes', k: 0.06, c: '#8a90b4' }, jury: { r: [0.135, 0.40, 0.865, 0.90], op: 0.80, z: 1.3, cy: 0.63 }, public: { photo: '09', forme: 'mur', v: 0.28, bas: 0.86 }, rebours: { photo: '06', u: 0.5, v: 0.42, l: 0.78, sombre: 0.55, cy: 0.47, z: [1.08, 1.5] },
  remontee: { mode: 'haut', photo: '05', de: 0.62, a: 0.4 }, vainqueur: { nx: 40 }, podium: { bas: 0.84 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
