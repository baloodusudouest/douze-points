// 1.51 : 2021 Rotterdam : des rubans aux couleurs des drapeaux, tendus d'une ville à l'autre ; des lueurs traversent le violet.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, rgb, sort, T } from './commun.js'

export function lignes(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const r = hasard(21), D = [['#0b55c4', '#ffd800', '#0b55c4'], ['#12a14b', '#ffffff', '#e01b3c'], ['#ffffff', '#0b55c4', '#ffffff'], ['#e01b3c', '#ffffff', '#e01b3c'], ['#ffd800', '#12a14b', '#ffd800'], ['#e01b3c', '#ffffff', '#0b55c4'], ['#ffffff', '#e01b3c', '#ffffff'], ['#0b55c4', '#1a1a2c', '#ffffff']].map((d) => d.map((c) => [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16))))
    // les villes : des points semés, et les rubans qui les relient
    const villes = Array.from({ length: 22 }, (_, i) => { const a = (i / 22) * T + r() * 0.2, d = 0.55 + r() * 0.5; return [0.5 + Math.cos(a) * d * 0.56, 0.5 + Math.sin(a) * d * 0.62] }), centre = [0.5, 0.5]
    function ruban(x0, y0, x1, y1, d, e, a, ch, decal, h) {
      const L = Math.hypot(x1 - x0, y1 - y0) || 1, nx = (-(y1 - y0) / L) * X(e), ny = ((x1 - x0) / L) * X(e); g.lineCap = 'butt'
      d.forEach((c, i) => { g.strokeStyle = rgb(ch ? mele(c, teinte(ch, borne((x0 + x1) / 2 / W), borne((y0 + y1) / 2 / H), c), 0.45) : c, a); g.lineWidth = X(e) + 0.7; g.beginPath(); g.moveTo(x0 + nx * (i - 1), y0 + ny * (i - 1)); g.lineTo(x1 + nx * (i - 1), y1 + ny * (i - 1)); g.stroke() })
      // une lueur le parcourt
      const p = (h * 0.45 + decal) % 1.3, q = Math.max(0, p - 0.14), b = Math.min(1, p); if (q < 1) { g.globalCompositeOperation = 'lighter'; g.strokeStyle = rgb([255, 255, 255], 0.75 * a); g.lineWidth = X(e * 3.4); g.beginPath(); g.moveTo(x0 + (x1 - x0) * q, y0 + (y1 - y0) * q); g.lineTo(x0 + (x1 - x0) * b, y0 + (y1 - y0) * b); g.stroke(); g.globalCompositeOperation = 'source-over' }
    }
    const violet = (h, force) => {
      const d = g.createRadialGradient(W * 0.5, H * 0.5, 0, W * 0.5, H * 0.5, W * 0.65); d.addColorStop(0, '#3a1f8e'); d.addColorStop(1, '#150a42'); g.globalAlpha = force; g.fillStyle = d; g.fillRect(0, 0, W, H); g.globalAlpha = 1; g.globalCompositeOperation = 'lighter'
      for (let i = 0; i < 6; i++) { const a = (i / 6) * T + h * 0.09, f = g.createRadialGradient(W / 2, H / 2, H * 0.1, W / 2, H / 2, W * 0.6); f.addColorStop(0, rgb([255, 120, 150], 0)); f.addColorStop(1, rgb(i % 2 ? [255, 95, 70] : [150, 120, 255], 0.2 * force)); g.fillStyle = f; g.beginPath(); g.moveTo(W / 2, H / 2); g.lineTo(W / 2 + Math.cos(a) * W, H / 2 + Math.sin(a) * W); g.lineTo(W / 2 + Math.cos(a + 0.16) * W, H / 2 + Math.sin(a + 0.16) * W); g.fill() }
      g.globalCompositeOperation = 'source-over'
    }
    const losange = (x, y, z, c = '#ffffff', a = 1) => { g.globalAlpha = a; g.fillStyle = c; g.beginPath(); g.moveTo(x, y - z); g.lineTo(x + z, y); g.lineTo(x, y + z); g.lineTo(x - z, y); g.closePath(); g.fill(); g.globalAlpha = 1 }
    function reseau(ch, k, force, vite, or) {
      villes.forEach(([vx, vy], i) => {
        const t = 0.82 + 0.18 * Math.sin(ch.h * (0.5 + vite) + i * 1.3), x = (centre[0] + (vx - centre[0]) * t * 1.28) * W, y = (centre[1] + (vy - centre[1]) * t * 1.28) * H
        ruban(W / 2, H / 2, x, y, or ? [C.or[0], [255, 255, 255], C.or[0]] : D[i % 8], 5 + (i % 3) * 2.4, force, or ? null : ch, i * 0.37, ch.h * (1 + vite * 2))
        if (ici(k, x, y) > 0.6) { g.fillStyle = '#ffffff'; g.globalAlpha = force; g.beginPath(); g.arc(x, y, X(13), 0, T); g.fill(); g.fillStyle = '#150a42'; g.beginPath(); g.arc(x, y, X(6), 0, T); g.fill(); g.globalAlpha = 1 }
      })
    }
    const pente = Math.tan((24 * Math.PI) / 180), bandes = (n, x, y, l, b, f) => { const e = (b + l * pente) / n; for (let i = 0; i < n; i++) f(i, y - 0 + i * e, e) }
    const bande = (p, x, l, yh, e) => { p.moveTo(x, yh); p.lineTo(x + l, yh - l * pente); p.lineTo(x + l, yh - l * pente + e + 0.8); p.lineTo(x, yh + e + 0.8); p.closePath() }
    return {
      droit: true, ombre: [18, 9, 56],
      fond(ch, k, { force, vite, bas }) { violet(ch.h, force); if (bas > 0.8) return; if (bas) { for (let i = 0; i < 7; i++) ruban(-X(20), H * (0.8 + i * 0.035) + W * 0.06, W * (0.7 + 0.35 * Math.sin(ch.h * 0.4 + i)), H * (0.8 + i * 0.035) - W * 0.02, D[i], 5, force, ch, i * 0.3, ch.h); return } reseau(ch, k, force, vite); ombrer(k, 0.95, [18, 9, 56]) },
      // un drapeau en rubans de biais, qui coulissent l'un contre l'autre
      matiere(image, h, x, y, l, b) {
        if (!image) return
        const n = 14; couvrir(g, image, x, y, l, b)
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip()
        for (const s of [0, 1]) { const p = new Path2D(); bandes(n, x, y, l, b, (i, yh, e) => { if (i % 2 === s) bande(p, x, l, yh, e) }); const d = (s ? 1 : -1) * X(26) * Math.sin(h * 0.9); g.save(); g.clip(p); couvrir(g, image, x - l * 0.04 + d, y - b * 0.04 - d * pente, l * 1.08, b * 1.08); g.fillStyle = s ? 'rgba(255,255,255,.07)' : 'rgba(18,9,56,.14)'; g.fillRect(x, y, l, b); g.restore() }
        g.globalCompositeOperation = 'lighter'
        bandes(n, x, y, l, b, (i, yh, e) => { const q = ((h * 0.4 + i * 0.31) % 1.4) - 0.2; g.strokeStyle = 'rgba(255,255,255,.5)'; g.lineWidth = X(3); g.beginPath(); g.moveTo(x + l * q, yh - l * q * pente); g.lineTo(x + l * (q + 0.16), yh - l * (q + 0.16) * pente); g.stroke() })
        g.restore()
      },
      fete(ch, k) { g.save(); g.globalAlpha = 1; reseau(ch, k, 0.9, 0.8, true); g.restore() },
      // les rubans se retirent vers le centre pendant la seconde
      chiffre(ch, n, f) {
        violet(ch.h, 1); const o = 1 - lisse(f)
        for (let i = 0; i < 18; i++) { const a = (i / 18) * T + n * 0.3, d = H * 0.3 + o * W * 0.42; ruban(W / 2, H / 2, W / 2 + Math.cos(a) * d, H / 2 + Math.sin(a) * d, D[(i + n) % 8], 8, 1, null, i * 0.2, ch.h); losange(W / 2 + Math.cos(a) * d, H / 2 + Math.sin(a) * d, X(17)) }
        g.fillStyle = '#150a42'; const z = H * 0.34; g.fillRect(W / 2 - z, H * 0.52 - z, 2 * z, 2 * z); g.strokeStyle = '#ffffff'; g.lineWidth = X(8); g.strokeRect(W / 2 - z, H * 0.52 - z, 2 * z, 2 * z)
        g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(560), W / 2, H * 0.52, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h) { g.strokeStyle = '#ffffff'; g.lineWidth = X(8); g.beginPath(); g.moveTo(x - l / 2 + X(4), H); g.lineTo(x - l / 2 + X(4), y + X(4)); g.lineTo(x + l / 2 - X(4), y + X(4)); g.lineTo(x + l / 2 - X(4), H); g.stroke(); losange(x, y + X(34), X(20)) },
      // le passage : des rubans de biais arrivent des deux côtés
      ouvrir(p) { const c = new Path2D(); bandes(12, 0, 0, W, H, (i, yh, e) => { const o = sort((p * 1.4 - 0.4 * (((i * 5) % 12) / 12)) / 1); if (o <= 0) return; const l = W * o, x = i % 2 ? W - l : 0; c.moveTo(x, yh - x * pente); c.lineTo(x + l, yh - (x + l) * pente); c.lineTo(x + l, yh - (x + l) * pente + e + 0.8); c.lineTo(x, yh - x * pente + e + 0.8); c.closePath() }); return c },
    }
  })
}
