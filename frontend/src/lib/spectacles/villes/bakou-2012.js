// Bakou 2012, « La cité des flammes » : remparts dorés, du feu partout. Un point, une braise.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'bakou-2012', police: 'Cinzel', titres: ['#fffbe0', '#ffb03a'], c: { enc: '#3a0f0a', bord: '#ffb347', or: '#ffc94a', creme: '#fff0d0' }, vol: 'monte', passage: 'brume', voile: '#d8430e', seuil: 'haut',
  objet: { geo: O.braise, mat: { rough: 0.7, env: 0.2, lueur: 1.3, facettes: true }, pal: ['#ff7a1a', '#ffb02e', '#ff4a12', '#ffd35a'], eclat: 0.8, serre: 1.05, pas: 0.95 }, porteur: O.toile({ cote: 1, am: 1.5, bois: '#8a5a24', metal: 0.6, plus: (q, l, h) => { for (const k of [0, 1]) { const e = O.feu(l * (0.5 - k * 0.16)); e.position.set(-l * 0.51, h * 0.62, 0.02 * k); q.add(e) } } }),
  air: { genre: 'braises', c: ['#ff8a2a', '#ffc94a', '#ff5a1a'], n: 150, k: 1.6 }, faisceaux: ['#ff7a1a', '#ffb02e', '#ff7a1a'], lettres: { c: '#ffb860', e: '#ff5a12', k: 0.85, flanc: '#5a1c08' }, lumiere: { h0: '#ffd0a0', h1: '#5a2410', dir: [['#ffc890', 1.8, -5, 6, 10]] },
  photos: { '01': { vh: 0.52, k: 1 }, '02': { texte: 330 }, '03': { k: 1.05 }, '05': { k: 0.9 }, '06': { vh: 0.58, sol: { h: 2, kr: 0.9 } }, '07': { k: 1.3 }, '08': { k: 0.85 }, '09': { k: 0.7 }, 10: { vh: 0.72, k: 1.25, sol: { h: 2.2, eau: 0.7, kr: 1 } } },
  mots: { bienvenue: 'Bienvenue à Bakou', passage: 'Flamme', tous: 'Allumez les feux !' },
  soir: { v: 0.58 }, defile: { vx: 0.45, v: 0.44 }, invites: { us: [0.17, 0.5, 0.83], v: 0.745, l: 1.6, z: 1.45, cy: 0.56 }, douze: { photo: '07', v: 0.44, sombre: 0.8 },
  stop: { photo: '06', genre: 'rafale', c: '#e04a10', ecume: '#ffd35a' }, jury: { r: [0.05, 0.13, 0.95, 0.88], op: 0.72, z: 1.06 }, public: { photo: '05', forme: 'couronne', v: 0.49, l: 4.2 }, rebours: { photo: '09', v: 0.45, sombre: 0.5 },
  remontee: { mode: 'loin', photo: '06', axe: [0.5, 0.58], v: 0.56 }, podium: { bas: 0.82 }, fond: { sens: 0.03 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
