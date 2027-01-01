// Vienne 2026, « Le grand bal » : une salle blanc et or, des cadres dorés qui valsent. Un point, un cristal du lustre.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'vienne-2026', police: 'Bodoni Moda', titres: ['#fffdf6', '#ffdf9e'], c: { enc: '#4a0f1e', bord: '#eec46a', or: '#ffd98a', creme: '#fff2da' }, vol: 'spirale', volPorteurs: 'spirale', passage: 'eventail', voile: '#5a1222', seuil: 'cotes',
  objet: { geo: O.cristal, mat: { metal: 0.25, rough: 0.05, env: 2, lueur: 0.1, facettes: true, vernis: 1 }, pal: ['#ffffff', '#fff0cf', '#e6efff', '#ffe0ea'], tourne: 0.9 }, porteur: O.cadreOr(),
  air: { genre: 'poussiere', c: ['#ffe9bd', '#ffffff'], n: 90, k: 1 }, faisceaux: ['#ffe2b0', '#ffd0dc', '#ffe2b0'], lettres: { metal: 0.7, rough: 0.25, k: 0.45, flanc: '#8a5a1c' }, lumiere: { h: 0.8, h1: '#7a4a24' },
  photos: { '01': { vh: 0.52, k: 0.8, sol: { h: 2.6, kr: 0.8 } }, '02': { texte: 330, fond: 0.5, leve: 0.26 }, '03': { k: 0.8 }, '05': { k: 0.62 }, '06': { k: 0.72 }, '07': { k: 0.75 }, '09': { vh: 0.72 }, 10: { vh: 0.50, k: 1.25, sol: { h: 2.6, kr: 0.9 } } },
  mots: { bienvenue: 'Bienvenue au bal', passage: 'Danse', tous: 'Tout le monde en piste !' },
  soir: { v: 0.50 }, defile: { mode: 'loin', photo: '01', axe: [0.5, 0.5], v: 0.50 }, invites: { us: [0.27, 0.5, 0.73], v: 0.775, l: 1.75, z: 1.45, cy: 0.58 }, douze: { photo: '05', sombre: 0.5 },
  stop: { photo: '07', genre: 'portes', k: 0.1, c: '#a8203a' }, jury: { r: [0.095, 0.20, 0.905, 0.735], op: 0.35, z: 1.12, cy: 0.47, c: '#1a1410' }, public: { photo: '09', forme: 'couronne', v: 0.47, l: 4.6 }, rebours: { photo: '06', u: 0.495, v: 0.49, sombre: 0.38, c: '#ffd27a', l: 0.86, z: [1.08, 1.5] },
  remontee: { mode: 'haut', photo: '07', de: 0.58, a: 0.42 }, podium: { bas: 0.84 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
