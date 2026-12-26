// 1.53 : 2011 Düsseldorf : les traits de lumière. Comme une photo en pose longue, des lampes laissent leur trace dans le noir et dessinent
// un grand cœur qui bat : deux coups, puis il se repose. Violet, rouge, jaune, le milieu presque blanc. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, rgb, sort, T } from './commun.js'

export function battements(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const { sin, cos, exp, max, PI } = Math, r = hasard(11), BLANC = [255, 255, 255], NUIT = [6, 3, 12]
    const VIOLET = [122, 48, 220], LILAS = [196, 140, 255], ROUGE = [255, 40, 82], ORANGE = [255, 122, 40], JAUNE = [255, 206, 40], GAMME = [VIOLET, LILAS, ROUGE, ORANGE, JAUNE, ROUGE]
    // le contour du cœur : de la pointe (0) à la pointe (1), dans un carré de -1 à 1
    const N = 60, CONTOUR = Array.from({ length: N + 1 }, (_, i) => { const t = PI + (i / N) * T; return [(16 * sin(t) ** 3) / 16.4, -(13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t) + 2.4) / 15] })
    /** Le battement : deux coups par seconde et quart. */
    const bat = (h) => { const t = h % 1.25; return exp(-((t - 0.1) ** 2) / 0.005) + 0.7 * exp(-((t - 0.36) ** 2) / 0.008) }
    const TRAITS = Array.from({ length: 17 }, (_, i) => ({ c: i % 6, z: 0.9 + r() * 0.24, dx: (r() - 0.5) * 0.09, dy: (r() - 0.5) * 0.09, a: (r() - 0.5) * 0.16, e: i % 5 ? 1.6 + 5 * r() ** 2 : 9, p: r() * T, d: r(), l: 0.5 + r() * 0.5, v: 0.02 + r() * 0.05 }))
    /** Le cœur en traits : chacun est une pose, avec son début et sa fin qui tournent lentement. */
    function coeur(ch, a, { cx = W / 2, cy = H / 2, rx, ry, or = false, coup = bat(ch.h), gros = 1, plein = false }) {
      const h = ch.h; g.globalCompositeOperation = 'lighter'; g.lineCap = 'round'; g.lineJoin = 'round'
      for (const t of TRAITS) {
        const z = t.z * (1 + 0.045 * coup) + 0.02 * sin(h * 0.6 + t.p), b = t.a + 0.03 * sin(h * 0.4 + t.p), cs = cos(b), sn = sin(b), de = ((t.d + h * t.v) % 1) * N, n = Math.round((plein ? 1 : t.l) * N)
        const p = new Path2D(); for (let i = 0; i <= n; i++) { const [x, y] = CONTOUR[Math.floor(de + i) % N]; p.lineTo(cx + ((x * cs - y * sn) * z + t.dx) * rx, cy + ((x * sn + y * cs) * z + t.dy) * ry) }
        const c = or ? C.or[t.c % 2] : teinte(ch, 0.5 + 0.4 * t.dx * 10, t.d, GAMME[t.c]), q = a * (0.55 + 0.45 * borne(coup))
        if (t.e > 5) { g.strokeStyle = rgb(c, 0.2 * q); g.lineWidth = X(62) * gros; g.stroke(p) } g.strokeStyle = rgb(mele(c, BLANC, 0.12), 0.62 * q); g.lineWidth = X(t.e + 1.6) * gros; g.stroke(p)
        if (t.e > 3) { g.strokeStyle = rgb(mele(c, BLANC, 0.88), 0.9 * q); g.lineWidth = X(t.e * 0.42) * gros; g.stroke(p) }
      }
      g.globalCompositeOperation = 'source-over'
    }
    // les traces qui filent d'un bord à l'autre
    const FILES = Array.from({ length: 7 }, (_, i) => ({ y: (i % 2 ? 0.78 : 0.08) + r() * 0.16, b: 0.1 + r() * 0.25, c: i % 6, p: r() * T, v: 0.05 + r() * 0.08, e: 1.5 + r() * 5 }))
    function files(ch, a, { or = false, vite = 0 } = {}) {
      g.globalCompositeOperation = 'lighter'; g.lineCap = 'round'
      for (const f of FILES) {
        const h = ch.h * f.v * (1 + vite * 3), y = (u) => H * (f.y + f.b * sin(u * 3.2 + f.p + h * 3) * (0.35 + u * 0.6)), c = or ? C.or[f.c % 2] : teinte(ch, 0.5, f.y, GAMME[f.c]), d = g.createLinearGradient(0, 0, W, 0), m = ((h + f.p) % 1.4) - 0.2
        d.addColorStop(0, rgb(c, 0)); d.addColorStop(borne(m - 0.25), rgb(c, 0.05 * a)); d.addColorStop(borne(m), rgb(mele(c, BLANC, 0.3), 0.85 * a)); d.addColorStop(borne(m + 0.12), rgb(c, 0.06 * a)); d.addColorStop(1, rgb(c, 0))
        const p = new Path2D(); for (let i = 0; i <= 30; i++) p.lineTo((i / 30) * W, y(i / 30)); g.strokeStyle = d; g.lineWidth = X(f.e * 5); g.globalAlpha = 0.25; g.stroke(p); g.globalAlpha = 1; g.lineWidth = X(f.e); g.stroke(p)
      }
      g.globalCompositeOperation = 'source-over'
    }
    // la poussière de lumière : des rangs de points qui ondulent, dans les coins
    function poussiere(ch, k, a, or = false) {
      for (let j = 0; j < 12; j++) for (let i = 0; i < 60; i++) {
        const u = i / 59, v = j / 11, x = u * W, y = H * (0.6 + 0.42 * v + 0.07 * sin(u * 7 + ch.h * 0.5 + v * 2)), s = 0.5 + 0.5 * sin(u * 16 + v * 9 - ch.h * 1.4), z = a * s * (0.25 + 0.75 * Math.abs(u - 0.5) * 2) * ici(k, x, y); if (z < 0.08) continue
        g.fillStyle = rgb(mele(or ? C.or[0] : teinte(ch, u, borne(y / H), mele(VIOLET, ROUGE, u)), BLANC, 0.35), z * 0.8); const e = X(2 + 3.4 * s); g.fillRect(x, y, e, e)
      }
    }
    const halo = (ch, a, or = false) => { const b = 0.7 + 0.3 * borne(bat(ch.h)); g.globalCompositeOperation = 'lighter'; for (const [x, y, c] of [[0.14, 0.24, VIOLET], [0.86, 0.24, ROUGE], [0.5, 1, VIOLET], [0.04, 0.86, ROUGE], [0.97, 0.86, ORANGE]]) { const q = or ? C.or[0] : teinte(ch, x, y, c), d = g.createRadialGradient(x * W, y * H, 0, x * W, y * H, H * 0.6); d.addColorStop(0, rgb(q, 0.34 * a * b)); d.addColorStop(1, rgb(q, 0)); g.fillStyle = d; g.fillRect(0, 0, W, H) } g.globalCompositeOperation = 'source-over' }
    const forme = (R, cx = W / 2, cy = H / 2) => { const p = new Path2D(); for (const [x, y] of CONTOUR) p.lineTo(cx + x * R, cy + y * R); p.closePath(); return p }
    const passe = (p) => lisse(p) * H * 2.5
    return {
      ombre: NUIT,
      fond(ch, k, { force, vite, bas }) {
        halo(ch, force)
        if (bas) { poussiere(ch, k, force); files(ch, force * 0.7, { vite }); ombrer(k, 0.94, NUIT); return }
        poussiere(ch, k, force); files(ch, force, { vite }); coeur(ch, force, { rx: W * 0.47, ry: H * 0.5 }); ombrer(k, 0.94 * force, NUIT)
      },
      // un drapeau pris dans les traces : la lumière y passe en arcs, au rythme du cœur
      matiere(image, h, x, y, l, b) {
        if (!image) return
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); couvrir(g, image, x, y, l, b); g.lineCap = 'round'
        const q = 0.7 + 0.3 * borne(bat(h))
        for (let i = 0; i < 12; i++) { const p = new Path2D(), s = i / 12, o = sin(h * 0.35 + i * 1.7); for (let j = 0; j <= 24; j++) { const u = j / 24; p.lineTo(x + u * l, y + b * (s * 1.3 - 0.15 + 0.2 * sin(u * 4 + i * 0.8 + h * 0.4) * (0.6 + 0.4 * o) + 0.16 * (u - 0.5))) } const e = Math.min(l, b) * (0.012 + 0.03 * (i % 3)); g.strokeStyle = i % 2 ? `rgba(6,3,12,${0.16 * q})` : `rgba(255,255,255,${0.15 * q})`; g.lineWidth = e * 3; g.stroke(p); if (i % 2 === 0) { g.strokeStyle = `rgba(255,255,255,${0.5 * q})`; g.lineWidth = max(1, e * 0.3); g.stroke(p) } }
        g.restore()
      },
      fete(ch, k) { const h = { ...ch, h: ch.h * 1.6 }; halo(h, 1, true); poussiere(h, k, 1, true); files(h, 1.2, { or: true, vite: 1 }); coeur(h, 1, { rx: W * 0.47, ry: H * 0.5, or: true, gros: 1.4 }); ombrer(k, 0.88, NUIT) },
      // le cœur bat une fois par seconde autour du chiffre
      chiffre(ch, n, f) {
        const plein = new Float32Array(48 * 27).fill(1), coup = exp(-((f - 0.06) ** 2) / 0.006) + 0.6 * exp(-((f - 0.3) ** 2) / 0.01); halo(ch, 1.3); poussiere(ch, plein, 0.8); files(ch, 0.8, { vite: 0.5 })
        if (f < 0.7) { g.globalAlpha = 1 - f / 0.7; g.strokeStyle = rgb(GAMME[n % 6]); g.lineWidth = X(6); g.stroke(forme(H * (0.5 + 0.7 * sort(f / 0.7)))); g.globalAlpha = 1 }
        coeur(ch, 1.2, { rx: H * 0.56, ry: H * 0.5, coup: coup * 1.6, gros: 1.25, plein: true }); g.fillStyle = rgb(C.chiffre); g.save(); g.shadowColor = rgb(NUIT); g.shadowBlur = X(30); ecrire(String(n), X(440), W / 2, H * 0.47, 1 + 0.1 * coup); g.restore()
      },
      sommet(x, y, l, h, m, ch) { const c = m ? [LILAS, ORANGE][m - 1] : C.or[0], q = 0.75 + 0.25 * borne(bat(ch.h)); g.globalCompositeOperation = 'lighter'; g.lineCap = 'round'; for (const [e, a, b] of [[44, 0.16, 0], [20, 0.35, 0], [7, 1, 0.75]]) { g.strokeStyle = rgb(mele(c, BLANC, b), a * q); g.lineWidth = X(e); g.beginPath(); g.moveTo(x - l / 2, y); g.lineTo(x + l / 2, y); g.stroke() } g.globalCompositeOperation = 'source-over' },
      // le passage : un cœur s'ouvre depuis le milieu, tracé à la lumière
      ouvrir(p) { return forme(max(1, passe(p)), W / 2, H * 0.5 + passe(p) * 0.12) },
      front(p) { const f = forme(max(1, passe(p)), W / 2, H * 0.5 + passe(p) * 0.12); g.lineJoin = 'round'; g.globalCompositeOperation = 'lighter'; for (const [e, c, a] of [[70, VIOLET, 0.35], [38, ROUGE, 0.5], [18, JAUNE, 0.8], [6, BLANC, 1]]) { g.strokeStyle = rgb(c, a); g.lineWidth = X(e); g.stroke(f) } g.globalCompositeOperation = 'source-over' },
    }
  })
}
