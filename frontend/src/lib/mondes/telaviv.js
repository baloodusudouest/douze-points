// 1.51 : 2019 Tel Aviv : des triangles de métal doré, cuivré, argenté tournent sur eux-mêmes ; des néons blancs, des faisceaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, rgb, sort, T } from './commun.js'

export function facettes(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const r = hasard(19), METAL = [[233, 169, 76], [217, 121, 63], [185, 194, 214], [255, 214, 138], [142, 160, 200]]
    const tris = Array.from({ length: 54 }, (_, i) => ({ x: r(), y: r(), z: 26 + r() * r() * 110, p: r() * T, v: 0.3 + r() * 0.7, c: i % 5, dx: (r() - 0.5) * 0.02, dy: -0.008 - r() * 0.02 }))
    /** Un triangle qui tourne dans l'espace : il s'amincit, présente son autre face, et accroche la lumière de face. */
    function triangle(x, y, z, tour, flip, c, a) {
      const f = Math.cos(flip), q = Math.abs(f), eclat = q ** 6, col = f > 0 ? c : mele(c, [10, 18, 50], 0.45)
      g.save(); g.translate(x, y); g.rotate(tour); g.scale(Math.max(0.04, q), 1); g.globalAlpha = a
      const P = [[0, -z], [z * 0.92, z * 0.62], [-z * 0.92, z * 0.62]], m = [0, z * 0.05], tons = [0.42, 0, -0.38]
      for (let i = 0; i < 3; i++) { const p = P[i], n = P[(i + 1) % 3], t = tons[i] + 0.35 * eclat; g.fillStyle = rgb(mele(col, t > 0 ? [255, 255, 255] : [20, 12, 30], Math.min(0.75, Math.abs(t)))); g.beginPath(); g.moveTo(...p); g.lineTo(...n); g.lineTo(...m); g.closePath(); g.fill() }
      g.restore()
    }
    function neon(points, a, part = 1, c = [207, 224, 255]) {
      const L = points.reduce((s, p, i) => s + Math.hypot(p[0] - points[(i + 1) % points.length][0], p[1] - points[(i + 1) % points.length][1]), 0)
      g.save(); g.globalCompositeOperation = 'lighter'; g.lineJoin = 'round'; g.lineCap = 'round'; if (part < 1) g.setLineDash([L * part, L])
      for (const [e, o, k] of [[26, 0.1, c], [12, 0.22, c], [4, 1, [255, 255, 255]]]) { g.strokeStyle = rgb(k, o * a); g.lineWidth = X(e); g.beginPath(); points.forEach((p, i) => (i ? g.lineTo(...p) : g.moveTo(...p))); g.closePath(); g.stroke() }
      g.restore()
    }
    const equi = (x, y, R, t = 0) => [0, 1, 2].map((i) => { const a = -Math.PI / 2 + (i / 3) * T + t; return [x + Math.cos(a) * R, y + Math.sin(a) * R] })
    // le pavage de triangles : f(tracé, x, y, numéro)
    function pavage(cote, x0, y0, l, b, f) { const h = cote * 0.866; let n = 0; for (let j = 0; j * h < b; j++) for (let i = -1; i * cote * 0.5 < l + cote; i++) { const x = x0 + i * cote * 0.5, y = y0 + j * h, haut = (i + j) % 2 === 0; f(haut ? [[x, y + h], [x + cote / 2, y], [x + cote, y + h]] : [[x, y], [x + cote, y], [x + cote / 2, y + h]], x + cote / 2, y + h / 2, n++) } }
    const voler = (ch, k, a, vite, or) => { for (const t of tris) {
      const x = (((t.x + t.dx * ch.h * (1 + vite * 6)) % 1.2) + 1.2) % 1.2 - 0.1, y = (((t.y + t.dy * ch.h * (1 + vite * 6)) % 1.24) + 1.24) % 1.24 - 0.12, z = a * lisse((ici(k, x * W, y * H) - 0.5) * 2.6)
      if (z > 0.04) triangle(x * W, y * H, X(t.z), t.p + ch.h * 0.12 * t.v, t.p + ch.h * t.v * (1 + vite), or ? mele(C.or[0], METAL[0], 0.3) : teinte(ch, borne(x), borne(y), METAL[t.c]), z)
    } }
    return {
      ombre: [5, 12, 34],
      fond(ch, k, { force, vite, bas }) {
        const d = g.createRadialGradient(W * 0.5, H * 0.4, 0, W * 0.5, H * 0.5, W * 0.7); d.addColorStop(0, '#153a78'); d.addColorStop(0.6, '#0a1c48'); d.addColorStop(1, '#050c22'); g.globalAlpha = force; g.fillStyle = d; g.fillRect(0, 0, W, H); g.globalAlpha = 1
        g.globalCompositeOperation = 'lighter'
        for (let i = 0; i < 4; i++) { const x = W * (0.1 + 0.27 * i + 0.05 * Math.sin(ch.h * 0.2 + i)), p = W * 0.16 * Math.sin(ch.h * 0.17 + i * 2.1), f = g.createLinearGradient(x, 0, x + p, H); f.addColorStop(0, rgb([150, 185, 255], 0.17 * force)); f.addColorStop(1, rgb([150, 185, 255], 0)); g.fillStyle = f; g.beginPath(); g.moveTo(x, 0); g.lineTo(x + W * 0.03, 0); g.lineTo(x + p + W * 0.16, H); g.lineTo(x + p - W * 0.06, H); g.fill() }
        if (!bas) { neon(equi(0, H * 0.16, H * 0.42, 0.1 * Math.sin(ch.h * 0.3) + 0.5), 0.75 * force); neon(equi(W, H * 0.9, H * 0.52, -0.1 * Math.sin(ch.h * 0.26)), 0.75 * force) }
        g.globalCompositeOperation = 'source-over'; ombrer(k, 0.92 * force, [8, 20, 52])
        voler(ch, k, force, vite)
      },
      // un drapeau en facettes : la lumière passe d'un triangle à l'autre
      matiere(image, h, x, y, l, b) { couvrir(g, image, x, y, l, b); g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); pavage(X(190), x, y, l, b, (p, cx, cy, n) => { const z = Math.sin(h * 1.3 - (cx * 0.004 + cy * 0.006) / (H / 1080) + (n % 3) * 1.4); g.fillStyle = z > 0 ? `rgba(255,255,255,${(z * 0.3).toFixed(3)})` : `rgba(4,8,28,${(-z * 0.36).toFixed(3)})`; g.beginPath(); g.moveTo(...p[0]); g.lineTo(...p[1]); g.lineTo(...p[2]); g.closePath(); g.fill() }); g.restore() },
      fete(ch, k) { voler({ ...ch, h: ch.h * 1.6 }, k, 1, 0.6, true) },
      // un néon en triangle s'efface pendant la seconde
      chiffre(ch, n, f) {
        this.fond(ch, new Float32Array(48 * 27).map((_, i) => (Math.abs((i % 48) - 23.5) < 13 ? 0 : 1)), { force: 0.9, vite: 0.25 * (5 - n), bas: 1 })
        const p = equi(W / 2, H * 0.62, H * 0.56), d = g.createLinearGradient(0, H * 0.06, 0, H); d.addColorStop(0, 'rgba(10,24,60,.96)'); d.addColorStop(1, 'rgba(5,12,34,.96)'); g.fillStyle = d; g.beginPath(); p.forEach((q, i) => (i ? g.lineTo(...q) : g.moveTo(...q))); g.fill()
        neon(p, 0.16); neon(p, 1, Math.max(0.004, 1 - f))
        const o = g.createLinearGradient(0, H * 0.4, 0, H * 0.86); o.addColorStop(0, '#ffe9b8'); o.addColorStop(0.5, '#e9a94c'); o.addColorStop(1, '#d9793f'); g.fillStyle = o; ecrire(String(n), X(520), W / 2, H * 0.65, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      marche: (x, y, l) => { const p = new Path2D(), d = l * 0.58; p.moveTo(x, y); p.lineTo(x + d, H + 2); p.lineTo(x - d, H + 2); p.closePath(); return p },
      sommet(x, y, l, h, m) { neon([[x, y], [x + l * 0.58, H + X(8)], [x - l * 0.58, H + X(8)]], 1, 1, m ? [207, 224, 255] : [255, 200, 120]) },
      // le passage : les triangles basculent un à un, depuis le centre
      ouvrir(p) { const c = new Path2D(); pavage(X(270), -X(135), 0, W + X(270), H + X(120), (q, cx, cy, n) => { const z = 1.04 * sort((p * 1.65 - 0.72 * (Math.hypot(cx - W / 2, cy - H / 2) / (W * 0.58)) - 0.1 * ((n * 7) % 5) / 5) / 0.4); if (z <= 0) return; q.forEach(([x, y], i) => { const a = cx + (x - cx) * z, b = cy + (y - cy) * z; if (i) c.lineTo(a, b); else c.moveTo(a, b) }); c.closePath() }); return c },
    }
  })
}
