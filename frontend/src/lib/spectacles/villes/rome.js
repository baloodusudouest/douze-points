// Rome, « La fontaine aux vœux » : on lance des pièces, l’eau répond. Un point, une pièce lancée.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'rome', nuit: '01', jour: '11', police: 'Cinzel', titres: ['#fffdf2', '#ffd88a'], c: { enc: '#5a2410', bord: '#f0d9a8', or: '#ffd36a', creme: '#fff4de' }, vol: 'jet', passage: 'vague', voile: '#2a8fa4', seuil: 'bas',
  objet: { geo: O.piece, mat: { metal: 1, rough: 0.22, env: 1.8, lueur: 0.28 }, pal: ['#ffd05a', '#f2b23a', '#ffe08a'], tourne: 1.6, serre: 1.04 }, porteur: O.medaillon({ tourne: 0.35 }),
  air: { genre: 'poussiere', c: ['#ffe2a0', '#cfefff'], n: 80, k: 1 }, oiseaux: '#f0e6d8', faisceaux: ['#ffd9a0', '#8fe0f0', '#ffd9a0'], lettres: { k: 0.35, flanc: '#a8742c' },
  photos: { '01': { vh: 0.62, k: 1.05 }, '02': { texte: 320 }, '03': { k: 1 }, '05': { k: 0.9 }, '06': { vh: 0.58, k: 1.1 }, '07': { k: 1.05 }, '08': { k: 0.85 }, '09': { k: 1.1 }, 10: { k: 1 } },
  mots: { bienvenue: 'Bienvenue à Rome', passage: 'Pièce', tous: 'Faites un vœu !' },
  soir: { v: 0.58 }, defile: { vx: 0.45, v: 0.46, bond: 0.25 }, invites: { us: [0.23, 0.5, 0.77], v: 0.635, l: 1.6, z: 1.35, avant: 0.565, cy: 0.50 }, douze: { photo: '05', sombre: 0.7, l: 0.9 },
  stop: { photo: '07', genre: 'onde', c: '#2fa0b4' }, jury: { r: [0.06, 0.13, 0.94, 0.885], op: 0.76, z: 1.06 }, public: { photo: '09', forme: 'tas', v: 0.30, bas: 0.86 }, rebours: { photo: '05', l: 0.82, sombre: 0.6, z: [1.08, 1.6] },
  remontee: { mode: 'loin', photo: '06', axe: [0.5, 0.57], v: 0.56 }, podium: { bas: 0.84 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
