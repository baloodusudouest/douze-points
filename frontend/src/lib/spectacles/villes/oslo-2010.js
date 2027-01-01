// Oslo 2010, « Le grand saut » : un tremplin au-dessus de la ville, la nuit, sous la neige. Un point, une balise.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'oslo-2010', police: 'Outfit', titres: ['#ffffff', '#bfe4ff'], c: { enc: '#0f2a5a', bord: '#ffffff', or: '#ffd24a', creme: '#eef8ff' }, vol: 'pluie', volPorteurs: 'vent', passage: 'diagonale', voile: '#c8dcf0', seuil: 'haut',
  objet: { geo: O.balise, mat: { rough: 0.35, env: 0.6, lueur: 0.9 }, pal: ['#ff4a3a', '#ffd24a', '#3fb6ff', '#ffffff'], eclat: 0.85, serre: 1.35, pas: 1.1, penche: [0, 0, 0] }, porteur: O.toile({ cote: 1, am: 1.3, bois: '#ff4a3a' }),
  air: { genre: 'neige', c: ['#ffffff'], n: 190, k: 1 }, faisceaux: ['#9fd0ff', '#ffffff', '#9fd0ff'], lettres: { k: 0.35, flanc: '#3f6fb0', c: '#eaf4ff' },
  photos: { '01': { vh: 0.42, k: 1.2 }, '02': { texte: 320 }, '03': { k: 1.2, zone: undefined }, '05': { k: 1.3 }, '06': { k: 1.05 }, '07': { k: 1.15 }, '08': { k: 0.75 }, '09': { k: 1.15 }, 10: { k: 1.25 } },
  mots: { bienvenue: 'Bienvenue au tremplin', passage: 'Saut', tous: 'Prêts à sauter !' },
  soir: { v: 0.56 }, defile: { vx: 0, sens: 1, v: 0.40, bond: 0.9 }, invites: { us: [0.21, 0.5, 0.78], v: 0.79, l: 1.6, z: 1.4, cy: 0.60 }, douze: { photo: '05', v: 0.44 },
  stop: { photo: '07', genre: 'rafale', c: '#7f9fce', ecume: '#ffffff' }, jury: { r: [0.05, 0.14, 0.95, 0.89], op: 0.84, z: 1.06 }, public: { photo: '06', forme: 'couronne', v: 0.50, l: 4.2 }, rebours: { photo: '07', v: 0.42 },
  remontee: { mode: 'loin', photo: '09', axe: [0.5, 0.60], v: 0.56 }, podium: { bas: 0.86 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
