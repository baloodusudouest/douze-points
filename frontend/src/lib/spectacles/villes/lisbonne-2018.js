// Lisbonne 2018, « La fête de la sardine » : un vieux quartier en pente, des draps aux balcons, des sardines partout. Un point, une sardine.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'lisbonne-2018', police: 'Fredoka', titres: ['#ffffff', '#ffe37a'], c: { enc: '#17308a', bord: '#ffd23f', or: '#ffd23f', creme: '#fff6dc' }, vol: 'jet', volPorteurs: 'eclot', passage: 'damier', voile: '#1c3f9e', seuil: 'cotes',
  objet: { h: 0.42, geo: O.sardine, mat: { metal: 0.55, rough: 0.28, env: 1.9, lueur: 0.3 }, pal: ['#b8d4ea', '#7fb0d8', '#ffd23f', '#ff6f8a', '#5fd0c0'], serre: 1.16, pas: 1.06 }, porteur: O.toile({ corde: '#3a2a18', am: 1.1 }),
  air: { genre: 'petales', c: ['#ff5f8a', '#ffd23f', '#4fc0e0', '#7ad07a'], n: 90, k: 1 }, faisceaux: ['#ffd27a', '#ff8ab0'], lettres: { k: 0.4, flanc: '#17308a' },
  photos: { '01': { vh: 0.55, k: 1 }, '02': { texte: 330, leve: 0.1, haut: 0.8 }, '03': { vh: 0.55, sol: { h: 2.4, kr: 0.9 } }, '05': { k: 1 }, '07': { vh: 0.56, k: 1.1 }, '09': { k: 1.05 }, 10: { vh: 0.55, k: 1.25, sol: { h: 2.2, eau: 0.5, kr: 0.9 } } },
  mots: { bienvenue: 'Bienvenue à la fête', passage: 'Balcon', tous: 'Les sardines sont prêtes !' },
  soir: { v: 0.56 }, defile: { vx: 0.5, v: 0.46, bond: 0.12 }, invites: { us: [0.22, 0.5, 0.78], v: 0.755, l: 1.7, z: 1.45, cy: 0.58 }, douze: { photo: '09', v: 0.5, l: 0.9, sombre: 0.7 },
  stop: { photo: '06', genre: 'lames', k: 0.1, c: '#5f83d8' }, jury: { r: [0.06, 0.115, 0.94, 0.89], op: 0.82, z: 1.05 }, public: { photo: '07', forme: 'mur', v: 0.27, bas: 0.87 }, rebours: { photo: '06', sombre: 0.5, z: [1.08, 1.4] },
  remontee: { mode: 'haut', photo: '05', de: 0.6, a: 0.38 }, vainqueur: { nx: 32 }, podium: { bas: 0.84 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
