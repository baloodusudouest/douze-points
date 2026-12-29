// 1.51 : 2022 Turin : un jardin à l'italienne vu du ciel, la nuit. Ses haies suivent les figures qu'un son dessine dans le sable ; un soleil
// brûle au centre, et chaque note y fait une onde. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, rgb, sort, T } from './commun.js'

export function voiles(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const HAIE = [44, 128, 108], BRAISE = [176, 34, 36], MENTHE = [159, 232, 189], FLEUR = [240, 56, 44], ORANGE = [255, 146, 72], CREME = [255, 244, 222], SOL = [22, 17, 42], CX = W / 2, CY = H / 2
    const r = hasard(22), eclats = Array.from({ length: 150 }, () => ({ a: r() * T, d: 0.5 + r() * 0.7, p: r() * T }))
    /** 1.67 (demande du propriétaire du 29/12/2026 : on voyait des angles) : un tracé fermé tout en courbes, par le milieu de chaque segment. */
    const courbe = (pts) => { const p = new Path2D(), n = pts.length, mi = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; p.moveTo(...mi(pts[n - 1], pts[0])); for (let i = 0; i < n; i++) p.quadraticCurveTo(...pts[i], ...mi(pts[i], pts[(i + 1) % n])); p.closePath(); return p }
    /** Le bord d'un massif : une fleur de `m` lobes ; le son la fait respirer, l'onde part du centre. */
    const bord = (R, m, creux, ph, son = 0) => { const p = [], n = m * 16; for (let q = 0; q < n; q++) { const a = (q / n) * T, d = R * (1 + creux * Math.cos(m * a + ph) + 0.22 * creux * Math.cos(2 * m * a + ph * 2) + son); p.push([Math.cos(a) * d, Math.sin(a) * d]) } return courbe(p) }
    // les parterres, du centre vers le dehors : rayon, largeur, lobes, creux ; chacun est une broderie de lignes fines qui se croisent
    const RANGS = [[0.5, 0.05, 12, 0.03, BRAISE, ORANGE], [0.61, 0.1, 8, 0.07, FLEUR, ORANGE], [0.77, 0.08, 16, 0.04, HAIE, MENTHE], [0.9, 0.12, 8, 0.075, BRAISE, FLEUR], [1.07, 0.1, 16, 0.045, FLEUR, ORANGE], [1.23, 0.1, 8, 0.05, HAIE, MENTHE]]
    function jardin(ch, h, a, { z = 1, son = 1, or = false, cx = CX, cy = CY, de = 0 } = {}) {
      g.save(); g.translate(cx, cy); g.lineJoin = 'round'
      RANGS.forEach(([R0, l, m, creux, ca, cb], i) => {
        if (i < de) return
        const lum = 0.5 + 0.5 * Math.sin(h * 1.8 - i * 1.1), v = son * 0.01 * Math.sin(h * 1.8 - i * 1.1), u = i % 2 ? 0.12 : 0.88, c1 = or ? C.or[0] : teinte(ch, u, i / 6, ca), c2 = or ? C.or[1] : teinte(ch, 1 - u, i / 6, cb), N = 9
        // le massif, un aplat sombre ; la broderie : la fleur de dedans devient celle de dehors, décalée d'un demi-lobe
        const sol = new Path2D(); sol.addPath(bord((R0 + l) * H * z, m, creux, Math.PI, v)); sol.addPath(bord(R0 * H * z, m, creux, 0, v)); g.globalAlpha = a * (or ? 0.35 : 0.42); g.fillStyle = rgb(mele(c1, SOL, 0.45)); g.fill(sol, 'evenodd')
        for (let q = 0; q <= N; q++) { const t = q / N, ph = Math.PI * t + 0.5 * Math.sin(h * 0.35 + i) * Math.sin(Math.PI * t); g.globalAlpha = a * (q === 0 || q === N ? 1 : 0.5 + 0.4 * lum); g.strokeStyle = rgb(q === 0 || q === N ? mele(c2, CREME, 0.35) : mele(c1, c2, t)); g.lineWidth = X(q === 0 || q === N ? 4 : 2.4); g.stroke(bord((R0 + l * t) * H * z, m, creux * (1 + 0.5 * Math.sin(Math.PI * t)), ph, v)) }
        // les buis, un à chaque pointe
        if (l < 0.09) return
        g.globalAlpha = a; for (const [e, c] of [[13, or ? C.or[0] : i === 5 ? MENTHE : FLEUR], [5.5, or ? CREME : ORANGE]]) { g.fillStyle = rgb(c); g.beginPath(); for (let q = 0; q < m; q++) { const b = ((q + 0.5) / m) * T, d = (R0 + l * 0.5) * H * z * (1 + v); g.moveTo(Math.cos(b) * d + X(e), Math.sin(b) * d); g.arc(Math.cos(b) * d, Math.sin(b) * d, X(e * (0.85 + 0.3 * lum)), 0, T) } g.fill() }
      })
      g.restore(); g.globalAlpha = 1
    }
    /** Le soleil : des flammes rondes en couronne, autour du texte. */
    function soleil(h, a, R = 0.4, cy = CY) {
      g.save(); g.translate(CX, cy); g.globalCompositeOperation = 'lighter'
      const d = g.createRadialGradient(0, 0, H * R * 0.4, 0, 0, H * R * 2.3); d.addColorStop(0, rgb(ORANGE, 0.75 * a)); d.addColorStop(0.35, rgb(FLEUR, 0.4 * a)); d.addColorStop(1, rgb(FLEUR, 0)); g.fillStyle = d; g.fillRect(-W, -H, 2 * W, 2 * H); g.globalCompositeOperation = 'source-over'
      const fd = g.createRadialGradient(0, 0, H * R * 0.72, 0, 0, H * R * 1.2); fd.addColorStop(0, '#ffd27a'); fd.addColorStop(0.4, rgb(ORANGE)); fd.addColorStop(0.8, rgb(FLEUR)); fd.addColorStop(1, '#8a1420')
      for (const [n, z, v, o] of [[36, 1.16, 0.04, 0.55], [36, 1.05, -0.05, 1]]) {
        const pts = [], C0 = H * R * 0.9, F = 12
        for (let q = 0; q < n * F; q++) { const i = Math.floor(q / F), c = (0.5 - 0.5 * Math.cos(((q % F) / F) * T)) ** 1.5, b = (q / (n * F)) * T + h * v, L = H * R * z * (0.97 + 0.06 * Math.sin(h * 2.4 + i * 1.9) + (i % 2 ? 0.06 : 0)), d = C0 + (L - C0) * c; pts.push([Math.cos(b) * d, Math.sin(b) * d]) }
        const p = courbe(pts); g.globalAlpha = a * o; g.fillStyle = fd; g.fill(p)
      }
      g.restore(); g.globalAlpha = 1
    }
    const sol = (a) => { const d = g.createRadialGradient(CX, CY, 0, CX, CY, W * 0.62); d.addColorStop(0, '#4a1626'); d.addColorStop(0.5, '#2a1636'); d.addColorStop(1, '#14102a'); g.globalAlpha = a; g.fillStyle = d; g.fillRect(0, 0, W, H); g.globalAlpha = 1 }
    return {
      ombre: [30, 16, 44],
      fond(ch, k, { force, vite, bas }) {
        const h = ch.h * (1 + vite * 3); sol(force)
        if (bas) { jardin(ch, h, force * 0.9, { cy: H * 1.32, de: 2 }); ombrer(k, 0.9, [24, 16, 40]); return }
        soleil(h, force * 0.95); jardin(ch, h, force)
        ombrer(k, 0.96, [40, 14, 32])
      },
      // un drapeau comme une eau où un son vient de tomber : des anneaux le grossissent, des lignes fines s'en éloignent
      matiere(image, h, x, y, l, b) {
        if (!image) return
        couvrir(g, image, x, y, l, b)
        const cx = x + l / 2, cy = y + b / 2, R = Math.hypot(l, b) / 2
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); g.translate(cx, cy)
        // les figures du son : des fleurs de sable emboîtées, une sur deux dans l'ombre
        for (let i = 9; i >= 0; i--) { const s = ((i + ((h * 0.35) % 1)) / 9) * R, m = 8 + 4 * (Math.floor(i - Math.floor(h * 0.35)) & 1), p = bord(s, m, 0.05, h * 0.3), q = bord(s + R / 18, m, 0.05, h * 0.3), c = new Path2D(); c.addPath(q); c.addPath(p); g.fillStyle = i % 2 ? 'rgba(255,250,235,.13)' : 'rgba(23,16,42,.17)'; g.fill(c, 'evenodd'); g.strokeStyle = 'rgba(23,16,42,.4)'; g.lineWidth = X(2.4); g.stroke(q) }
        g.restore()
      },
      fete(ch, k) { jardin(ch, ch.h * 1.8, 1, { or: true, son: 2, de: 1 }); g.fillStyle = rgb(C.or[1]); for (const e of eclats) { const x = CX + Math.cos(e.a) * e.d * W * 0.6, y = CY + Math.sin(e.a) * e.d * H * 0.8, z = Math.max(0, Math.sin(ch.h * 4 + e.p)); g.globalAlpha = z; g.beginPath(); g.arc(x, y, X(3 + 4 * z), 0, T); g.fill() } g.globalAlpha = 1 },
      // le chiffre au cœur du soleil ; à chaque seconde une onde traverse le jardin
      chiffre(ch, n, f) {
        sol(1); const h = ch.h * (1 + 0.1 * (5 - n)); jardin(ch, h, 1, { z: 1 + 0.1 * sort(f), son: 3 * (1 - f), cy: H * 0.52 }); soleil(h, 1, 0.45 + 0.03 * (1 - sort(f)), H * 0.52)
        const d = g.createRadialGradient(CX, H * 0.52, 0, CX, H * 0.52, H * 0.37); d.addColorStop(0, '#7a1c10'); d.addColorStop(1, '#4a0f0c'); g.fillStyle = d; g.beginPath(); g.arc(CX, H * 0.52, H * 0.365, 0, T); g.fill(); g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(560), CX, H * 0.52, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) { g.save(); g.beginPath(); g.rect(x - l / 2, y, l, h); g.clip(); g.translate(x, y); for (let i = 0; i < 4; i++) { g.strokeStyle = rgb(i % 2 ? CREME : m ? HAIE : C.or[0]); g.lineWidth = X(i % 2 ? 4 : 13); g.stroke(bord(l * (0.17 + i * 0.075), 16, 0.05, ch.h * 0.3 * (i % 2 ? 1 : -1))) } g.restore(); g.strokeStyle = rgb(m ? MENTHE : C.or[0]); g.lineWidth = X(7); g.beginPath(); g.moveTo(x - l / 2, y + X(3)); g.lineTo(x + l / 2, y + X(3)); g.stroke() },
      // le passage : une fleur s'ouvre depuis le centre
      ouvrir(p) { const c = new Path2D(); c.addPath(bord(Math.max(1, lisse(p) * W * 0.72), 8, 0.1, p * 2), { e: CX, f: CY }); return c },
      front(p) { g.save(); g.translate(CX, CY); g.globalAlpha = Math.min(1, 3 * Math.sin(Math.PI * borne(p))); [[1.02, FLEUR, 26], [1.05, ORANGE, 20], [1.08, HAIE, 30], [1.115, CREME, 6]].forEach(([z, c, e]) => { g.strokeStyle = rgb(c); g.lineWidth = X(e); g.stroke(bord(Math.max(1, lisse(p) * W * 0.72 * z), 8, 0.1, p * 2)) }); g.restore(); g.globalAlpha = 1 },
    }
  })
}
