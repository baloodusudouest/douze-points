// Kyiv 2017, « Sous les marronniers » : un grand boulevard en fleurs, des drapeaux à leur hampe. Un point, une feuille de marronnier.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'kyiv-2017', police: 'Gloock', titres: ['#fffdf0', '#dff0a0'], c: { enc: '#173d28', bord: '#f0e2c0', or: '#ffe27a', creme: '#fbffe8' }, vol: 'vent', passage: 'diagonale', voile: '#2c6a2e', seuil: 'haut',
  objet: { geo: O.marronnier, mat: { rough: 0.5, env: 0.8, lueur: 0.28, double: true }, pal: ['#8fca3c', '#c6dc4a', '#5fae3a', '#ffc94a', '#ffe9f0'], pas: 1.15, serre: 1.1 }, porteur: O.toile({ cote: 1, am: 1.2, bois: '#e9e2d0' }),
  air: { genre: 'petales', c: ['#ffffff', '#ffe3ec', '#fff4d8'], n: 130, k: 1 }, oiseaux: '#3a4a3a', faisceaux: ['#fff0c0', '#d8ffb0'], lettres: { k: 0.35, flanc: '#3a6a24' },
  photos: { '01': { vh: 0.60, k: 0.92 }, '02': { texte: 250, z: 1.35 }, '03': { k: 0.95 }, '05': { k: 0.8 }, '06': { k: 0.85 }, '07': { vh: 0.48, k: 1.15 }, '09': { k: 1.05 }, 10: { k: 1.25 } },
  mots: { bienvenue: 'Bienvenue à Kyiv', passage: 'Drapeau', tous: 'Tout le monde dehors !' },
  soir: { v: 0.56 }, defile: { vx: 0.6, v: 0.47 }, invites: { us: [0.18, 0.5, 0.82], v: 0.74, l: 1.7, z: 1.45, cy: 0.58 }, douze: { photo: '06', sombre: 0.6 },
  stop: { photo: '09', genre: 'rafale', c: '#4a9a2e', ecume: '#e8ffb0' }, jury: { r: [0.05, 0.17, 0.95, 0.89], op: 0.78, z: 1.06, cy: 0.52 }, public: { photo: '09', forme: 'tas', v: 0.30, bas: 0.86 }, rebours: { photo: '05', sombre: 0.5 },
  remontee: { mode: 'loin', photo: '07', axe: [0.5, 0.48], v: 0.58 }, podium: { bas: 0.84 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
