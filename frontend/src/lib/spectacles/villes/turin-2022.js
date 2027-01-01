// Turin 2022, « Le film muet » : tout est en noir et blanc, la couleur n’arrive qu’avec le vainqueur. Un point, un photogramme.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'turin-2022', police: 'Federo', titres: ['#ffffff', '#d8d2c4'], c: { enc: '#15130f', bord: '#e9e2d0', or: '#fff3cf', creme: '#f4efe2' }, vol: 'vent', passage: 'iris', voile: '#050505', seuil: 'cotes', dy: 0.02,
  objet: { geo: O.photogramme, mat: { rough: 0.3, env: 0.9, lueur: 0.4, double: true }, pal: ['#f4efe2', '#b9b3a4', '#ffffff', '#8d887c'], serre: 1.12 }, porteur: O.pellicule(),
  air: { genre: 'poussiere', c: ['#ffffff'], n: 120, k: 0.8 }, faisceaux: ['#fff6e0', '#fff6e0'], lettres: { c: '#ffffff', e: '#ffffff', k: 0.35, flanc: '#2a2722' }, lumiere: { h0: '#ffffff', h1: '#3a3732', dir: [['#ffffff', 1.7, -5, 8, 10]] },
  photos: { '01': { vh: 0.68, k: 1.05, sol: { h: 2, kr: 0.8 } }, '02': { texte: 320 }, '05': { k: 1 }, '07': { vh: 0.55, k: 0.55 }, 10: { k: 1 } },
  mots: { bienvenue: 'Entrez, le film commence', passage: 'Bobine', tous: 'Moteur… Action !' },
  soir: { v: 0.58 }, defile: { vx: 0.45, v: 0.47 }, invites: { us: [0.14, 0.38, 0.62, 0.86], v: 0.755, l: 1.35, z: 1.45, cy: 0.6 }, douze: { photo: '07', v: 0.45, sombre: 0.42 },
  stop: { photo: '06', genre: 'herse', c: '#9a948a', k: 0.12 }, jury: { r: [0.135, 0.17, 0.865, 0.825], op: 0.3, z: 1.1, c: '#050505' }, public: { photo: '07', forme: 'mur', v: 0.30, bas: 0.84 }, rebours: { photo: '09', v: 0.49, l: 0.8, sombre: 0.85, c: '#1b1916', z: [1.1, 1.7] },
  remontee: { mode: 'loin', photo: '01', axe: [0.5, 0.72], v: 0.56, cy: 0.56 }, podium: { bas: 0.82 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
