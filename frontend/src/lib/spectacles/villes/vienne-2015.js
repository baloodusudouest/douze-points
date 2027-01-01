// Vienne 2015, « La boule à neige » : la ville en miniature sous le verre. Un point, un flocon.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'vienne-2015', police: 'Cinzel', titres: ['#ffffff', '#cfe4ff'], c: { enc: '#1c3050', bord: '#f0c878', or: '#ffd98a', creme: '#f2f8ff' }, vol: 'spirale', volPorteurs: 'pluie', passage: 'iris', voile: '#dfeaf8', seuil: 'bas',
  objet: { geo: O.flocon, mat: { rough: 0.3, env: 1.4, lueur: 0.3 }, pal: ['#ffffff', '#8fbcf2', '#c9e2ff'], serre: 1.35, pas: 1.2, tourne: 0 }, porteur: O.bouleDeVerre(),
  air: { genre: 'neige', c: ['#ffffff'], n: 180, k: 1 }, faisceaux: ['#dfeaff', '#ffe2b0'], lettres: { c: '#ffffff', e: '#cfe2ff', k: 0.35, flanc: '#5a7ab0' },
  photos: { '01': { k: 1.1 }, '02': { texte: 320 }, '03': { k: 1 }, '05': { k: 0.95 }, '06': { k: 0.82 }, '07': { k: 0.95 }, '09': { k: 1 }, 10: { k: 1.2 } },
  mots: { bienvenue: 'Bienvenue sous le verre', passage: 'Boule', tous: 'On secoue !' },
  soir: { v: 0.60 }, defile: { mode: 'rangee', photo: '03', v: 0.43, Z: 13 }, invites: { us: [0.2, 0.5, 0.8], v: 0.70, l: 1.7, z: 1.45, cy: 0.54 }, douze: { photo: '05', v: 0.45, sombre: 0.5 },
  stop: { photo: '07', genre: 'rafale', c: '#7f9cc8', ecume: '#ffffff' }, jury: { r: [0.115, 0.145, 0.895, 0.86], op: 0.25, z: 1.08, c: '#0c1118' }, public: { photo: '07', forme: 'tas', v: 0.30, bas: 0.87 }, rebours: { photo: '06', c: '#2f62b8', v: 0.5, l: 0.8, sombre: 0.5, z: [1.08, 1.7] },
  remontee: { mode: 'loin', photo: '09', axe: [0.5, 0.60], v: 0.58 }, podium: { bas: 0.82 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
