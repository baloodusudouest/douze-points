// L'habillage « Lot-et-Garonne » : un décor dessiné à plat (index.js, `creerPlat`). Le pont-canal pour l'accueil, les arrivées et le
// podium ; la carte des rivières pour l'hymne, les points, la remontée et le vainqueur ; l'île pour le défilé des pays.
import { M } from '../donnees.js'
import { bandes, INVITES } from './couleurs.js'
import { cl, drapeau, passage, poser, T } from './outils.js'
import * as carte from './carte.js'
import * as hymne from './hymne.js'
import * as pont from './pont.js'

const MOMENTS = { [M.arrivee]: pont.arrivee, [M.soir]: carte.soir, [M.defile]: hymne.defile, [M.invites]: carte.invites, [M.douze]: hymne.douze, [M.stop]: hymne.stop, [M.jury]: carte.jury, [M.public]: carte.public_,
  [M.rebours]: hymne.rebours, [M.remontee]: carte.remontee, [M.vainqueur]: carte.vainqueur, [M.podium]: pont.podium, [M.fond]: hymne.fond, [M.preparation]: pont.preparation, [M.accueil]: pont.accueil, [M.mode]: pont.modeEmploi,
  [M.depart]: pont.depart, [M.emission]: hymne.emission, [M.notre]: pont.notrePays, [M.debout]: pont.debout, [M.jumeaux]: carte.jumeaux, [M.ensemble]: hymne.ensemble }
// ces moments sont calés sur la musique, ou s'enchaînent d'eux-mêmes : pas de rideau d'eau devant
const SANS = new Set([M.stop, M.rebours, M.remontee, M.vainqueur, M.defile, M.douze, M.ensemble])
const image = (src) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src })

// Syne est large : un texte de l'appli ne dépasse jamais l'écran, à quatre-vingts pixels du bord
export const place = (X, al) => (al === 'c' ? 2 * Math.min(X, 1920 - X) : al === 'd' ? X : 1920 - X) - (al === 'c' ? 160 : 80)

export class Dessin {
  PASSE = 0.7
  constructor(x) {
    this.x = x; this.douze = null; this.sien = null; this.soiree = null
    // les textes des écrans de l'appli (temps.js, sceneHymne.js), dans notre police
    this.tx = { T: (s, X, Y, px, o = {}) => T(s, X, Y, px, { c: o.c, p: o.p, q: o.q, max: Math.min(o.max ?? 9999, place(X, o.al ?? 'c')), al: o.al ?? 'c', g: o.f === 2 ? 600 : 800 }), puce: (code, X, Y, h) => drapeau(code, X, Y, h), score: (t) => Math.round(carte.score(t)) }
    this.charger({ pays: [], gens: [], classement: [], devant: [], appels: [], titre: [], hote: -1 }, {})
  }
  async preparer() { this.douze = this.sien = await image('/douze/lot-et-garonne.webp') }
  /** `D` : donnees.js ; `A` : images() d'index.js, `cartes` : Map id → [images], et `douze` : le « 12 » de la ville (1.82.1 ; sans lui, celui du décor). */
  charger(D, A) {
    this.douze = A.douze ?? this.sien
    // la couleur et la rivière d'un invité : son rang parmi tous ceux de la soirée, le même sur tous les écrans
    const gens = D.salle?.length ? D.salle : D.gens, rang = new Map(gens.map((g) => +g.id || 0).sort((a, b) => a - b).map((id, k) => [id, k]))
    const GENS = gens.map((g, i) => { const k = rang.get(+g.id || 0) ?? i; return { id: g.id, nom: g.prenom || '', jury: !!g.jury, k, c: INVITES[k % INVITES.length] } }), place = new Map(GENS.map((g, i) => [String(g.id), i]))
    const enBandes = (p, i) => ({ ...p, i, c: bandes(p.code, A.teintes) })
    this.soiree = {
      D: { ...D, notres: (D.notres ?? []).map(enBandes), duos: (D.duos ?? []).map((d) => ({ ...d, a: place.get(String(d.a)), b: place.get(String(d.b)) })).filter((d) => d.a !== undefined && d.b !== undefined), arrivants: (D.salle?.length ? D.gens : []).map((g) => place.get(String(g.id))).filter((i) => i !== undefined) },
      PAYS: (D.pays ?? []).map(enBandes), GENS,
      IM: { drapeaux: A.drapeaux ?? {}, portraits: GENS.map((g) => A.bruts?.get(String(g.id)) ?? null), photos: GENS.map((g) => A.cartes?.get(String(g.id)) ?? []), qr: A.qr ?? null, douze: this.douze },
    }
  }
  /** L'invité `i`, à `u` (0 à 1) de son temps. */
  heure3(i, u) { return i + u }
  rendu(m, t) { this.soiree.IM.douze = this.douze; poser(this.x, this.soiree); (MOMENTS[m] ?? hymne.fond)(t) }
  /** Un rideau d'eau entre ces deux moments ? (l'arrivée finit sur l'accueil lui-même) */
  rideau(avant, m) { return !SANS.has(m) && !(m === M.accueil && avant === M.arrivee) }
  /** `u` : secondes depuis le changement ; `garde` : la dernière image de l'écran d'avant. */
  passage(u, garde) { const p = cl(u / this.PASSE) * 2; if (p < 1 && garde) this.x.drawImage(garde, 0, 0); passage(p) }
}

