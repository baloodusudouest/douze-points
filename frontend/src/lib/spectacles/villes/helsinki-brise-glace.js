// Helsinki, « Le brise-glace » : une mer gelée, un navire qui avance. Un point, un bloc de glace.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'helsinki-brise-glace', police: 'Figtree', titres: ['#ffffff', '#bdeaff'], c: { enc: '#0d3550', bord: '#dff6ff', or: '#ffd27a', creme: '#eefaff' }, vol: 'monte', passage: 'diagonale', voile: '#5fb4d0', seuil: 'bas',
  objet: { geo: O.glacon, mat: { rough: 0.12, env: 1.9, lueur: 0.3, vernis: 1, facettes: true }, pal: ['#bfeaff', '#8fd4f0', '#e6f8ff', '#6fc0e6'], serre: 1.0, pas: 0.98 }, porteur: O.dalle({ e: 0.18, r: 0.03, grain: 0.9, vernis: 1, rough: 0.12, lueur: 0.34, bord: { rough: 0.1, vernis: 1 } }),
  air: { genre: 'neige', c: ['#ffffff'], n: 130, k: 1 }, faisceaux: ['#8fdcff', '#ffffff', '#ffd9a0'], lettres: { k: 0.4, flanc: '#2f88b0', vernis: 1, rough: 0.15 },
  photos: { '01': { vh: 0.46, k: 1.15 }, '02': { texte: 320, derriere: '03', fond: 0.9 }, '03': { k: 1.1 }, '05': { k: 0.8 }, '06': { k: 1 }, '07': { vh: 0.44, k: 1.25 }, '08': { k: 0.9 }, '09': { k: 1.1 }, 10: { k: 1.3 } },
  mots: { bienvenue: 'Bienvenue à bord', passage: 'Glaçon', tous: 'En avant, toutes !' },
  soir: { v: 0.56 }, defile: { vx: 0.5, v: 0.50 }, invites: { us: [0.22, 0.5, 0.78], v: 0.82, l: 1.75, z: 1.45, avant: 0.765, cy: 0.58 }, douze: { photo: '05', sombre: 0.55 },
  stop: { photo: '05', genre: 'portes', k: 0.25 }, jury: { r: [0.095, 0.145, 0.905, 0.90], op: 0.66, z: 1.07, cy: 0.52 }, public: { photo: '09', forme: 'mur', v: 0.27, bas: 0.87 }, rebours: { photo: '07', v: 0.45 },
  remontee: { mode: 'loin', photo: '07', axe: [0.5, 0.45], v: 0.56 }, podium: { bas: 0.83 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
