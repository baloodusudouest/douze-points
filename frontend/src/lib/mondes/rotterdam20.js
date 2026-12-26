// 1.51 : 2020 Rotterdam, la soirée jamais jouée : un éventail aux couleurs des drapeaux, qui s'ouvre et se referme.
import { C } from '../habillage.js'
import { borne, couvrir, lisse, mele, monde, rgb, sort, T } from './commun.js'

export function eventail(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    // les lames, dans l'ordre des drapeaux qui se suivent
    const LAMES = ['#ffffff', '#0b55c4', '#ffffff', '#e01b3c', '#ffd800', '#0b2a8a', '#ffffff', '#12a14b', '#f7f2e4', '#e01b3c', '#0b55c4', '#ffd800', '#1a1a24', '#e01b3c', '#ffd800', '#0b55c4', '#ffffff', '#12a14b', '#ffd800', '#e01b3c'].map((c) => [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16)))
    const R = Math.hypot(W, H) * 1.1
    /** Un éventail : `centre`, `de` à `a` (angles), `n` lames ; chaque lame respire un peu, l'une contre l'autre. */
    function ouvert(x, y, de, a, n, h, force, { r0 = 0, ray = R, ch = null, jeu = 0.35, decal = 0, or = false } = {}) {
      const pas = (a - de) / n, bord = (i) => (i <= 0 ? de : i >= n ? a : de + pas * (i + jeu * Math.sin(h * 0.7 + i * 1.7)))
      for (let i = 0; i < n; i++) {
        const u = bord(i), v = bord(i + 1); let c = or ? (i % 2 ? C.or[0] : [255, 255, 255]) : LAMES[(((i + decal) % 20) + 20) % 20]
        if (ch) { const m = (u + v) / 2; c = teinte(ch, borne((x + Math.cos(m) * H * 0.8) / W), borne((y + Math.sin(m) * H * 0.8) / H), c); c = mele(LAMES[(((i + decal) % 20) + 20) % 20], c, 0.45) }
        g.fillStyle = rgb(c, force); g.beginPath(); g.moveTo(x + Math.cos(u) * r0, y + Math.sin(u) * r0); g.lineTo(x + Math.cos(u) * ray, y + Math.sin(u) * ray); g.lineTo(x + Math.cos(v + 0.002) * ray, y + Math.sin(v + 0.002) * ray); g.lineTo(x + Math.cos(v) * r0, y + Math.sin(v) * r0); g.closePath(); g.fill()
      }
    }
    const secteur = (x, y, u, v, ray = R) => { const p = new Path2D(); p.moveTo(x, y); for (let q = 0; q <= 8; q++) { const a = u + ((v - u) * q) / 8; p.lineTo(x + Math.cos(a) * ray, y + Math.sin(a) * ray) } p.closePath(); return p }
    const bleu = (force) => { const d = g.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, W * 0.6); d.addColorStop(0, '#1420a8'); d.addColorStop(1, '#060a40'); g.globalAlpha = force; g.fillStyle = d; g.fillRect(0, 0, W, H); g.globalAlpha = 1 }
    return {
      droit: true, ombre: [8, 12, 62],
      fond(ch, k, { force, vite, bas }) {
        bleu(force)
        // deux éventails, aux coins opposés, qui s'ouvrent et se referment en se répondant
        const s = Math.sin(ch.h * (0.35 + vite)), o = 0.62 + 0.2 * s, o2 = 0.62 - 0.2 * s
        if (!bas) { ouvert(-W * 0.02, H * 1.03, -Math.PI / 2 + 0.02, -Math.PI / 2 + 0.02 + o * 1.5, 15, ch.h, force, { ch, ray: H * 0.98, r0: H * 0.1 }); ouvert(W * 1.02, -H * 0.03, Math.PI / 2 + 0.02, Math.PI / 2 + 0.02 + o2 * 1.5, 15, ch.h + 9, force, { ch, ray: H * 0.98, r0: H * 0.1, decal: 7 }) }
        else ouvert(W / 2, H * 1.5, -Math.PI * 0.86, -Math.PI * 0.14, 26, ch.h, force, { ch, ray: H * 0.98, r0: H * 0.3 })
        ombrer(k, 0.97, [8, 12, 62])
      },
      // un drapeau en lames : elles pivotent un peu, une sur deux prend la lumière
      matiere(image, h, x, y, l, b) {
        if (!image) return
        couvrir(g, image, x, y, l, b)
        const n = 22, cx = x + l / 2, cy = y + b * 1.12, ray = Math.hypot(l, b) * 1.3
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip()
        const p = new Path2D(); for (let i = 0; i < n; i += 2) { const a = -Math.PI + (Math.PI * (i + 0.3 * Math.sin(h * 0.8 + i))) / n, v = -Math.PI + (Math.PI * (i + 1 + 0.3 * Math.sin(h * 0.8 + i + 1))) / n; p.addPath(secteur(cx, cy, a, v, ray)) }
        g.save(); g.clip(p); couvrir(g, image, x - X(16) * Math.sin(h * 0.9), y - X(18), l, b + X(36)); g.restore()
        for (let i = 0; i < n; i++) { const z = Math.sin(h * 1.2 - i * 0.7), a = -Math.PI + (Math.PI * (i + 0.3 * Math.sin(h * 0.8 + i))) / n, v = -Math.PI + (Math.PI * (i + 1 + 0.3 * Math.sin(h * 0.8 + i + 1))) / n; g.fillStyle = (i % 2 ? z - 0.35 : z + 0.35) > 0 ? `rgba(255,255,255,${(0.17 * borne(z + 0.35)).toFixed(3)})` : `rgba(5,8,48,${(0.26 * borne(0.35 - z)).toFixed(3)})`; g.fill(secteur(cx, cy, a, v, ray)) }
        g.restore()
      },
      fete(ch, k) { g.save(); g.globalAlpha = 0.5; const o = 0.5 + 0.5 * lisse(0.5 + 0.5 * Math.sin(ch.h * 1.1)); ouvert(0, H, -Math.PI / 2, -Math.PI / 2 + o * 1.25, 13, ch.h, 1, { or: true, ray: H * 0.92, r0: H * 0.12 }); ouvert(W, H, -Math.PI / 2 - o * 1.25, -Math.PI / 2, 13, ch.h, 1, { or: true, ray: H * 0.92, r0: H * 0.12 }); g.restore() },
      // l'éventail se referme en une seconde
      chiffre(ch, n, f) {
        bleu(1); const o = (1 - lisse(f)) * Math.PI, c = Math.PI / 2; ouvert(W / 2, H * 1.02, -c - o, -c + o, 30, ch.h, 1, { decal: n * 3, jeu: 0.2 })
        g.fillStyle = '#060a40'; g.beginPath(); g.arc(W / 2, H * 0.52, H * 0.37, 0, T); g.fill(); g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(480), W / 2, H * 0.52, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      // des cadres emboîtés, aux couleurs des drapeaux
      sommet(x, y, l, h, m) { [[0, '#ffffff'], [13, '#0b2a8a'], [26, m ? '#0b55c4' : '#ffd800']].forEach(([d, c]) => { g.strokeStyle = c; g.lineWidth = X(13.5); g.beginPath(); g.moveTo(x - l / 2 + X(d + 7), H + 5); g.lineTo(x - l / 2 + X(d + 7), y + X(d + 7)); g.lineTo(x + l / 2 - X(d + 7), y + X(d + 7)); g.lineTo(x + l / 2 - X(d + 7), H + 5); g.stroke() }) },
      // le passage : l'éventail s'ouvre depuis le bas
      ouvrir(p) { const o = lisse(p) * Math.PI * 0.62; return secteur(W / 2, H * 1.12, -Math.PI / 2 - o, -Math.PI / 2 + o, R * 1.2) },
      front(p) { const o = lisse(p) * Math.PI * 0.62; [-1, 1].forEach((s) => [0, 1, 2, 3].forEach((i) => { const a = -Math.PI / 2 + s * (o + i * 0.028); g.fillStyle = rgb(LAMES[(i * 3 + 3) % 20]); g.fill(secteur(W / 2, H * 1.12, a, a + s * 0.029, R * 1.2)) })) },
    }
  })
}
