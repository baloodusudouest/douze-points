// Paris, « Le cabaret » : rideau rouge, escalier lumineux, plumes. Un point, une plume.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'paris-cabaret', police: 'Federo', titres: ['#fffdf6', '#ffd79a'], c: { enc: '#4a0a14', bord: '#f0b94a', or: '#ffd27a', creme: '#fff0dc' }, vol: 'vent', volPorteurs: 'eclot', passage: 'rideau', voile: '#a01020', seuil: 'cotes', dy: 0.02, assise: 0.34,
  objet: { geo: O.plume, mat: { rough: 0.6, env: 0.7, lueur: 0.4, double: true }, pal: ['#ffffff', '#ff5a7a', '#ffd27a', '#ff2f4a', '#ffd0dc'], serre: 1.7, pas: 1.35, tourne: 0 }, porteur: O.rosace(),
  air: { genre: 'petales', c: ['#ffffff', '#ffd27a', '#ff8aa0'], n: 60, k: 1 }, faisceaux: ['#ffd9a0', '#ff6a80', '#ffd9a0', '#ff6a80'], lettres: { nu: true, c: '#ffc24a', e: '#ff9a2a', k: 0.6, flanc: '#7a0c18', metal: 0.5 }, lumiere: { h0: '#ffe0c0', h1: '#5a1014' },
  photos: { '01': { k: 1 }, '02': { texte: 250, z: 1.25, derriere: '11', fond: 0.7 }, '03': { k: 0.95 }, '05': { k: 0.85 }, '06': { k: 1 }, '07': { k: 1.15 }, '09': { k: 1 }, 10: { k: 1 } },
  mots: { bienvenue: 'Bienvenue au cabaret', passage: 'Numéro', tous: 'En scène !' },
  soir: { photo: '09', v: 0.66, cy0: 0.46, sombre: 0.6 }, defile: { mode: 'rangee', photo: '03', v: 0.47, vol: 'eclot' }, invites: { us: [0.27, 0.5, 0.73], v: 0.74, l: 1.7, z: 1.45, avant: 0.625, fixe: true, cy: 0.56 }, douze: { photo: '05', v: 0.46, sombre: 0.5 },
  stop: { photo: '01', genre: 'herse', k: 0.25 }, jury: { r: [0.125, 0.20, 0.875, 0.725], op: 0.2, z: 1.12, cy: 0.48, c: '#0c0506' }, public: { photo: '06', forme: 'couronne', v: 0.47, l: 4.6 }, rebours: { photo: '07', v: 0.45 },
  remontee: { mode: 'haut', photo: '05', de: 0.62, a: 0.40 }, podium: { bas: 0.80 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
