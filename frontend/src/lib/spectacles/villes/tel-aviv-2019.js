// Tel-Aviv 2019, « La plage vue du ciel » : on regarde tout d’en haut, du plein soleil à la nuit. Un point, un parasol.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'tel-aviv-2019', police: 'Unbounded', titres: ['#ffffff', '#ffe9a8'], c: { enc: '#0b6475', bord: '#ffffff', or: '#ffe066', creme: '#f2ffff' }, vol: 'eclot', volPorteurs: 'face', volLettres: 'face', passage: 'vague', voile: '#12899c', seuil: 'haut',
  objet: { geo: O.parasol, mat: { rough: 0.7, env: 0.5, lueur: 0.05, double: true, facettes: true }, pal: ['#ff5f56', '#ffd23f', '#1fb5c4', '#ffffff', '#ff8fb0'], tourne: 0.35, serre: 1.0, pas: 1.04 }, porteur: O.coupole({ n: 12, penche: 0.06, manche: '#ffffff', tourne: 0.3 }),
  air: { genre: 'poussiere', c: ['#ffffff'], n: 40, k: 0.6 }, oiseaux: '#ffffff', lettres: { nu: true, c: '#ff6f61', e: '#ff6f61', k: 0.05, flanc: '#ffffff' }, lumiere: { h: 0.5, e: 0.35, h0: '#ffffff', h1: '#c8a87a', dir: [['#fff6e0', 1.3, -6, 7, 10]] },
  photos: { '01': { k: 0.86 }, '02': { texte: 250, derriere: '07', fond: 0.9, haut: 0.95, z: 1.9 }, '03': { k: 0.82 }, '04': { k: 0.85 }, '05': { k: 0.85 }, '06': { k: 0.85 }, '07': { k: 0.85, vh: 0.5 }, '08': { k: 0.7 }, '09': { k: 0.72 }, 10: { k: 0.95 } },
  mots: { bienvenue: 'Bienvenue à la plage', passage: 'Parasol', tous: 'Tout le monde à l’eau !' },
  soir: { u: 0.36, v: 0.56, l: 0.8, sombre: 0.72 }, defile: { mode: 'rangee', photo: '09', v: 0.47, vol: 'eclot' }, invites: { us: [0.2, 0.5, 0.8], v: 0.715, l: 1.6, z: 1.45 }, douze: { photo: '06', v: 0.5, l: 0.95, sombre: 0.7 },
  stop: { photo: '01', genre: 'onde', c: '#22aebc' }, jury: { r: [0.05, 0.13, 0.95, 0.88], op: 0.82, z: 1.06 }, public: { photo: '09', forme: 'couronne', v: 0.48, l: 4.4 }, rebours: { photo: '05', sombre: 0.62 },
  remontee: { mode: 'loin', photo: '07', axe: [0.46, 0.5], v: 0.56 }, vainqueur: { v: 0.57 }, podium: { bas: 0.80 }, fond: { sens: -0.004 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
