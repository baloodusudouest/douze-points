// Liverpool 2023, « Le grand match » : le stade entier lève des cartons. Un point, un carton de tribune.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'liverpool-2023', police: 'Rubik', titres: ['#ffffff', '#dcffe8'], c: { enc: '#0b2a1c', bord: '#ffffff', or: '#ffe14a', creme: '#f2fff6' }, vol: 'eclot', volPorteurs: 'monte', volLettres: 'pluie', passage: 'bandes', voile: '#1c7a34', seuil: 'cotes',
  objet: { geo: O.carton, mat: { rough: 0.55, env: 0.6, lueur: 0.3 }, pal: ['#ffffff', '#e5322d', '#ffffff', '#ffd62e'], serre: 1.0 }, porteur: O.mosaique({ nx: 20, onde: 0.7, fond: '#10261a' }),
  air: { genre: 'petales', c: ['#ffffff', '#e5322d', '#ffd62e'], n: 50, k: 0.9 }, faisceaux: ['#ffffff', '#dff2ff', '#ffffff', '#dff2ff'], lettres: { nu: true, c: '#ffffff', e: '#ffffff', k: 0.3, flanc: '#c41f26' },
  photos: { '01': { vh: 0.60, k: 1.1 }, '02': { texte: 330 }, '03': { vh: 0.60 }, '05': { k: 0.9 }, '07': { vh: 0.46, k: 1.1, sol: { h: 2.2, kr: 0.9 } }, '09': { vh: 0.68, sol: { h: 2.2, eau: 0.6, kr: 1 } }, 10: { k: 1.35 } },
  mots: { bienvenue: 'Bienvenue au stade', passage: 'Équipe', tous: 'Coup d’envoi !' },
  soir: { v: 0.60 }, defile: { vx: 0.9, v: 0.45, bond: 0.2 }, invites: { us: [0.17, 0.42, 0.67, 0.92], v: 0.745, l: 1.35, z: 1.5, cy: 0.6 }, douze: { photo: '05', sombre: 0.55 },
  stop: { photo: '06', genre: 'portes', c: '#ffffff', k: 0.2 }, jury: { r: [0.165, 0.255, 0.84, 0.675], op: 0.2, z: 1.38, cy: 0.465, c: '#020406' }, public: { photo: '05', forme: 'mur', v: 0.28, bas: 0.86 }, rebours: { photo: '07', v: 0.45, u: 0.5, z: [1.06, 1.9] },
  remontee: { mode: 'loin', photo: '01', axe: [0.5, 0.56], v: 0.56 }, podium: { bas: 0.83 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
