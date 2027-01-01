// Helsinki, « Le sauna au bord du lac » : vapeur et bouleaux, du soir au matin. Un point, une louche d’eau.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'helsinki-sauna', police: 'Plus Jakarta Sans', titres: ['#fffdf6', '#ffe0b0'], c: { enc: '#3a1c0c', bord: '#e6b070', or: '#ffcf7a', creme: '#fff2e0' }, vol: 'monte', volPorteurs: 'eclot', passage: 'brume', voile: '#f2ece4', seuil: 'cotes',
  objet: { geo: O.goutte, mat: { rough: 0.05, env: 2.4, lueur: 0.3, vernis: 1 }, pal: ['#a8e0ff', '#dff4ff', '#7fc8f0'], serre: 1.3, pas: 1.15 }, porteur: O.toile({ corde: '#c8a878', am: 0.8, bois: '#e0bd8a' }),
  air: { genre: 'braises', c: ['#ffffff', '#ffe9d0'], n: 60, k: 0.7 }, faisceaux: ['#ffd9a0'], lettres: { k: 0.35, flanc: '#a06a34' },
  photos: { '01': { vh: 0.52, k: 1 }, '02': { texte: 320, fond: 0.7 }, '03': { k: 1 }, '04': { k: 0.9 }, '05': { k: 1 }, '06': { k: 1.3 }, '07': { vh: 0.55, k: 0.95 }, '08': { k: 1 }, '09': { k: 1.2 }, 10: { vh: 0.56, k: 1.2 } },
  mots: { bienvenue: 'Bienvenue au sauna', passage: 'Serviette', tous: 'Tous au lac !' },
  soir: { v: 0.56 }, defile: { vx: 0, v: 0.44 }, invites: { us: [0.28, 0.5, 0.72], v: 0.775, l: 1.6, z: 1.45, fixe: true, cy: 0.56 }, douze: { photo: '06', sombre: 0.8 },
  stop: { photo: '05', genre: 'portes', c: '#e0a866', k: 0.18 }, jury: { r: [0.05, 0.13, 0.95, 0.88], op: 0.55, z: 1.06, c: '#1c0d06' }, public: { photo: '09', forme: 'mur', v: 0.27, bas: 0.87 }, rebours: { photo: '07', v: 0.45, sombre: 0.5 },
  remontee: { mode: 'haut', photo: '10', de: 0.60, a: 0.44 }, podium: { bas: 0.84 }, fond: { sens: 0.012 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
