// 1.53 : 2012 Bakou : le feu. Des flammes comme des pétales montent du bas de l'écran et s'ouvrent dans les coins, sur un rouge profond
// semé de volutes ; des braises s'envolent. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, nouvelle, rgb, sort, T } from './commun.js'

export function flammes(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const { sin, cos, PI } = Math, r = hasard(12), NUIT = [40, 3, 8], ROUGE = [206, 22, 30], VIF = [244, 44, 4], ORANGE = [255, 118, 14], JAUNE = [252, 190, 8], CLAIR = [255, 240, 170]
    /** Une langue de feu : du pied (x, y) vers `a`, longue de L, large de l ; la pointe s'enroule et danse. */
    function langue(x, y, a, L, l, h, p, creux = 1) {
      const n = 13, G = [], D = [], tour = 0.55 * creux
      let px = x, py = y, b = a
      for (let i = 0; i <= n; i++) {
        const q = i / n, e = l * (q < 0.28 ? 0.45 + 0.55 * sin((q / 0.28) * PI * 0.5) : cos(((q - 0.28) / 0.72) * PI * 0.5) ** 0.85) * 0.5
        b = a + tour * (0.35 * sin(q * 3.4 - h * 2.1 + p) + 1.1 * q * q * sin(p * 3 + h * 0.5) + 0.5 * q ** 4 * 2)
        G.push([px - sin(b) * e, py + cos(b) * e]); D.push([px + sin(b) * e, py - cos(b) * e]); px += cos(b) * (L / n); py += sin(b) * (L / n)
      }
      const f = new Path2D(), t = [...G, ...D.reverse()]; f.moveTo(...t[0]); for (let i = 1; i < t.length - 1; i++) f.quadraticCurveTo(...t[i], (t[i][0] + t[i + 1][0]) / 2, (t[i][1] + t[i + 1][1]) / 2); f.closePath(); return f
    }
    /** Trois langues l'une dans l'autre : rouge, orange, jaune. */
    function flamme(ch, x, y, a, L, l, p, z, { or = false, u = null } = {}) {
      const c0 = u === null ? [ROUGE, VIF, ORANGE, JAUNE] : [ROUGE, VIF, ORANGE, JAUNE].map((c) => teinte(ch, borne(x / W), borne(y / H), c)), c = or ? [mele(C.or[0], [150, 60, 0], 0.5), C.or[0], C.or[0], C.or[1]] : c0
      for (const [k, q, i] of [[1, 1, 0], [0.74, 0.62, 1], [0.46, 0.32, 2]]) { const d = g.createLinearGradient(x, y, x + cos(a) * L * k, y + sin(a) * L * k); d.addColorStop(0, rgb(mele(c[i + 1], CLAIR, i * 0.35))); d.addColorStop(0.55, rgb(mele(c[i], c[i + 1], 0.5))); d.addColorStop(1, rgb(c[i])); g.globalAlpha = z; g.fillStyle = d; g.fill(langue(x, y, a, L * k, l * q, ch.h, p + i * 0.35)) }
      g.globalAlpha = 1
    }
    // les volutes du fond : peintes une fois
    const [volutes, gv] = nouvelle(960, 540)
    gv.lineCap = 'round'; gv.strokeStyle = rgb([255, 120, 90], 0.5)
    for (let i = 0; i < 34; i++) { const x = r() * 960, y = r() * 540, R = 24 + r() * 62, s = r() < 0.5 ? 1 : -1, a0 = r() * T; gv.lineWidth = 2 + r() * 5; gv.beginPath(); for (let q = 0; q <= 40; q++) { const u = q / 40, a = a0 + s * u * 7.4, d = R * (1 - u) ** 0.8; gv.lineTo(x + cos(a) * d, y + sin(a) * d) } gv.stroke(); gv.beginPath(); gv.moveTo(x + cos(a0) * R, y + sin(a0) * R); gv.quadraticCurveTo(x + cos(a0 - s * 0.6) * R * 1.7, y + sin(a0 - s * 0.6) * R * 1.7, x + cos(a0 - s * 1.5) * R * 2.3, y + sin(a0 - s * 1.5) * R * 2.3); gv.stroke() }
    const nuit = (ch, a) => { const c = teinte(ch, 0.5, 0.5, [150, 12, 20]), d = g.createRadialGradient(W / 2, H * 1.15, 0, W / 2, H * 1.15, W * 0.86); d.addColorStop(0, rgb(mele(c, VIF, 0.25), a)); d.addColorStop(0.5, rgb(mele(c, NUIT, 0.45), a)); d.addColorStop(1, rgb(mele(c, NUIT, 0.72), a)); g.fillStyle = d; g.fillRect(0, 0, W, H); g.globalAlpha = 0.13 * a; g.drawImage(volutes, 0, 0, W, H); g.globalAlpha = 1 }
    const BRAISES = Array.from({ length: 90 }, () => ({ x: r(), p: r(), v: 0.06 + r() * 0.12, z: 1.6 + r() * 5, s: r() * T, c: r() }))
    function braises(ch, k, a, { or = false, vite = 0 } = {}) { for (const b of BRAISES) { const t = (b.p + ch.h * b.v * (1 + vite * 2)) % 1, x = (b.x + 0.03 * sin(t * 9 + b.s)) * W, y = H * (1.04 - t * 1.1), z = a * lisse((1 - t) * 3) * (0.5 + 0.5 * sin(ch.h * 5 + b.s)) * ici(k, x, y); if (z < 0.05) continue; g.fillStyle = rgb(or ? C.or[1] : mele(ORANGE, CLAIR, b.c), z); g.beginPath(); g.ellipse(x, y, X(b.z), X(b.z) * 0.55, t * 6 + b.s, 0, T); g.fill() } }
    // le brasier du bas : plus haut dans les coins, bas sous les textes ; et les gerbes des coins
    const BAS = Array.from({ length: 21 }, (_, i) => ({ u: (i + 0.5) / 21 + (r() - 0.5) * 0.02, p: r() * T, q: 0.8 + r() * 0.4, i })).sort((a, b) => (a.i % 2) - (b.i % 2))
    function brasier(ch, a, { haut = 1, or = false } = {}) { for (const f of BAS) { const e = Math.abs(f.u - 0.5) * 2, L = H * haut * f.q * (0.2 + 0.34 * e ** 1.6) * (1 + 0.1 * sin(ch.h * 1.7 + f.p)); flamme(ch, f.u * W, H * 1.03, -PI / 2 + (f.u - 0.5) * 0.35, L, X(200), f.p, a, { or, u: f.u }) } }
    const GERBES = [[-0.01, 0.03, 0.1, 1.35, 7, 0.36], [1.01, 0.03, PI - 1.35, PI - 0.1, 7, 0.36]]
    function gerbes(ch, a, { or = false } = {}) { for (const [x, y, a0, a1, n, L] of GERBES) for (let i = 0; i < n; i++) { const p = i * 1.9 + x * 5; flamme(ch, x * W, y * H, a0 + ((i + 0.5) / n) * (a1 - a0) + 0.05 * sin(ch.h + p), H * L * (0.75 + 0.35 * sin(i * 2.3 + 1) ** 2), X(116), p, a, { or, u: 1 }) } }
    /** La fleur de feu : des pétales autour d'un cœur clair. */
    function fleur(ch, cx, cy, R, L, n, tour, a, o = {}) { for (let j = 0; j < 2; j++) for (let i = 0; i < n; i++) { const b = ((i + j * 0.5) / n) * T + tour, p = i * 2.4 + j; flamme(ch, cx + cos(b) * R, cy + sin(b) * R, b, L * (j ? 0.72 : 1) * (0.85 + 0.2 * sin(p)), L * 0.36, p, a, o) } }
    const dents = (p) => { const y = H * (1.18 - 1.4 * lisse(p)), n = 14; return Array.from({ length: n * 2 + 1 }, (_, i) => [(i / (n * 2)) * W, y + (i % 2 ? -1 : 1) * H * 0.07 * (1 + 0.5 * sin(i * 2.7 + p * 7))]) }
    return {
      ombre: NUIT,
      fond(ch, k, { force, vite, bas }) {
        nuit(ch, force); const h = { ...ch, h: ch.h * (1 + vite) }
        if (bas) { brasier(h, force, { haut: 0.42 }); braises(h, k, force); ombrer(k, 0.94, NUIT); return }
        gerbes(h, force); brasier(h, force); braises(h, k, force, { vite }); ombrer(k, 0.95 * force, NUIT)
      },
      // un drapeau éclairé par le feu : l'air chaud y fait des vagues, des langues claires montent du bas
      matiere(image, h, x, y, l, b) {
        if (!image) return
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); couvrir(g, image, x, y, l, b)
        const n = Math.max(5, Math.round(l / X(110))), L = l / n
        for (let j = 0; j < 3; j++) for (let i = -1; i <= n; i++) { const p = i * 2.1 + j * 1.3; g.fillStyle = [`rgba(40,3,8,.2)`, `rgba(255,255,255,.15)`, `rgba(255,214,120,.24)`][j]; g.fill(langue(x + (i + 0.5 + j * 0.33) * L, y + b * 1.04, -PI / 2, b * [1.05, 0.8, 0.42][j] * (0.8 + 0.25 * sin(p * 1.7)), L * [1.5, 1.05, 0.8][j], h, p, 0.8)) }
        const d = g.createLinearGradient(0, y + b, 0, y); d.addColorStop(0, 'rgba(255,170,60,.3)'); d.addColorStop(0.5, 'rgba(255,170,60,0)'); g.fillStyle = d; g.fillRect(x, y, l, b); g.restore()
      },
      fete(ch, k) { const h = { ...ch, h: ch.h * 1.5 }; gerbes(h, 1, { or: true }); brasier(h, 1, { haut: 1.15, or: true }); braises(h, k, 1, { or: true, vite: 1 }); ombrer(k, 0.88, NUIT) },
      // la fleur tourne d'un cran et s'embrase à chaque seconde
      chiffre(ch, n, f) {
        const plein = new Float32Array(48 * 27).fill(1), cx = W / 2, cy = H * 0.52, o = 1 - sort(f / 0.6), R = H * 0.25; nuit(ch, 1); braises(ch, plein, 1, { vite: 1 }); fleur(ch, cx, cy, R * 0.9, H * (0.31 + 0.12 * o), 11, ch.h * 0.08 + (5 - n) * 0.3 + sort(f / 0.4) * 0.3, 1, {})
        g.fillStyle = rgb([64, 4, 10]); g.beginPath(); g.arc(cx, cy, R, 0, T); g.fill(); g.strokeStyle = rgb(mele(JAUNE, CLAIR, 0.4)); g.lineWidth = X(7); g.stroke(); g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(400), cx, cy, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) { for (let i = 0; i < 7; i++) flamme(ch, x - l * 0.43 + (i / 6) * l * 0.86, y + X(m ? 66 : 92), -PI / 2, X(m ? 58 : 84) * (0.7 + 0.3 * sin(i * 2.2 + 1) ** 2), X(44), i * 1.7 + m, 1, { or: !m }) },
      // le passage : le feu monte et découvre l'écran suivant
      ouvrir(p) { const c = new Path2D(); c.moveTo(-2, H + 4); for (const [x, y] of dents(p)) c.lineTo(x, y); c.lineTo(W + 2, H + 4); c.closePath(); return p >= 0.995 ? (() => { const q = new Path2D(); q.rect(0, 0, W, H); return q })() : c },
      front(p) { const h = { h: p * 3, sujet: {} }, D = dents(p); D.forEach(([x, y], i) => flamme(h, x, y + H * 0.1, -PI / 2, H * (i % 2 ? 0.3 : 0.2), X(170), i * 1.9, 1)); g.globalAlpha = 1 },
    }
  })
}
