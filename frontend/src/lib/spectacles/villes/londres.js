// Londres, « Mille parapluies » : des rues de théâtres sous la pluie. Un point, un parapluie.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'londres', nuit: '09', jour: '10', grain: '11', police: 'Bodoni Moda', titres: ['#fffdf4', '#ffdfa0'], c: { enc: '#3a0c12', bord: '#e8b85a', or: '#ffd27a', creme: '#fff3dc' }, vol: 'pluie', passage: 'eventail', voile: '#16181c', seuil: 'cotes',
  objet: { h: 0.66, geo: O.parapluie, mat: { rough: 0.25, env: 1.3, lueur: 0.2, double: true, vernis: 0.8, facettes: true }, pal: ['#e0323a', '#ffc94a', '#2f7fd0', '#3aa070', '#f2f2f2', '#d8579a'], penche: [0.5, 0, 0.12], tourne: 0.5, serre: 1.15, pas: 1.05 }, porteur: O.coupole({ n: 8, penche: 0.16, mouille: true, crosse: true }),
  air: { genre: 'pluie', c: ['#cfe2ff'], n: 170, k: 0.9 }, faisceaux: ['#ffd9a0', '#ffb0a0'], lettres: { nu: true, c: '#e0323a', e: '#e0323a', k: 0.35, flanc: '#f0c05a', vernis: 1 },
  photos: { '01': { vh: 0.60, k: 1.1, sol: { h: 2, kr: 1 } }, '02': { texte: 320 }, '03': { vh: 0.55, k: 1.05, sol: { h: 2.3, kr: 1 } }, '05': { vh: 0.86, k: 1.3 }, '06': { k: 1.2 }, '07': { vh: 0.60, k: 0.95, sol: { h: 2, kr: 0.8 } }, '08': { k: 1.2 }, '09': { k: 1.35 }, 10: { k: 1.05 } },
  mots: { bienvenue: 'Bienvenue à Londres', passage: 'Parapluie', tous: 'Ouvrez les parapluies !' },
  soir: { v: 0.56 }, defile: { vx: 0.45, v: 0.44, bond: 0.1 }, invites: { us: [0.35, 0.65], v: 0.755, l: 1.85, z: 1.5, cy: 0.58 }, douze: { photo: '06', sombre: 0.7 },
  stop: { photo: '07', genre: 'portes', c: '#9a1c22', k: 0.25 }, jury: { r: [0.05, 0.13, 0.95, 0.88], op: 0.62, z: 1.06, c: '#14090a' }, public: { photo: '05', forme: 'mur', v: 0.28, bas: 0.86 }, rebours: { photo: '07', v: 0.45 },
  remontee: { mode: 'loin', photo: '01', axe: [0.5, 0.60], v: 0.54 }, vainqueur: { nx: 36 }, podium: { bas: 0.84 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
