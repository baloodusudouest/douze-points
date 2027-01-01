// Paris, « Les vitrines du grand magasin » : derrière la glace, tout est en boîte. Un point, une boîte à chapeau.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'paris-vitrines', police: 'Gloock', titres: ['#fffdf6', '#ffe0a6'], c: { enc: '#16402e', bord: '#e8bd66', or: '#ffd98a', creme: '#fff4e0' }, vol: 'eclot', volPorteurs: 'pluie', passage: 'rideau', voile: '#6a0f26', seuil: 'haut',
  objet: { geo: O.boiteAChapeau, mat: { rough: 0.45, env: 1, lueur: 0.16 }, pal: ['#f2b8c6', '#7fc8b8', '#ffe2a0', '#d84a5a', '#f6efe2', '#8fa8e0'], penche: [0.22, 0, 0], serre: 1.02 }, porteur: O.carton_(),
  air: { genre: 'poussiere', c: ['#ffe9bd'], n: 90, k: 1 }, faisceaux: ['#ffe2b0', '#ffd0dc'], lettres: { nu: true, c: '#ffd98a', e: '#ffb84a', k: 0.45, flanc: '#16402e', metal: 0.6, rough: 0.3 },
  photos: { '01': { k: 1.05 }, '02': { texte: 250, z: 1.22, derriere: '07', fond: 0.7 }, '03': { vh: 0.6, k: 1, sol: { h: 2.2, kr: 0.9 } }, '04': { k: 0.9 }, '05': { k: 0.95 }, '06': { k: 0.85 }, '07': { vh: 0.6, k: 0.85, sol: { h: 2.2, kr: 0.8 } }, '08': { k: 0.9 }, '09': { k: 0.85 }, 10: { k: 1.15 } },
  mots: { bienvenue: 'Bienvenue au grand magasin', passage: 'Vitrine', tous: 'Ouverture des portes !' },
  soir: { v: 0.66, cy0: 0.45, sombre: 0.65 }, defile: { vx: 0.5, v: 0.47 }, invites: { photo: '05', us: [0.2, 0.5, 0.8], v: 0.76, l: 1.65, z: 1.45, avant: 0.705, cy: 0.58 }, douze: { photo: '04', v: 0.47, l: 0.94, sombre: 0.7 },
  stop: { photo: '08', genre: 'herse', c: '#b8bcc4', k: 0.12 }, jury: { photo: '09', r: [0.06, 0.12, 0.94, 0.87], op: 0.70, z: 1.06, c: '#24120a' }, public: { photo: '07', forme: 'tas', v: 0.30, bas: 0.86 }, rebours: { photo: '06', sombre: 0.55, z: [1.06, 1.6] },
  remontee: { mode: 'haut', photo: '07', de: 0.6, a: 0.38 }, podium: { bas: 0.85 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
