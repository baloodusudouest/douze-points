// 1.51 : 2018 Lisbonne : le fond de l'océan. Des méduses nagent, des herbes à pointe lumineuse ondulent, des bulles montent vers les rayons du jour.
import { C } from '../habillage.js'
import { borne, hasard, lisse, mele, monde, rgb, sort, T } from './commun.js'

export function filaments(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const r = hasard(18), bulles = Array.from({ length: 110 }, () => ({ x: r(), y: r(), r: 1.5 + r() * r() * 9, v: 0.02 + r() * 0.05, p: r() * T, c: (r() * 3) | 0 }))
    const herbes = Array.from({ length: 96 }, (_, i) => ({ x: (i + r()) / 96, l: 0.07 + r() * r() * 0.19, p: r() * T, c: (r() * 3) | 0 }))
    const nages = [{ x: 0.08, y: 0.3, r: 74, p: 0 }, { x: 0.93, y: 0.62, r: 92, p: 2 }, { x: 0.8, y: 0.1, r: 46, p: 4 }, { x: 0.24, y: 0.88, r: 54, p: 1 }, { x: 0.55, y: 0.05, r: 38, p: 5 }]
    const eau = (a = 1) => { const d = g.createLinearGradient(0, 0, 0, H); d.addColorStop(0, '#0e5a8e'); d.addColorStop(0.45, '#083a68'); d.addColorStop(1, '#031a36'); g.globalAlpha = a; g.fillStyle = d; g.fillRect(0, 0, W, H); g.globalAlpha = 1 }
    function rayons(h, a) {
      g.globalCompositeOperation = 'lighter'
      for (let i = 0; i < 6; i++) { const x = W * (0.06 + i * 0.19 + 0.03 * Math.sin(h * 0.23 + i * 2)), l = W * (0.03 + 0.02 * Math.sin(h * 0.31 + i)), d = g.createLinearGradient(0, 0, 0, H * 0.85); d.addColorStop(0, rgb([150, 225, 255], 0.2 * a * (0.7 + 0.3 * Math.sin(h * 0.5 + i * 1.7)))); d.addColorStop(1, rgb([150, 225, 255], 0)); g.fillStyle = d; g.beginPath(); g.moveTo(x, 0); g.lineTo(x + l, 0); g.lineTo(x + l * 3.4 - W * 0.1, H * 0.85); g.lineTo(x - l * 1.6 - W * 0.1, H * 0.85); g.fill() }
      g.globalCompositeOperation = 'source-over'
    }
    function monter(ch, k, a, vite, or) {
      g.globalCompositeOperation = 'lighter'
      for (const b of bulles) {
        const y = 1 - ((b.y + ch.h * b.v * (1 + vite * 5)) % 1.1), x = b.x + 0.012 * Math.sin(ch.h * 0.9 + b.p), z = a * ici(k, x * W, y * H) * borne((1 - y) * 6) * (0.55 + 0.45 * Math.sin(ch.h * 2 + b.p))
        if (z < 0.04) continue
        const c = or ? C.or[b.c % 2] : teinte(ch, borne(x), borne(y), C.attente[b.c])
        g.fillStyle = rgb(c, 0.9 * z); g.beginPath(); g.arc(x * W, y * H, X(b.r * 0.55), 0, T); g.fill()
        g.strokeStyle = rgb(c, 0.4 * z); g.lineWidth = X(1.4); g.beginPath(); g.arc(x * W, y * H, X(b.r * 1.7), 0, T); g.stroke()
      }
      g.globalCompositeOperation = 'source-over'
    }
    /** Une méduse : l'ombrelle se referme et la pousse vers le haut, les filaments suivent. */
    function meduse(x, y, R, h, p, c, a) {
      const nage = Math.sin(h * 1.9 + p), l = R * (1 + 0.09 * nage), b = R * (0.86 - 0.1 * nage)
      g.save(); g.translate(x, y); g.globalAlpha = a; g.globalCompositeOperation = 'lighter'
      const halo = g.createRadialGradient(0, 0, 0, 0, 0, R * 2.1); halo.addColorStop(0, rgb(c, 0.38)); halo.addColorStop(1, rgb(c, 0)); g.fillStyle = halo; g.fillRect(-R * 2.1, -R * 2.1, R * 4.2, R * 4.2)
      g.lineCap = 'round'
      for (let i = 0; i < 9; i++) { const x0 = (i / 8 - 0.5) * 1.6 * l; g.strokeStyle = rgb(mele(c, [255, 255, 255], 0.35), 0.62); g.lineWidth = X(i % 2 ? 1.6 : 2.8); g.beginPath(); g.moveTo(x0, 0); for (let q = 1; q <= 9; q++) g.lineTo(x0 * (1 - q * 0.035) + R * 0.02 * q * Math.sin(h * 2.2 - q * 0.75 + p + i), (q / 9) * R * (1.9 + 0.5 * Math.sin(i * 2.4))); g.stroke() }
      const d = g.createLinearGradient(0, -b, 0, b * 0.2); d.addColorStop(0, rgb(mele(c, [255, 255, 255], 0.65), 0.95)); d.addColorStop(1, rgb(c, 0.5)); g.fillStyle = d
      g.beginPath(); g.moveTo(-l, 0); g.bezierCurveTo(-l, -b * 1.35, l, -b * 1.35, l, 0); for (let i = 5; i >= 0; i--) g.quadraticCurveTo(((i + 0.5) / 6 - 0.5) * 2 * l, b * 0.24, (i / 6 - 0.5) * 2 * l, 0); g.fill()
      g.restore()
    }
    const lueur = (c) => mele(c, [255, 255, 255], 0.2)
    function herbe(ch, k, a, or) {
      g.globalCompositeOperation = 'lighter'; g.lineCap = 'round'
      for (const t of herbes) {
        const v = 0.02 * Math.sin(ch.h * 0.8 + t.p + t.x * 5), x = t.x * W, x1 = (t.x + v) * W, y1 = H * (1 - t.l), z = a * ici(k, x1, y1); if (z < 0.1) continue
        const c = or ? C.or[0] : teinte(ch, t.x, 0.95, C.attente[t.c])
        g.strokeStyle = rgb(c, 0.42 * z); g.lineWidth = X(2.4); g.beginPath(); g.moveTo(x, H); g.quadraticCurveTo(x, H * (1 - t.l * 0.5), x1, y1); g.stroke()
        g.fillStyle = rgb(c, 0.2 * z); g.beginPath(); g.arc(x1, y1, X(13), 0, T); g.fill(); g.fillStyle = rgb(lueur(c), z); g.beginPath(); g.arc(x1, y1, X(4.6), 0, T); g.fill()
      }
      g.globalCompositeOperation = 'source-over'
    }
    return {
      ombre: [4, 26, 52],
      fond(ch, k, { force, vite, bas }) {
        eau(force); rayons(ch.h, force); ombrer(k, 0.6 * force, [4, 30, 60]); monter(ch, k, force, vite)
        if (!bas) nages.forEach((n, i) => { const x = (n.x + 0.025 * Math.sin(ch.h * 0.17 + n.p)) * W, y = (n.y + 0.05 * Math.sin(ch.h * 0.23 + n.p * 2)) * H, z = force * lisse((ici(k, x, y) - 0.45) * 2); if (z > 0.03) meduse(x, y, X(n.r), ch.h, n.p, teinte(ch, borne(x / W), borne(y / H), C.attente[i % 3]), z) })
        herbe(ch, k, force)
      },
      // un drapeau vu à travers l'eau : il ondule, la lumière du jour y danse
      matiere(image, h, x, y, l, b) {
        if (!image) return
        const n = Math.max(18, Math.round(b / X(22))), w = image.width, m = image.height
        g.imageSmoothingEnabled = true
        for (let i = 0; i < n; i++) { const dx = X(13) * Math.sin(i * 0.42 - h * 1.7) + X(5) * Math.sin(i * 0.9 + h * 2.3); g.drawImage(image, w * 0.02, (i * m) / n, w * 0.96, m / n, x + dx - X(20), y + (i * b) / n, l + X(40), b / n + 0.8) }
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); g.fillStyle = 'rgba(8,58,104,.16)'; g.fillRect(x, y, l, b)
        g.globalCompositeOperation = 'lighter'; g.lineWidth = X(5)
        for (let j = 0; j < 9; j++) { g.strokeStyle = `rgba(200,240,255,${(0.1 + 0.07 * Math.sin(h + j)).toFixed(3)})`; g.beginPath(); for (let q = 0; q <= 16; q++) { const u = q / 16, yy = y + b * ((j + 0.5) / 9 + 0.035 * Math.sin(u * 9 + h * 1.3 + j * 2) + 0.02 * Math.sin(u * 21 - h * 1.9 + j)); if (q) g.lineTo(x + u * l, yy); else g.moveTo(x, yy) } g.stroke() }
        g.restore()
      },
      fete(ch, k) { monter(ch, k, 1, 0.9, true); monter({ ...ch, h: ch.h + 40 }, k, 1, 0.6, true); herbe(ch, k, 1, true) },
      // le chiffre dans une bulle ; à chaque seconde elle éclate en cercles
      chiffre(ch, n, f) {
        this.fond(ch, new Float32Array(48 * 27).fill(1), { force: 0.8, vite: 0.15 * (5 - n), bas: 1 })
        const R = H * 0.38 * (0.9 + 0.1 * sort(f / 0.3)), cx = W / 2, cy = H * 0.52, d = g.createRadialGradient(cx - R * 0.35, cy - R * 0.4, R * 0.1, cx, cy, R)
        d.addColorStop(0, 'rgba(190,240,255,.5)'); d.addColorStop(0.55, 'rgba(20,90,140,.55)'); d.addColorStop(0.93, 'rgba(60,170,220,.5)'); d.addColorStop(1, 'rgba(220,250,255,.95)'); g.fillStyle = d; g.beginPath(); g.arc(cx, cy, R, 0, T); g.fill()
        g.strokeStyle = 'rgba(255,255,255,.85)'; g.lineWidth = X(9); g.lineCap = 'round'; g.beginPath(); g.arc(cx, cy, R * 0.86, Math.PI * 1.1, Math.PI * 1.38); g.stroke()
        for (let i = 0; i < 3; i++) { const z = f * 1.3 - i * 0.12; if (z <= 0 || z >= 1) continue; g.strokeStyle = rgb(C.attente[i], 0.8 * (1 - z)); g.lineWidth = X(8 * (1 - z) + 1); g.beginPath(); g.arc(cx, cy, R + z * W * 0.3, 0, T); g.stroke() }
        g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(600), cx, cy, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) { g.globalCompositeOperation = 'lighter'; g.lineCap = 'round'; for (const [e, a] of [[16, 0.2], [5, 0.95]]) { g.strokeStyle = rgb(m ? C.attente[0] : C.or[0], a); g.lineWidth = X(e); g.beginPath(); for (let q = 0; q <= 14; q++) { const u = q / 14, yy = y + X(9) + X(6) * Math.sin(u * 12 + ch.h * 2.4 + m); if (q) g.lineTo(x - l / 2 + u * l, yy); else g.moveTo(x - l / 2, yy) } g.stroke() } },
      // le passage : l'eau monte
      ouvrir(p) { const y = H * (1.08 - 1.2 * lisse(p)), c = new Path2D(); c.moveTo(0, H + 2); for (let q = 0; q <= 24; q++) c.lineTo((q / 24) * W, y + X(34) * Math.sin(q * 0.75 + p * 7)); c.lineTo(W, H + 2); c.closePath(); return c },
      front(p) { const y = H * (1.08 - 1.2 * lisse(p)); g.lineCap = 'round'; for (const [e, a] of [[30, 0.25], [8, 0.95]]) { g.strokeStyle = `rgba(216,251,255,${a})`; g.lineWidth = X(e); g.beginPath(); for (let q = 0; q <= 24; q++) { const yy = y + X(34) * Math.sin(q * 0.75 + p * 7); if (q) g.lineTo((q / 24) * W, yy); else g.moveTo(0, yy) } g.stroke() } },
    }
  })
}
