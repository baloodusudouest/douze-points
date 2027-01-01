// Rotterdam 2020, « Le port aux portes » : des conteneurs qui s’ouvrent, un pays derrière chaque porte. Un point, une porte.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'rotterdam-2020', police: 'Lexend', titres: ['#ffffff', '#ffd9a0'], c: { enc: '#3a1410', bord: '#3f9a8f', or: '#ffc24a', creme: '#fff0dc' }, vol: 'face', passage: 'volets', voile: '#8a2f22', seuil: 'cotes',
  objet: { geo: O.porte, mat: { rough: 0.55, metal: 0.2, env: 0.9, lueur: 0.16 }, pal: ['#c8452f', '#2f6f8f', '#e0a52c', '#3f7f5a', '#e6dcc6', '#3f9a8f'], serre: 1.05, h: 1.02 }, porteur: O.caisse({ portes: true }),
  air: { genre: 'poussiere', c: ['#ffe0b0'], n: 60, k: 0.8 }, faisceaux: ['#ffc98a', '#9fe0d6'], lettres: { c: '#ff7a55', e: '#c8452f', flanc: '#2f6f8f', k: 0.35 },
  photos: { '01': { vh: 0.60, k: 1.15 }, '02': { texte: 320 }, '03': { k: 1 }, '05': { vh: 0.6, k: 1.1 }, '06': { k: 1.15 }, '09': { k: 1.1 }, 10: { vh: 0.60, k: 1.3 } },
  mots: { bienvenue: 'Bienvenue à Rotterdam', passage: 'Porte', tous: 'Ouvrez les portes !' },
  soir: { v: 0.60 }, defile: { mode: 'rangee', photo: '05', v: 0.50 }, invites: { us: [0.22, 0.5, 0.78], v: 0.735, l: 1.6, z: 1.45 }, douze: { photo: '03', sombre: 0.4 },
  stop: { photo: '04', genre: 'portes', c: '#c8452f', k: 0.14 }, jury: { r: [0.06, 0.13, 0.94, 0.88], op: 0.6, z: 1.06 }, public: { photo: '07', forme: 'mur', v: 0.28, bas: 0.88 }, rebours: { photo: '06', v: 0.45, z: [1.08, 2.1] },
  remontee: { mode: 'loin', photo: '01', axe: [0.5, 0.60], v: 0.58 }, podium: { bas: 0.84 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
