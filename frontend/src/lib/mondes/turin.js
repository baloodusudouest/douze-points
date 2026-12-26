// 1.51 : 2022 Turin : des rosaces de lignes très fines, que le son dessine et déforme ; des ronds dans l'eau d'un jardin, la nuit.
import { C } from '../habillage.js'
import { borne, couvrir, lisse, mele, monde, rgb, sort, T } from './commun.js'

export function voiles(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const BRAISE = [240, 56, 44], VERT = [159, 232, 189], ORANGE = [255, 139, 77], CREME = [255, 247, 240]
    /** Une rosace : `n` courbes fermées, chacune un peu plus tournée que la précédente. */
    function rosace(x, y, R, h, { n = 20, lobes = 7, creux = 0.2, de = 0.45, tour = 0.1, c1 = BRAISE, c2 = ORANGE, a = 0.6, e = 1.6, son = 0.03 } = {}) {
      g.lineWidth = X(e)
      for (const pair of [0, 1, 2]) {
        g.strokeStyle = rgb(mele(c1, c2, pair / 2), a); g.beginPath()
        for (let i = pair; i < n; i += 3) {
          const s = de + ((1 - de) * i) / n, ph = i * 0.1 + h * tour
          for (let q = 0; q <= 96; q++) { const b = (q / 96) * T, d = R * s * (1 + creux * Math.sin(lobes * b + ph * lobes) + son * Math.sin(b * 12 - h * 3 + i * 0.35)); if (q) g.lineTo(x + Math.cos(b) * d, y + Math.sin(b) * d); else g.moveTo(x + d, y) }
        }
        g.stroke()
      }
    }
    const ronds = (x, y, h, a, c, pas = 46, n = 22) => { g.strokeStyle = rgb(c, a); g.lineWidth = X(1.6); g.beginPath(); for (let i = 0; i < n; i++) { const d = X(((i + ((h * 0.5) % 1)) * pas)); g.moveTo(x + d, y); g.arc(x, y, d, 0, T) } g.stroke() }
    const NOEUDS = [[0.05, 0.92, 0.5, 6], [0.96, 0.1, 0.46, 8], [0.92, 0.98, 0.3, 5], [0.03, 0.05, 0.26, 7]]
    return {
      ombre: [23, 16, 38],
      fond(ch, k, { force, vite, bas }) {
        const d = g.createRadialGradient(W * 0.5, H * 0.5, 0, W * 0.5, H * 0.5, W * 0.66); d.addColorStop(0, '#2a1836'); d.addColorStop(0.6, '#3a1526'); d.addColorStop(1, '#6a1620'); g.globalAlpha = force; g.fillStyle = d; g.fillRect(0, 0, W, H); g.globalAlpha = 1
        ronds(W * 0.5, H * 0.5, ch.h * (1 + vite * 3), 0.2 * force, teinte(ch, 0.5, 0.2, BRAISE))
        NOEUDS.forEach(([x, y, z, l], i) => { if (bas && i > 1) return; const c = teinte(ch, borne(x), borne(y), [ORANGE, VERT, CREME, VERT][i]); rosace((x + 0.012 * Math.sin(ch.h * 0.3 + i)) * W, y * H, z * H * (1 + 0.05 * Math.sin(ch.h * 0.5 + i)), ch.h, { lobes: l, c1: mele(c, BRAISE, 0.45), c2: c, a: 0.62 * force * (0.5 + 0.5 * ici(k, borne(x) * W, borne(y) * H)), tour: (i % 2 ? -0.09 : 0.09) * (1 + vite * 6) }) })
        // les lignes s'effacent sous les textes
        ombrer(k, 0.94, [28, 17, 40])
      },
      // un drapeau comme une eau où un son vient de tomber : des anneaux le grossissent, des lignes fines s'en éloignent
      matiere(image, h, x, y, l, b) {
        if (!image) return
        couvrir(g, image, x, y, l, b)
        const cx = x + l / 2, cy = y + b / 2, R = Math.hypot(l, b) / 2, n = 4
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip()
        for (let i = 0; i < n; i++) { const s = ((i + ((h * 0.35) % 1)) / n) * R, e = R / n / 2, z = 1.05 + 0.02 * Math.sin(h + i), p = new Path2D(); p.arc(cx, cy, s + e, 0, T); p.arc(cx, cy, s, 0, T, true); g.save(); g.clip(p); couvrir(g, image, cx - (l * z) / 2, cy - (b * z) / 2, l * z, b * z); g.fillStyle = 'rgba(255,255,255,.06)'; g.fillRect(x, y, l, b); g.restore() }
        g.strokeStyle = 'rgba(23,14,38,.42)'; g.lineWidth = X(2.2); g.beginPath()
        for (let i = 0; i * X(28) < R; i++) { const s = X(28) * (i + ((h * 0.9) % 1)); for (let q = 0; q <= 48; q++) { const a = (q / 48) * T, d = s * (1 + 0.02 * Math.sin(8 * a + h * 1.5 + i * 0.25)); if (q) g.lineTo(cx + Math.cos(a) * d, cy + Math.sin(a) * d); else g.moveTo(cx + d, cy) } }
        g.stroke(); g.restore()
      },
      fete(ch) { for (const [x, y, z, l] of [[0.06, 0.16, 0.42, 9], [0.94, 0.16, 0.42, 9], [0.06, 0.9, 0.42, 9], [0.94, 0.9, 0.42, 9]]) rosace(x * W, y * H, z * H * (1 + 0.08 * Math.sin(ch.h * 2 + x * 5)), ch.h, { lobes: l, c1: C.or[0], c2: C.or[1], a: 0.85, tour: 0.3, e: 2.2, n: 12 }) },
      // la rosace se resserre sur le chiffre
      chiffre(ch, n, f) {
        this.fond(ch, new Float32Array(48 * 27).fill(1), { force: 0.7, vite: 0.1 * (5 - n), bas: 1 })
        const R = H * (0.62 - 0.2 * lisse(f)); rosace(W / 2, H * 0.52, R, ch.h, { n: 27, lobes: 6 + n, creux: 0.13 * (1 - 0.7 * f), de: 0.62, c1: BRAISE, c2: ORANGE, a: 0.8, tour: 0.4, son: 0.05 * (1 - f), e: 1.8 })
        g.fillStyle = '#1a1230'; g.beginPath(); g.arc(W / 2, H * 0.52, H * 0.33, 0, T); g.fill(); g.strokeStyle = rgb(VERT); g.lineWidth = X(4); g.stroke(); g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(520), W / 2, H * 0.52, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) { g.save(); g.beginPath(); g.rect(x - l / 2, y, l, h); g.clip(); rosace(x, y, l * 0.42, ch.h, { n: 12, lobes: 9, c1: m ? VERT : C.or[0], c2: CREME, a: 0.8 }); g.restore(); g.strokeStyle = rgb(m ? VERT : C.or[0]); g.lineWidth = X(5); g.beginPath(); g.moveTo(x - l / 2, y + X(3)); g.lineTo(x + l / 2, y + X(3)); g.stroke() },
      // le passage : une rosace s'ouvre depuis le centre
      ouvrir(p) { const c = new Path2D(), R = lisse(p) * W * 0.72; for (let q = 0; q <= 120; q++) { const a = (q / 120) * T, d = R * (1 + 0.12 * Math.sin(9 * a + p * 3)); c.lineTo(W / 2 + Math.cos(a) * d, H / 2 + Math.sin(a) * d) } c.closePath(); return c },
      front(p) { rosace(W / 2, H / 2, lisse(p) * W * 0.76, p * 10, { n: 9, lobes: 9, creux: 0.12, de: 0.86, c1: VERT, c2: ORANGE, a: 0.9 * Math.sin(Math.PI * borne(p)), e: 2.4, tour: 0.3 }) },
    }
  })
}
