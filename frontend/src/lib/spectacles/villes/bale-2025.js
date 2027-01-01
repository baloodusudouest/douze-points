// Bâle 2025, « Quatre heures du matin » : la ville s’éteint, les lanternes de papier marchent. Un point, un papier de lanterne.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'bale-2025', police: 'Permanent Marker', titres: ['#fff6d8', '#ffbe55'], c: { enc: '#0c1a30', bord: '#e2a04a', or: '#ffb84a', creme: '#ffe9c0' }, vol: 'monte', passage: 'brume', voile: '#050910', seuil: 'bas',
  objet: { geo: O.feuilleDePapier, mat: { rough: 0.85, env: 0.3, lueur: 1.0, double: true, map: (V) => V.mat12 }, pal: ['#ffb347', '#ff8a3d', '#ffd27a', '#ff5d5d', '#7fd0c0'], eclat: 0.85, serre: 1.04 }, porteur: O.lanterne(),
  air: { genre: 'braises', c: ['#ffb860', '#ff8a40'], n: 70, k: 1 }, lettres: { c: '#ffcf8a', e: '#ff9a3a', k: 0.95, flanc: '#3a1c0c' }, lumiere: { h: 0.5, h0: '#8fb0ff', h1: '#3a2410' },
  photos: { '01': { vh: 0.55, k: 1.5, sol: { h: 2.2, kr: 0.9 } }, '02': { texte: 320, fond: 0.5 }, '03': { vh: 0.55, k: 1.45, sol: { h: 2.6, kr: 0.95 } }, '04': { k: 1.25 }, '05': { vh: 0.62, k: 1.5, sol: { h: 2.2, kr: 0.9 } }, '06': { k: 1.25 }, '07': { k: 1.4 }, '08': { k: 1.3 }, '09': { vh: 0.66, k: 1.6, sol: { h: 2.2, eau: 0.6, kr: 1 } }, 10: { vh: 0.69, k: 1.7, sol: { h: 2.2, eau: 0.6, kr: 1 } } },
  mots: { bienvenue: 'Bienvenue à Bâle', passage: 'Lanterne', tous: 'Tout le monde dans la rue !' },
  soir: { v: 0.56, sombre: 0.6 }, defile: { vx: 0.4, v: 0.47, bond: 0.16 }, invites: { us: [0.27, 0.5, 0.73], v: 0.68, l: 1.55, z: 1.5, avant: 0.615 }, douze: { v: 0.44, sombre: 0.6 },
  stop: { photo: '06', genre: 'lames', c: '#31405e', k: 0.16 }, jury: { r: [0.11, 0.235, 0.905, 0.86], op: 0.72, z: 1.1, cy: 0.53 }, public: { photo: '09', forme: 'couronne', v: 0.45, l: 4.4 }, rebours: { photo: '07', v: 0.45 },
  remontee: { mode: 'haut', photo: '06' }, podium: { bas: 0.80 }, fond: { sens: 0.014 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
