// Stockholm 2016, « Dernier niveau » : la vraie ville devient un jeu en gros blocs, aux règles et aux formes inventées. Un point, un bloc.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'stockholm-2016', police: 'Space Grotesk', titres: ['#ffffff', '#8ff4ff'], c: { enc: '#14104a', bord: '#19e3ff', or: '#ffe14a', creme: '#e8fbff' }, vol: 'pluie', volPorteurs: 'pluie', passage: 'damier', voile: '#2a1f8a', seuil: 'bas',
  objet: { geo: O.bloc, mat: { rough: 0.3, env: 0.8, lueur: 0.32, vernis: 0.5 }, pal: ['#19c8ff', '#ff3fa4', '#ffd62e', '#4ae08a', '#a56bff'], serre: 1.0, pas: 0.98 }, porteur: O.mosaique({ nx: 16, onde: 0.25, fond: '#14104a' }),
  air: { genre: 'poussiere', c: ['#19e3ff', '#ff3fa4'], n: 80, k: 0.9 }, faisceaux: ['#19c8ff', '#ff3fa4', '#19c8ff'], lettres: { nu: true, c: '#19c8ff', e: '#19c8ff', k: 0.5, flanc: '#ff3fa4' },
  photos: { '01': { vh: 0.52, k: 1.1 }, '02': { z: 2.7, texte: 320, derriere: '11', fond: 0.9, haut: 0.95 }, '03': { k: 1.05 }, '05': { k: 1 }, '06': { k: 1.15 }, '07': { vh: 0.52, k: 0.85, sol: { h: 2, kr: 0.7 } }, '08': { k: 1.4 }, '09': { vh: 0.66, k: 1.1, sol: { h: 2, eau: 0.6, kr: 1 } }, 10: { k: 1.2 } },
  mots: { bienvenue: 'Nouvelle partie !', passage: 'Niveau', tous: 'Dernier niveau !' },
  soir: { u: 0.5, v: 0.58 }, defile: { vx: 0.9, v: 0.44, bond: 0.55 }, invites: { us: [0.14, 0.38, 0.62, 0.86], v: 0.765, l: 1.45, z: 1.45, cy: 0.58 }, douze: { photo: '05', v: 0.46, sombre: 0.5 },
  stop: { photo: '06', genre: 'lames', c: '#4a3fd8', k: 0.35 }, jury: { r: [0.06, 0.13, 0.94, 0.88], op: 0.55, z: 1.06 }, public: { photo: '09', forme: 'mur', v: 0.28, bas: 0.775 }, rebours: { photo: '07', v: 0.45, z: [1.06, 1.9] },
  remontee: { mode: 'haut', photo: '06' }, vainqueur: { nx: 36 }, podium: { bas: 0.84 }, fond: { sens: 0.02 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
