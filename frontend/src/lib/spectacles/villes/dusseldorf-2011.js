// Düsseldorf 2011, « La machine à sons » : un studio géant de musique électronique s’allume voyant après voyant. Un point, un voyant.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'dusseldorf-2011', police: 'Space Grotesk', titres: ['#ffffff', '#ffd0d0'], c: { enc: '#1a1d22', bord: '#c8cdd4', or: '#ffcf3a', creme: '#f2f5f8' }, vol: 'eclot', volPorteurs: 'face', volLettres: 'face', passage: 'bandes', voile: '#3a3f46', seuil: 'cotes',
  objet: { geo: O.voyant, mat: { rough: 0.22, env: 0.9, lueur: 1.1, vernis: 1 }, pal: ['#ff3030', '#ffb02e', '#35e08a', '#3fa8ff'], eclat: 0.8, serre: 1.04 }, porteur: O.mosaique({ nx: 20, onde: 0.05, scintille: 0.05, fond: '#15181c' }),
  air: { genre: 'poussiere', c: ['#ffffff'], n: 60, k: 0.6 }, faisceaux: ['#ff4040', '#3fa8ff', '#ffb02e', '#35e08a'], lettres: { metal: 0.85, rough: 0.3, k: 0.55, flanc: '#ff3030' },
  photos: { '01': { vh: 0.56, k: 1.35, sol: { h: 2, kr: 1 } }, '02': { texte: 250, z: 1.18, derriere: '11', fond: 0.7 }, '03': { k: 1.4 }, '04': { k: 1.6 }, '05': { vh: 0.64, k: 1.35, sol: { h: 2, kr: 1 } }, '06': { k: 1.25 }, '07': { k: 1.5 }, '08': { k: 1.2 }, '09': { k: 1 }, 10: { k: 1.5 } },
  mots: { bienvenue: 'Bienvenue au studio', passage: 'Piste', tous: 'Le son à fond !' },
  soir: { v: 0.58 }, defile: { vx: 0.55, v: 0.45 }, invites: { us: [0.17, 0.39, 0.61, 0.83], v: 0.72, l: 1.45, z: 1.45, cy: 0.56 }, douze: { photo: '07', sombre: 0.55 },
  stop: { photo: '06', genre: 'herse', k: 0.06 }, jury: { r: [0.165, 0.185, 0.855, 0.775], op: 0.2, z: 1.18, cy: 0.48, c: '#050608' }, public: { photo: '06', forme: 'mur', v: 0.28, bas: 0.87 }, rebours: { photo: '09', v: 0.52, u: 0.5, sombre: 0.9, z: [1.05, 2] },
  remontee: { mode: 'loin', photo: '01', axe: [0.5, 0.55], v: 0.55 }, podium: { bas: 0.84 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
