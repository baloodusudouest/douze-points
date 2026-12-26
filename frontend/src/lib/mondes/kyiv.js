// 1.51 : 2017 Kyiv : des colliers de perles brodées qui se balancent, et roulent. Chaque perle a son motif, dessiné ici.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, monde, nouvelle, rgb, sort, T } from './commun.js'

export function perles(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const Z = 128, ROUGE = '#ff3a30', NOIR = '#0a0616', planche = []
    const motifs = [
      (c) => { for (let k = 0; k < 6; k++) c.fillRect(0, k * 24, Z, 12) }, (c) => { for (let k = 0; k < 5; k++) c.fillRect(k * 28, 0, 14, Z) },
      (c) => { for (let k = 0; k < 36; k++) if ((k + ((k / 6) | 0)) % 2) c.fillRect((k % 6) * 22, ((k / 6) | 0) * 22, 22, 22) },
      (c) => { c.lineWidth = 11; for (let k = 0; k < 7; k++) { c.beginPath(); for (let x = 0; x <= 8; x++) c.lineTo(x * 16, k * 24 + (x % 2 ? -14 : 0)); c.stroke() } },
      (c) => { c.translate(64, 64); for (let k = 0; k < 8; k++) { c.rotate(T / 8); c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(-20, -22, -14, -50, 0, -60); c.bezierCurveTo(14, -50, 20, -22, 0, 0); c.fill() } },
      (c) => { c.translate(64, 64); for (let k = 0; k < 12; k++) { c.rotate(T / 12); c.beginPath(); c.moveTo(0, 0); c.lineTo(-9, -80); c.lineTo(9, -80); c.fill() } },
      (c) => { for (let k = 0; k < 25; k++) { c.beginPath(); c.arc(16 + (k % 5) * 24, 16 + ((k / 5) | 0) * 24, 7, 0, T); c.fill() } },
      (c) => { c.translate(64, 64); c.beginPath(); for (let k = 0; k < 16; k++) { const a = (k / 16) * T, d = k % 2 ? 26 : 62; c.lineTo(Math.cos(a) * d, Math.sin(a) * d) } c.fill() },
    ]
    const relief = (c, x, y, R, fort = 1) => { const d = c.createRadialGradient(x - R * 0.36, y - R * 0.42, R * 0.06, x, y, R); d.addColorStop(0, `rgba(255,255,255,${0.62 * fort})`); d.addColorStop(0.3, `rgba(255,255,255,${0.06 * fort})`); d.addColorStop(0.68, `rgba(6,2,22,${0.1 * fort})`); d.addColorStop(1, `rgba(6,2,22,${0.74 * fort})`); c.fillStyle = d; c.beginPath(); c.arc(x, y, R, 0, T); c.fill() }
    motifs.forEach((m, i) => { const [t, c] = nouvelle(Z, Z); c.beginPath(); c.arc(64, 64, 62, 0, T); c.clip(); c.fillStyle = i % 2 ? NOIR : ROUGE; c.fillRect(0, 0, Z, Z); c.fillStyle = c.strokeStyle = i % 2 ? ROUGE : NOIR; c.save(); m(c); c.restore(); planche.push(t) })
    /** Une perle qui roule : son motif tourne, la lumière reste en haut à gauche. */
    function perle(x, y, R, i, tour, a = 1) { g.globalAlpha = a; g.save(); g.translate(x, y); g.rotate(tour); g.drawImage(planche[((i % 8) + 8) % 8], -R, -R, 2 * R, 2 * R); g.restore(); relief(g, x, y, R); g.globalAlpha = 1 }
    const r = hasard(17), pluie = Array.from({ length: 34 }, (_, i) => ({ x: r(), y: r(), r: 18 + r() * 38, v: 0.16 + r() * 0.2, i, p: r() * T }))
    // les colliers : [x0, y0, x1, y1, creux]
    const COLLIERS = [[-0.04, 0.02, 0.52, -0.03, 0.2], [0.46, -0.04, 1.05, 0.06, 0.23], [-0.05, 0.8, 0.4, 1.1, 0.07], [0.62, 1.1, 1.05, 0.78, 0.07]]
    function collier([x0, y0, x1, y1, creux], h, k, a, j, ch) {
      const bal = 0.018 * Math.sin(h * 0.8 + j * 1.9), n = 25, P = (t) => [(x0 + (x1 - x0) * t + bal * Math.sin(Math.PI * t)) * W, (y0 + (y1 - y0) * t + 4 * creux * t * (1 - t) * (1 + 0.06 * Math.sin(h * 1.6 + j))) * H]
      const la = (t) => { const [x, y] = P(t); return a * lisse((ici(k, x, y) - 0.4) * 2.2) }
      g.lineWidth = X(5); g.lineCap = 'round'
      for (let q = 0; q < 40; q++) { const z = la(q / 40); if (z < 0.05) continue; g.strokeStyle = rgb([138, 125, 255], 0.9 * z); g.beginPath(); g.moveTo(...P(q / 40)); g.lineTo(...P((q + 1) / 40)); g.stroke() }
      for (let i = 0; i < n; i++) { const t = (i + 0.5) / n, z = la(t); if (z < 0.05) continue; const [x, y] = P(t), R = X([24, 15, 34, 15][i % 4]); perle(x, y, R, i + j * 3, h * 0.5 * (i % 2 ? 1 : -1) + bal * 30, z); if (ch.sujet.propre) { g.globalAlpha = 0.55 * z; g.globalCompositeOperation = 'color'; g.fillStyle = rgb(teinte(ch, borne(x / W), borne(y / H), C.attente[0])); g.beginPath(); g.arc(x, y, R, 0, T); g.fill(); g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1 } }
    }
    // la trame d'un drapeau en perles : le relief et le noir entre elles, préparés une fois
    const D = H / 13, [trame, gt] = nouvelle(W, H)
    gt.fillStyle = '#0d0722'; gt.fillRect(0, 0, W, H); gt.globalCompositeOperation = 'destination-out'
    const rang = (f) => { for (let y = 0, j = 0; y < H + D; y += D * 0.866, j++) for (let x = j % 2 ? D / 2 : 0; x < W + D; x += D) f(x, y) }
    rang((x, y) => { gt.beginPath(); gt.arc(x, y, D * 0.49, 0, T); gt.fill() }); gt.globalCompositeOperation = 'source-over'; rang((x, y) => relief(gt, x, y, D * 0.49, 0.8))
    return {
      ombre: [16, 10, 52],
      fond(ch, k, { force, vite, bas }) {
        const d = g.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, W * 0.62); d.addColorStop(0, '#2f27a0'); d.addColorStop(0.5, '#231a78'); d.addColorStop(1, '#110b3a'); g.globalAlpha = force; g.fillStyle = d; g.fillRect(0, 0, W, H)
        g.globalAlpha = 1; g.globalCompositeOperation = 'lighter'
        for (let i = 0; i < 26; i++) { const a = (i / 26) * T + ch.h * (0.05 + vite * 0.2), e = 0.02 + 0.025 * ((i * 7) % 5) / 5; g.fillStyle = rgb([130, 110, 255], 0.13 * force); g.beginPath(); g.moveTo(W / 2 + Math.cos(a) * H * 0.12, H / 2 + Math.sin(a) * H * 0.12); g.lineTo(W / 2 + Math.cos(a - e) * W, H / 2 + Math.sin(a - e) * W); g.lineTo(W / 2 + Math.cos(a + e) * W, H / 2 + Math.sin(a + e) * W); g.fill() }
        ombrer(k, 0.6 * force, [22, 14, 74])
        COLLIERS.forEach((c, j) => { if (!bas || j < 2) collier(c, ch.h, k, force, j, ch) })
      },
      matiere(image, h, x, y, l, b) { couvrir(g, image, x + X(4) * Math.sin(h), y + X(4) * Math.cos(h * 0.8), l, b); g.drawImage(trame, 0, 0, l, b, x, y, l, b)
        // un reflet passe de perle en perle
        const p = ((h * 0.28) % 1.6) - 0.3, d = g.createLinearGradient(x + (p - 0.12) * l, y, x + (p + 0.12) * l, y + b * 0.3); d.addColorStop(0, 'rgba(255,255,255,0)'); d.addColorStop(0.5, 'rgba(255,255,255,.3)'); d.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = d; g.fillRect(x, y, l, b) },
      fete(ch, k) { for (const p of pluie) { const y = ((p.y + ch.h * p.v) % 1.25) - 0.12, z = lisse((ici(k, p.x * W, y * H) - 0.4) * 2.2); if (z > 0.05) perle(p.x * W, y * H, X(p.r), p.i, ch.h * 2 + p.p, z) } },
      // un collier autour du chiffre : ses perles tombent une à une
      chiffre(ch, n, f) {
        this.fond(ch, new Float32Array(48 * 27).fill(1), { force: 0.85, vite: 0.2, bas: 1 })
        const N = 20, R = H * 0.39, cx = W / 2, cy = H * 0.52
        g.strokeStyle = '#8a7dff'; g.lineWidth = X(6); g.beginPath(); g.arc(cx, cy, R, 0, T); g.stroke()
        for (let i = 0; i < N; i++) { const a = -Math.PI / 2 + (i / N) * T, chute = Math.max(0, f - i / N - 0.05), y = cy + Math.sin(a) * R + chute * chute * H * 6; if (y < H * 1.1) perle(cx + Math.cos(a) * R, y, X(i % 2 ? 40 : 54), i + n, a + ch.h * 0.4 + chute * 8) }
        const d = g.createRadialGradient(cx, cy, 0, cx, cy, R * 0.8); d.addColorStop(0, '#191350'); d.addColorStop(1, 'rgba(25,19,80,0)'); g.fillStyle = d; g.beginPath(); g.arc(cx, cy, R * 0.8, 0, T); g.fill()
        g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(560), cx, cy, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) { const n = m ? 7 : 9, R = l / n / 2; for (let i = 0; i < n; i++) perle(x - l / 2 + (i + 0.5) * 2 * R, y + R, R * 0.98, i + m * 2, ch.h * (i % 2 ? 0.7 : -0.7)) },
      // le passage : les perles s'allument de haut en bas, comme on enfile un collier
      ouvrir(p) { const c = new Path2D(), d = H / 7; for (let y = 0, j = 0; y < H + d; y += d * 0.8, j++) for (let x = j % 2 ? d / 2 : 0; x < W + d; x += d) { const R = d * 0.72 * sort((p * 1.7 - 0.62 * (y / H) - 0.12 * (((x * 7 + j * 13) % 5) / 5)) / 0.5); if (R > 0) { c.moveTo(x + R, y); c.arc(x, y, R, 0, T) } } return c },
    }
  })
}
