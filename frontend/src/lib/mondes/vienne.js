// 1.51 : 2026 Vienne : des feuillets empilés, comme les tranches d'un livre, qui changent de couleur en ondulant (indigo, magenta, turquoise) ;
// une architecture d'or, façon croquis, qui se trace et s'efface ; une feuille blanche et un grand arc de lumière. Dessins originaux.
import { C } from '../habillage.js'
import { borne, courbe, couvrir, encadrer, fenetre, hasard, lisse, mele, monde, rgb, sansTextes, sort, T } from './commun.js'

export function trainees(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const MAGENTA = [232, 18, 96], CORAIL = [255, 92, 78], VIOLET = [106, 28, 190], INDIGO = [24, 14, 118], BLEU = [40, 92, 220], TURQUOISE = [0, 190, 186], CREME = [255, 246, 232], OR = [255, 196, 92]
    const GAMME = [MAGENTA, [255, 48, 110], VIOLET, INDIGO, BLEU, TURQUOISE, BLEU, VIOLET], gamme = (t) => { t = (((t % 1) + 1) % 1) * GAMME.length; const i = Math.floor(t); return mele(GAMME[i], GAMME[(i + 1) % GAMME.length], t - i) }
    function salle(force) {
      g.globalAlpha = force; const d = g.createLinearGradient(0, H, W, 0); d.addColorStop(0, '#2c0a80'); d.addColorStop(0.42, '#070038'); d.addColorStop(0.7, '#04043c'); d.addColorStop(1, '#006e7c'); g.fillStyle = d; g.fillRect(0, 0, W, H)
      g.globalAlpha = 1
    }
    /** Des feuillets : `n` tranches qui se suivent, chacune un peu plus loin que la précédente ; une ombre, une arête claire. */
    function feuillets(ch, h, { n = 34, de, vers, ampl = 0.07, ton = 0, a = 1, pas = 0.013, or = false }) {
      const e = X(30)
      g.lineCap = 'butt'
      for (let i = 0; i < n; i++) {
        const t = i / n, p = t * 2.6 + h * 0.35, P = (q) => { const u = de[0] + (vers[0] - de[0]) * q, v = de[1] + (vers[1] - de[1]) * q; return [(u + pas * i * 0.6 + ampl * 0.7 * Math.sin(q * 4.2 + p)) * W, (v + pas * i + ampl * Math.sin(q * 5.6 - p)) * H] }
        const c0 = or ? mele(C.or[0], C.or[1], 0.5 + 0.5 * Math.sin(i * 0.5 + h)) : teinte(ch, borne(P(0.5)[0] / W), borne(P(0.5)[1] / H), gamme(ton + t * 0.75 + h * 0.03)), jour = 0.5 + 0.5 * Math.sin(i * 0.36 + h * 0.8), c = mele(mele(c0, [8, 0, 50], 0.62), c0, jour)
        const trace = new Path2D(); for (let q = 0; q <= 52; q++) { const [x, y] = P(q / 52); if (q) trace.lineTo(x, y); else trace.moveTo(x, y) }
        g.globalAlpha = a; g.strokeStyle = rgb(c); g.lineWidth = e; g.stroke(trace)
        g.translate(0, -e * 0.42); g.strokeStyle = rgb(mele(c, [255, 255, 255], 0.32), 0.55 * a); g.lineWidth = X(2.2); g.stroke(trace); g.translate(0, e * 0.42)
      }
      g.globalAlpha = 1
    }
    // l'architecture d'or : des montants et des traverses, jamais tout à fait droits, qui dépassent aux croisements
    const r = hasard(26), traits = Array.from({ length: 46 }, (_, i) => { const g0 = i % 2, m = r() < 0.72; return { droite: g0, m, x: (g0 ? 1 - r() * 0.21 : r() * 0.21), y: r(), l: m ? 0.34 + r() * 0.6 : 0.09 + r() * 0.17, inc: (r() - 0.5) * (m ? 0.012 : 0.02), p: r() * T, v: 0.12 + r() * 0.2, e: 1.4 + r() * 2.4 } })
    function construction(k, h, a, vite = 0) {
      g.globalCompositeOperation = 'lighter'; g.lineCap = 'round'
      for (const t of traits) {
        const f = borne(0.5 + 0.75 * Math.sin(h * t.v * (1 + vite * 4) + t.p)); if (f < 0.03) continue
        const [x0, y0, x1, y1] = t.m ? [t.x, t.y - t.l / 2, t.x + t.inc, t.y - t.l / 2 + t.l * f] : [t.x - t.l / 2, t.y, t.x - t.l / 2 + t.l * f, t.y + t.inc], z = a * lisse((ici(k, ((x0 + x1) / 2) * W, ((y0 + y1) / 2) * H) - 0.3) * 1.6); if (z < 0.04) continue
        for (const [l, o, c] of [[9, 0.12, OR], [1, 0.95, mele(OR, CREME, 0.35)]]) { g.strokeStyle = rgb(c, o * z); g.lineWidth = X(t.e * l); g.beginPath(); g.moveTo(x0 * W, y0 * H); g.lineTo(x1 * W, y1 * H); g.stroke() }
      }
      g.globalCompositeOperation = 'source-over'
    }
    /** Des strates : des contours emboîtés, du dehors au dedans, chacun sa couleur et son ombre, comme la tranche d'un livre rond. */
    function strates(ch, h, { n = 26, R0, pas, cx = W / 2, cy = H / 2, et = 1.12, ton = 0, nuit: noir = 0, a = 1, creux = 1, photo = null }) {
      g.save(); g.translate(cx, cy); g.globalAlpha = a
      for (let i = n; i >= 0; i--) {
        const R = R0 + i * pas, pts = []; for (let q = 0; q < 90; q++) { const b = (q / 90) * T, d = R * (1 + creux * (0.07 * Math.sin(3 * b + i * 0.13 + h * 0.8) + 0.03 * Math.sin(5 * b - h))); pts.push([Math.cos(b) * d * et, Math.sin(b) * d]) } const p = courbe(pts)
        const u = i / n, c0 = gamme(u * 0.8 + ton), c = mele(teinte(ch, borne(0.5 + 0.4 * Math.sin(i)), u, c0), [14, 4, 78], borne(noir + 0.42 + 0.4 * Math.sin(i * 0.5 - h * 1.4)))
        g.fillStyle = i ? rgb(c) : rgb([10, 2, 56]); g.fill(p)
        if (!i && photo) encadrer(g, photo, p, 0, 0, 2 * R * et * 1.08, 2 * R * 1.08, [10, 2, 56])
        g.strokeStyle = 'rgba(255,255,255,.22)'; g.lineWidth = X(2); g.stroke(p)
      }
      g.restore(); g.globalAlpha = 1
    }
    /** Une feuille : des contours emboîtés, blanche au cœur, sa nervure. */
    function feuille(x, y, z, tour, h, a, or) {
      g.save(); g.translate(x, y); g.rotate(tour + 0.05 * Math.sin(h * 0.6 + x)); g.scale(z / 100, z / 100); g.globalAlpha = a
      const gam = or ? [[176, 104, 20], [214, 138, 36], C.or[0], [255, 214, 130], [255, 238, 196], [255, 252, 240]] : [VIOLET, MAGENTA, CORAIL, [255, 176, 150], [255, 226, 210], [255, 255, 255]]
      gam.forEach((c, i) => { const q = 1 - i * 0.13, l = 29 * q, p = new Path2D(); p.moveTo(0, 0); p.bezierCurveTo(l * 1.35, -30 * q, l * 1.1, -76 * q, 14, -128 * (1 - i * 0.075)); p.bezierCurveTo(-l * 0.75, -92 * q, -l * 1.25, -34 * q, 0, 0); g.fillStyle = rgb(c); g.fill(p); g.strokeStyle = 'rgba(255,255,255,.5)'; g.lineWidth = 0.7; g.stroke(p) })
      g.strokeStyle = or ? '#b87416' : rgb(CORAIL); g.lineWidth = 1.3; g.lineCap = 'round'; g.beginPath(); g.moveTo(0, 14); g.quadraticCurveTo(-4, -44, 6, -92); g.stroke(); g.restore(); g.globalAlpha = 1
    }
    function arc(h, a, y = 1.1) {
      g.globalCompositeOperation = 'lighter'; g.lineCap = 'round'
      for (const [l, o, c] of [[34, 0.09, [170, 200, 255]], [13, 0.2, [215, 230, 255]], [5, 0.95, [255, 255, 255]]]) { g.strokeStyle = rgb(c, o * a); g.lineWidth = X(l); g.beginPath(); g.ellipse(W * 0.5, H * y, W * (0.62 + 0.012 * Math.sin(h * 0.5)), H * 0.3, 0, Math.PI, T); g.stroke() }
      for (let i = 0; i < 40; i++) { const b = Math.PI * (1 + (i + 0.5) / 40), f = 0.5 + 0.5 * Math.sin(h * 2 - i * 0.45); g.fillStyle = rgb(CREME, a * (0.25 + 0.75 * f)); g.beginPath(); g.arc(W * 0.5 + Math.cos(b) * W * 0.64, H * y + Math.sin(b) * H * 0.325, X(3.6), 0, T); g.fill() }
      g.globalCompositeOperation = 'source-over'
    }
    // 1.67 : le creux des strates s'ouvre à la taille des textes ; ses bords ondulent de 13 % au plus
    const ouverture = fenetre(W, H, { base: { rx: 0.35, ry: 0.36 }, photo: { rx: 0.42, ry: 0.35, cy: 0.4 }, bord: 0.86, large: 0.56, haute: 0.53 })
    return {
      ombre: [10, 2, 56],
      fond(ch, k, { force, vite, bas }) {
        const h = ch.h * (1 + vite * 2); salle(force)
        if (bas) { feuillets(ch, h, { n: 16, de: [-0.1, 0.86], vers: [1.1, 0.92], ampl: 0.04, a: force }); arc(h, force * 0.8, 1.12); ombrer(k, 0.96, [10, 2, 56]); return }
        const o = ouverture(ch)
        strates(ch, h * 0.6, { R0: o.ry, pas: H * 0.028, et: o.rx / o.ry, cy: o.cy, photo: ch.serti, ton: h * 0.02, nuit: -0.1, a: force, creux: 1.3 }); construction(sansTextes(ch.trous), h, force, vite); ombrer(k, 0.97, [10, 2, 56])
        feuille(W * 0.955, H * 1.03, H * 0.25, -0.42, h, force); feuille(W * 0.9, H * 1.04, H * 0.15, -1.02, h + 2, force); feuille(W * 0.045, -H * 0.03, H * 0.22, Math.PI - 0.42, h + 4, force); feuille(W * 0.1, -H * 0.04, H * 0.13, Math.PI - 1.02, h + 6, force)
      },
      // un drapeau sur des feuillets : des tranches qui ondulent, une arête claire, une arête sombre
      matiere(image, h, x, y, l, b) {
        if (!image) return
        const n = Math.max(10, Math.round(l / X(58))), w = image.width, m = image.height, e = l / n
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); couvrir(g, image, x, y, l, b)
        for (let i = 0; i < n + 1; i++) {
          const o = (q) => x + (i + 0.55 * Math.sin((q / 12) * 3.6 + i * 0.16 + h * 0.8)) * e, p = new Path2D(), jour = Math.sin(i * 0.55 - h * 1.1)
          for (let q = 0; q <= 12; q++) p.lineTo(o(q), y + (q / 12) * b); for (let q = 12; q >= 0; q--) p.lineTo(o(q) + e + 1, y + (q / 12) * b); p.closePath()
          g.fillStyle = jour > 0 ? `rgba(255,255,255,${(0.2 * jour).toFixed(3)})` : `rgba(12,0,60,${(-0.34 * jour).toFixed(3)})`; g.fill(p)
          g.strokeStyle = 'rgba(255,255,255,.3)'; g.lineWidth = X(2); g.beginPath(); for (let q = 0; q <= 12; q++) g.lineTo(o(q), y + (q / 12) * b); g.stroke()
        }
        g.restore()
      },
      fete(ch, k) { construction(new Float32Array(k.length).fill(1), ch.h, 1, 1); for (const [x, y, t] of [[0.02, 1.03, 0.5], [0.09, 1.05, 0.1], [0.98, 1.03, -0.5], [0.91, 1.05, -0.1], [0.02, -0.03, Math.PI - 0.5], [0.09, -0.05, Math.PI - 0.1], [0.98, -0.03, Math.PI + 0.5], [0.91, -0.05, Math.PI + 0.1]]) feuille(x * W, y * H, H * 0.3, t, ch.h * 2, 1, true) },
      // les feuillets se resserrent autour du chiffre, chacun d'une couleur
      chiffre(ch, n, f) {
        salle(1); strates(ch, ch.h, { R0: H * 0.36, pas: H * 0.032 * (1 + 0.9 * (1 - sort(f))), cy: H * 0.52, ton: n * 0.17 }); g.fillStyle = 'rgba(10,2,56,.92)'; g.beginPath(); g.ellipse(W / 2, H * 0.52, H * 0.385, H * 0.345, 0, 0, T); g.fill()
        const d = g.createLinearGradient(0, H * 0.2, 0, H * 0.85); d.addColorStop(0, '#ffffff'); d.addColorStop(1, '#ffc45a'); g.fillStyle = d; ecrire(String(n), X(620), W / 2, H * 0.52, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) {
        g.globalCompositeOperation = 'lighter'; const c = m ? [225, 236, 255] : C.or[0]
        for (const [e, o] of [[26, 0.16], [6, 1]]) { g.strokeStyle = rgb(c, o); g.lineWidth = X(e); g.beginPath(); g.moveTo(x - l / 2, y + X(4)); g.lineTo(x + l / 2, y + X(4)); g.stroke() }
        for (let i = 0; i < 9; i++) { const u = x - l / 2 + ((i + 0.5) / 9) * l, b = X(120 + 90 * Math.sin(i * 2.1 + ch.h * 0.8 + m)); g.strokeStyle = rgb(OR, 0.7); g.lineWidth = X(2); g.beginPath(); g.moveTo(u, y); g.lineTo(u + X(3), y + b); g.stroke() }
      },
      // le passage : la pile de feuillets se rabat, de gauche à droite
      ouvrir(p) { const c = new Path2D(), x = -0.35 + 1.7 * lisse(p); c.moveTo(-W, -9); for (let q = 0; q <= 24; q++) c.lineTo((x + 0.2 * (1 - q / 24) - 0.1 + 0.05 * Math.sin((q / 24) * 5 + p * 4)) * W, (q / 24) * H); c.lineTo(-W, H + 9); c.closePath(); return c },
      front(p) {
        const x = -0.35 + 1.7 * lisse(p), e = X(26)
        for (let i = 11; i >= 0; i--) { g.strokeStyle = rgb(gamme(i / 12 + p * 0.4)); g.lineWidth = e; g.beginPath(); for (let q = -1; q <= 25; q++) g.lineTo((x + 0.2 * (1 - q / 24) - 0.1 + 0.05 * Math.sin((q / 24) * 5 + p * 4)) * W + (i + 0.3) * e * 0.86 * (1 + 0.25 * Math.sin(q * 0.3 + i * 0.2)), (q / 24) * H); g.stroke() }
      },
    }
  })
}
