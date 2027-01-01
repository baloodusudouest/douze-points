// Rotterdam 2021, « Le port géant » : grues et conteneurs, toute la nuit. Un point, un conteneur.
import { Ville } from '../ville.js'; import * as O from './objets.js'
const FICHE = {
  nom: 'rotterdam-2021', police: 'Montserrat', titres: ['#ffffff', '#ffc27a'], c: { enc: '#10253a', bord: '#ffb02e', or: '#ffb84a', creme: '#eaf4ff' }, vol: 'pluie', passage: 'bandes', voile: '#1b3a55', seuil: 'haut',
  objet: { h: 0.55, geo: O.conteneur, mat: { rough: 0.5, metal: 0.3, env: 1, lueur: 0.14 }, pal: ['#e2542b', '#2f7fc4', '#f0b429', '#2f9e77', '#d8dde3', '#b8303a'], pas: 1, serre: 1.0 }, porteur: O.caisse({ cables: true }),
  air: { genre: 'poussiere', c: ['#ffcf9a', '#9fd6ff'], n: 60, k: 0.8 }, oiseaux: '#dfe8f4', faisceaux: ['#ffb860', '#7fd0ff', '#ffb860'], lettres: { c: '#ffffff', flanc: '#e2542b', metal: 0.3, k: 0.3 },
  photos: { '01': { vh: 0.55, k: 1.15, sol: { h: 2.4, kr: 0.9 } }, '02': { z: 1.16, texte: 320, derriere: '09', fond: 0.9 }, '03': { vh: 0.42, k: 1.2 }, '05': { k: 1.1 }, '06': { vh: 0.62, k: 1.1, sol: { h: 2, kr: 0.9 } }, '07': { vh: 0.56, k: 1.1, sol: { h: 2.4, eau: 0.7, kr: 1 } }, '08': { k: 0.9 }, '09': { k: 1.25 }, 10: { vh: 0.70, k: 1.25, sol: { h: 2.6, eau: 0.7, kr: 1 } } },
  mots: { bienvenue: 'Bienvenue au port', passage: 'Conteneur', tous: 'On largue les amarres !' },
  soir: { v: 0.58 }, defile: { mode: 'rangee', photo: '01', v: 0.52, Z: 13 }, invites: { us: [0.2, 0.5, 0.8], v: 0.70, l: 1.55, z: 1.45 }, douze: { photo: '06', v: 0.45 },
  stop: { photo: '07', genre: 'portes', c: '#8a96a6', k: 0.14 }, jury: { r: [0.05, 0.13, 0.95, 0.87], op: 0.74, z: 1.06 }, public: { photo: '05', forme: 'mur', v: 0.28, bas: 0.88 }, rebours: { photo: '07', v: 0.42 },
  remontee: { mode: 'haut', photo: '09' }, vainqueur: { nx: 34 }, podium: { bas: 0.82 },
}
export class Spectacle extends Ville { get V() { return FICHE } }
