// 1.51 : ce que les mondes des éditions partagent (lib/decors.js) : des outils de dessin, le passage d'un écran à l'autre, et
// `monde()`, qui monte les six sujets d'une édition à partir de ce qu'elle a de propre.
import { C, contourDe, E, nuance, pinceau } from '../habillage.js'
import { chiffreA, ecartement, GH, GL, MARCHES, MARCHE_L } from '../coeurs.js'

export const T = 2 * Math.PI, borne = (x) => Math.min(1, Math.max(0, x)), lisse = (x) => { x = borne(x); return x * x * (3 - 2 * x) }, sort = (x) => 1 - (1 - borne(x)) ** 3
/** Un hasard toujours pareil (une image ne dépend que de son heure). */
export const hasard = (g) => () => { g = (g + 0x6d2b79f5) | 0; let t = Math.imul(g ^ (g >>> 15), 1 | g); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
export const caseDe = (u, v) => Math.min(GH - 1, Math.max(0, Math.floor(v * GH))) * GL + Math.min(GL - 1, Math.max(0, Math.floor(u * GL)))
export const rgb = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a.toFixed(3)})`
export const mele = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k]
export const nouvelle = (W, H) => { const c = Object.assign(document.createElement('canvas'), { width: W, height: H }); return [c, pinceau(c)] }
/** La place laissée par les textes, par case : 0 sous un texte, 1 dehors. 1.67 : seulement sous un tableau ou un dessin :
 * les lignes de texte (`serre`) ont leur contour, les photos et les cartes (`plein`) sont opaques. */
export function libre(trous, avant, p) {
  const lus = (l) => l && l.filter((t) => !t.plein && !t.serre && !t.rond); trous = lus(trous); avant = lus(avant)
  const k = new Float32Array(GL * GH)
  for (let i = 0; i < k.length; i++) k[i] = avant && p < 1 ? ecartement(i, trous) * p + ecartement(i, avant) * (1 - p) : ecartement(i, trous)
  return k
}
/** Peint un écran, et le passage depuis le précédent. `monde.scene(ch, k)` ; `monde.ouvrir(part)` : la part déjà montrée du nouveau (un tracé
 * à découper) ; `monde.front(part)` : la lumière sur le bord du passage. */
export function peindreMonde(g, W, H, monde) {
  return (ch) => {
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'
    const p = ch.prec, part = borne(ch.part ?? 1)
    const pareils = p && p.sujet?.type === 'calme' && ch.sujet.type === 'calme' && p.vif === ch.vif
    if (!p?.sujet || part >= 1 || pareils) return monde.scene(ch, libre(ch.trous, pareils ? p.trous : null, part))
    // les textes du nouvel écran sont déjà là : l'ancien leur laisse la place
    const deux = [...(p.trous ?? []), ...ch.trous], k = libre(ch.trous, null, 1)
    monde.scene({ ...p, h: ch.h, trous: deux, sort: true }, libre(deux, null, 1))
    g.save(); g.clip(monde.ouvrir(part)); monde.scene(ch, k); g.restore()
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'
    monde.front(part, ch, k)
  }
}
/** Un drapeau qui couvre un rectangle, ses proportions étirées comme un vrai tissu de scène. */
export const couvrir = (g, image, x, y, l, h) => { g.imageSmoothingEnabled = true; if (image) g.drawImage(image, x, y, l, h) }
/** L'éclat (blanc, or) et la force de la lumière, donnés par la mise en scène (lib/fond.js). */
export function voiles(g, W, H, s) {
  if (s.force < 1) { g.globalAlpha = (1 - s.force) * 0.8; g.fillStyle = '#000'; g.fillRect(0, 0, W, H) }
  if (s.dose > 0.01) { g.globalAlpha = Math.min(0.7, s.dose); g.fillStyle = rgb(s.teinte); g.fillRect(0, 0, W, H) }
  g.globalAlpha = 1
}


/** Un monde complet. `faire(o)` reçoit les outils et rend ce que l'édition a de propre :
 *   fond(ch, k, { force, vite, bas }) : son décor de tous les jours ; vif(ch, k) : ses écrans courts à fond vif (facultatif) ;
 *   matiere(image, h, x, y, l, b) : un drapeau dans sa matière ; chiffre(ch, n, f) : le compte à rebours (f : la part de la seconde) ;
 *   ouvrir(part), front(part) : le passage ; fete(ch, k) : la victoire ; sommet(x, y, l, h, m, ch) : le haut d'une marche du podium ;
 *   marche(x, y, l) : la forme d'une marche (un rectangle sinon) ; ombre : la couleur sous les textes ; droit : des clairières rectangulaires. */
export function monde(toile, faire) {
  const g = pinceau(toile), W = toile.width, H = toile.height, ech = H / 1080, X = (x) => x * ech
  const [voile, gv] = nouvelle(GL, GH), ombres = gv.createImageData(GL, GH)
  const o = { g, W, H, X, ech,
    nuit(c = C.nuit) { g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.fillStyle = rgb(c); g.fillRect(0, 0, W, H) },
    /** L'ombre sous les textes. */
    ombrer(k, force, c = C.nuit) {
      c = nuance(c)
      for (let i = 0; i < k.length; i++) { ombres.data[i * 4] = c[0]; ombres.data[i * 4 + 1] = c[1]; ombres.data[i * 4 + 2] = c[2]; ombres.data[i * 4 + 3] = 255 * force * (1 - k[i]) }
      gv.putImageData(ombres, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.imageSmoothingEnabled = true; g.drawImage(voile, 0, 0, W, H)
    },
    ici: (k, x, y) => (x < 0 || y < 0 || x > W || y > H ? 1 : k[caseDe(x / W, y / H)]),
    ecrire(mot, corps, x, y, z = 1) { g.save(); g.translate(x, y); g.scale(z, z); g.font = `${E.textes.police.graisse} ${corps}px "${E.textes.police.famille}", sans-serif`; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; const m = g.measureText(mot); g.fillText(mot, 0, (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2); g.restore() },
    /** La couleur du moment : celle de l'écran (un invité, le jury, l'or qui monte), ou celle de l'édition. */
    teinte(ch, u, v, propre) { const s = ch.sujet; if (!s.couleur || !s.propre) return propre; const c = s.couleur(caseDe(u, v), ch.h), m = Math.max(90, ...c); return mele(propre, c.map((x) => (x * 245) / m), s.propre) },
  }
  const m = faire(o), calme = (ch) => ({ ...ch, sujet: { type: 'calme' }, vif: false }), rect = (x, y, l, h) => { const p = new Path2D(); p.rect(x, y, l, h); return p }
  const trouver = (ch) => (m.droit ? libre(ch.trous.map((t) => ({ ...t, droit: true })), null, 1) : null)
  const scenes = {
    calme(ch, k) { if (ch.vif && m.vif) return m.vif(ch, k); o.nuit(); m.fond(ch, k, { force: 1, vite: 0, bas: ch.sujet.bas ?? 0 }) },
    drapeau(ch, k) { const s = ch.sujet; o.nuit(); m.matiere(s.image, ch.h, 0, 0, W, H); voiles(g, W, H, s); if (s.fete) m.fete(ch, k); o.ombrer(k, 0.94, m.ombre) },
    mosaique(ch, k) {
      o.nuit(); m.fond(calme(ch), new Float32Array(GL * GH).fill(1), { force: 0.7, vite: 0, bas: 0 })
      for (const c of ch.sujet.cases) if (c.age > 0) {
        const b = X(9), x = c.x * W + b, y = c.y * H + b, l = c.l * W - 2 * b, h = c.h * H - 2 * b, p = borne(c.age / 0.35)
        g.save(); g.clip(rect(x, y, l, h)); if (p < 1) { const q = new Path2D(); q.addPath(m.ouvrir(p), { a: l / W, d: h / H, e: x, f: y }); g.clip(q) } o.g.fillStyle = rgb(C.nuit); g.fillRect(x, y, l, h); m.matiere(c.image, ch.h, x, y, l, h); g.restore()
      }
      o.ombrer(k, 0.92, m.ombre)
    },
    rebours(ch) { const { t, calme: fige } = ch.sujet; o.nuit(); m.chiffre(calme(ch), chiffreA(t), fige ? 0.35 : t % 1) },
    podium(ch, k) {
      if (C.vif) o.nuit(C.vif.nuit); else { o.nuit(); m.fond(calme(ch), k, { force: 0.8, vite: 0, bas: 0.5 }) }
      for (const i of [2, 1, 0]) {
        const { x, haut, dans } = MARCHES[i], p = sort((ch.sujet.k - dans) / 0.6)
        if (p <= 0) continue
        const l = MARCHE_L * W * 0.96, Y = H - (1 - haut) * H * p, forme = m.marche?.(x * W, Y, l) ?? rect(x * W - l / 2, Y, l, H - Y + 1)
        g.save(); g.clip(forme); g.fillStyle = rgb(C.nuit); g.fillRect(x * W - l, Y, l * 2, H - Y); const large = m.marche ? 1.16 * l : l; m.matiere(ch.sujet.images[i], ch.h, x * W - large / 2, Y, large, H - Y); g.restore()
        m.sommet?.(x * W, Y, l, H - Y, i, ch, forme); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'
      }
      if (ch.sort) o.ombrer(trouver(ch) ?? k, 0.94, C.vif ? C.vif.nuit : m.ombre)
    },
    douze(ch, k) {
      const { feu, s } = ch.sujet, p = s === null ? 0 : sort(s / 0.3), autour = libre(ch.trous, null, 1)
      o.nuit()
      if (p) { m.fond(calme(ch), autour, { force: p, vite: Math.exp(-s * 1.5), bas: 0 }); m.fete(calme(ch), autour); o.ombrer(autour, 0.9) }
      const d = g.createLinearGradient(0, X(150), 0, X(690)); d.addColorStop(0, rgb(mele(C.or[1], [255, 255, 255], 0.4))); d.addColorStop(1, rgb(C.or[0]))
      if (p) { g.save(); g.shadowColor = rgb(C.or[0], 0.8); g.shadowBlur = X(50); g.fillStyle = contourDe(E); for (let i = 0; i < 16; i++) o.ecrire('12', X(640), W / 2 + X(13) * Math.cos((i / 8) * Math.PI), X(420) + X(13) * Math.sin((i / 8) * Math.PI), 1 + 0.06 * (1 - p)); g.shadowBlur = 0; g.fillStyle = d; o.ecrire('12', X(640), W / 2, X(420), 1 + 0.06 * (1 - p)); g.restore() } else { g.globalAlpha = 0.06 + 0.4 * feu; g.fillStyle = rgb(C.attente[0]); o.ecrire('12', X(640), W / 2, X(420)); g.globalAlpha = 1 }
    },
  }
  return peindreMonde(g, W, H, { scene: (ch, k) => scenes[ch.sujet.type](ch, trouver(ch) ?? k), ouvrir: m.ouvrir, 
    // la lumière du passage ne couvre jamais un texte
    front(p, ch, k) { if (!m.front) return; m.front(p); if (ch.trous.length) o.ombrer(trouver(ch) ?? k, 0.94, ch.vif && C.vif ? C.vif.nuit : m.ombre) } })
}
