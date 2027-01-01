// Malmö 2013, « La traversée » : un pont se construit au-dessus de la mer, pièce après pièce. Un point, un segment.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'malmo-2013', police: 'Red Hat Display', titres: ['#ffffff', '#cfe9ff'], c: { enc: '#16324a', bord: '#cfd8e2', or: '#ffbe7a', creme: '#eef7ff' }, vol: 'monte', volPorteurs: 'pluie', passage: 'volets', voile: '#39566e', seuil: 'bas',
  objet: { h: 0.46, geo: O.segment, mat: { metal: 0.85, rough: 0.25, env: 1.7, lueur: 0.22 }, pal: ['#e6edf5', '#a9c6de', '#ffbe7a'], serre: 1.06, pas: 1.0 }, porteur: O.dalle({ cables: '#dfe6ee', e: 0.09, grain: 0.8 }),
  air: { genre: 'poussiere', c: ['#dff0ff'], n: 50, k: 0.6 }, oiseaux: '#eef4fb', faisceaux: ['#9fd6ff', '#ffc890'], lettres: { k: 0.3, flanc: '#54687a' },
  photos: { '01': { vh: 0.56, k: 1.2, sol: { h: 2.4, eau: 1, kr: 0.9 } }, '02': { texte: 250, z: 1.3, derriere: '11', fond: 0.9 }, '03': { vh: 0.69, k: 1.05, sol: { h: 2.4, eau: 1, kr: 0.9 } }, '04': { k: 1.15 }, '05': { k: 1.25 }, '06': { k: 1.3 }, '07': { vh: 0.50, k: 1.2 }, '08': { k: 0.8 }, '09': { vh: 0.5, k: 1.3 }, 10: { vh: 0.70, k: 1.3, sol: { h: 2.4, eau: 1, kr: 1 } } },
  mots: { bienvenue: 'Bienvenue à bord du pont', passage: 'Travée', tous: 'On traverse !' },
  soir: { v: 0.54, sombre: 0.8 }, defile: { mode: 'rangee', photo: '03', v: 0.47 }, invites: { us: [0.2, 0.5, 0.8], v: 0.74, l: 1.7, z: 1.45, cy: 0.58 }, douze: { photo: '10', v: 0.44, sombre: 0.8 },
  stop: { photo: '06', genre: 'onde', c: '#2c5a78' }, jury: { r: [0.05, 0.13, 0.95, 0.88], op: 0.76, z: 1.06 }, public: { photo: '09', forme: 'mur', v: 0.27, bas: 0.86 }, rebours: { photo: '07', v: 0.44 },
  remontee: { mode: 'haut', photo: '05', de: 0.6, a: 0.4 }, vainqueur: { nx: 32 }, podium: { bas: 0.80 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
