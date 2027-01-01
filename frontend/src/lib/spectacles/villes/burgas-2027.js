// Burgas 2027, « Marée haute » : tout se démoule dans le sable, et la mer monte pour fermer les votes. Un point, un seau de sable.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'burgas-2027', police: 'Fredoka', titres: ['#fffdf2', '#ffd99a'], c: { enc: '#0d3b4c', bord: '#f0cf9a', or: '#ffd27a', creme: '#fff3dc' }, vol: 'jet', passage: 'vague', voile: '#0f6d80', seuil: 'haut',
  objet: { geo: O.seau, mat: { rough: 0.95, env: 0.5, lueur: 0.1, map: (V) => V.mat12 }, pal: ['#f4cf95', '#e6b675', '#ffdfae'], pas: 0.98 }, porteur: O.dalle({ e: 0.16, r: 0.05, rough: 0.9, grain: 1, lueur: 0.16 }),
  air: { genre: 'poussiere', c: ['#ffe2b0'], n: 60, k: 0.7 }, oiseaux: '#f4f6fb', faisceaux: ['#ffb060', '#5fe0e0', '#ffb060', '#5fe0e0'], lettres: { flanc: '#b98248', rough: 0.95, k: 0.3 },
  photos: { '01': { vh: 0.34 }, '02': { texte: 320 }, '03': { vh: 0.38 }, '06': { vh: 0.43, k: 1.15 }, 10: { vh: 0.68, k: 1.15, sol: { h: 2.2, eau: 0.5, kr: 0.6 } } },
  mots: { bienvenue: 'Bienvenue à Burgas', passage: 'Château', tous: 'Tout le monde à l’eau !' },
  soir: { u: 0.5, v: 0.66, sombre: 0.7 }, defile: { vx: 0.5, v: 0.50, bond: 0 }, invites: { us: [0.22, 0.5, 0.78], v: 0.56, l: 1.55, z: 1.5 }, douze: { photo: '07', v: 0.45, sombre: 0.45 },
  stop: { photo: '10', genre: 'onde', c: '#1b93a4' }, jury: { r: [0.09, 0.135, 0.91, 0.90], op: 0.66, z: 1.08, c: '#4a2c12' }, public: { photo: '09', forme: 'tas', v: 0.33, bas: 0.83 }, rebours: { photo: '05', u: 0.42, cx: 0.45, sombre: 0.62, z: [1.12, 1.35] },
  remontee: { mode: 'loin', photo: '06', axe: [0.5, 0.45], v: 0.58 }, podium: { bas: 0.80 }, fond: { photo: '06' },
}
export class Spectacle extends Ville { get V() { return FICHE } }
