// 1.52 : 2016 Stockholm : les graines de lumière. Un pissenlit à l'envers : des aigrettes lumineuses arrivent de tous les bords et se posent
// une à une sur un globe qui tourne lentement, dans une nuit bleue et violette traversée de voiles. À la victoire, il souffle ses graines
// d'or. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, nouvelle, rgb, sort, T } from './commun.js'

export function graines(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const { sin, cos, PI, hypot, max } = Math, r = hasard(16)
    const TURQUOISE = [20, 200, 216], BLEU = [58, 92, 255], VIOLET = [194, 58, 240], ROSE = [255, 63, 174], BLANC = [255, 255, 255], NUIT = [5, 6, 24], FAMILLE = [TURQUOISE, BLEU, VIOLET, ROSE, BLANC, TURQUOISE, VIOLET]
    const Z = 200, aigrettes = new Map()
    /** Une aigrette vue de face : des soies fines de longueurs inégales, un point de lumière au bout, un halo. */
    function aigrette(c) {
      const cle = c.map((x) => (x / 12) | 0).join(); if (aigrettes.has(cle)) return aigrettes.get(cle)
      if (aigrettes.size > 90) aigrettes.clear()
      const [t, k] = nouvelle(Z, Z), a = hasard(7), d = k.createRadialGradient(100, 100, 0, 100, 100, 98); k.lineCap = 'round'
      d.addColorStop(0, rgb(c, 0.75)); d.addColorStop(0.25, rgb(c, 0.28)); d.addColorStop(1, rgb(c, 0)); k.fillStyle = d; k.fillRect(0, 0, Z, Z)
      for (let i = 0; i < 26; i++) { const b = (i / 26) * T, R = 62 + 30 * a(), x = 100 + cos(b) * R, y = 100 + sin(b) * R; k.strokeStyle = rgb(mele(c, BLANC, 0.45), 0.85); k.lineWidth = 2; k.beginPath(); k.moveTo(100, 100); k.quadraticCurveTo(100 + cos(b + 0.12) * R * 0.6, 100 + sin(b + 0.12) * R * 0.6, x, y); k.stroke(); k.fillStyle = rgb(mele(c, BLANC, 0.75)); k.beginPath(); k.arc(x, y, i % 2 ? 3.4 : 2.2, 0, T); k.fill() }
      k.fillStyle = rgb(BLANC); k.beginPath(); k.arc(100, 100, 7, 0, T); k.fill(); aigrettes.set(cle, t); return t
    }
    const poser = (c, x, y, R, a, tourne = 0) => { if (a < 0.03) return; g.globalAlpha = Math.min(1, a); const t = aigrette(c); if (tourne) { g.save(); g.translate(x, y); g.rotate(tourne); g.drawImage(t, -R, -R, 2 * R, 2 * R); g.restore() } else g.drawImage(t, x - R, y - R, 2 * R, 2 * R) }
    // les places sur le globe, régulières, et les graines en vol
    const N = 124, places = Array.from({ length: N }, (_, i) => { const y = 1 - (2 * (i + 0.5)) / N, q = Math.sqrt(1 - y * y), a = i * 2.39996; return { x: cos(a) * q, y, z: sin(a) * q, c: (r() * 7) | 0, p: r() } })
    const vols = Array.from({ length: 38 }, () => { const a = r() * T; return { a, b: a + (r() - 0.5) * 1.3, p: r(), v: 0.035 + r() * 0.045, z: 24 + r() * r() * 62, c: (r() * 7) | 0, s: r() * T } })
    const poussiere = Array.from({ length: 130 }, () => ({ x: r(), y: r(), z: 0.8 + r() * r() * 3.4, p: r() * T }))
    // les voiles : peints en petit, agrandis ; leur flou est gratuit
    const VL = 96, VH = 54, [voile, gv] = nouvelle(VL, VH)
    function nuit(ch, a, vite = 0) {
      const h = ch.h * (1 + vite); gv.globalCompositeOperation = 'source-over'; const d = gv.createLinearGradient(0, 0, VL, VH); d.addColorStop(0, '#0a1246'); d.addColorStop(0.55, rgb(NUIT)); d.addColorStop(1, '#260a4c'); gv.fillStyle = d; gv.fillRect(0, 0, VL, VH); gv.globalCompositeOperation = 'lighter'
      ;[[0.16, 0.24, BLEU, 0.2], [0.86, 0.72, VIOLET, 0.27], [0.8, 0.14, TURQUOISE, 0.15], [0.2, 0.88, ROSE, 0.17]].forEach(([u, v, c0, f], i) => { const x = (u + 0.09 * sin(h * 0.13 + i * 2)) * VL, y = (v + 0.09 * cos(h * 0.17 + i)) * VH, c = teinte(ch, u, v, c0); gv.save(); gv.translate(x, y); gv.rotate(0.5 * sin(h * 0.07 + i * 1.7)); gv.scale(2.1, 0.8); const b = gv.createRadialGradient(0, 0, 0, 0, 0, 25); b.addColorStop(0, rgb(c, f * 1.9)); b.addColorStop(1, rgb(c, 0)); gv.fillStyle = b; gv.fillRect(-26, -26, 52, 52); gv.restore() })
      g.globalAlpha = a; g.imageSmoothingEnabled = true; g.drawImage(voile, 0, 0, W, H); g.globalAlpha = 1
    }
    function etincelles(ch, k, a) { for (const e of poussiere) { const x = e.x * W, y = ((e.y + ch.h * 0.006 * e.z) % 1) * H, z = a * ici(k, x, y) * (0.25 + 0.75 * sin(ch.h * 1.3 + e.p) ** 2); if (z < 0.05) continue; g.fillStyle = `rgba(214,226,255,${(z * 0.8).toFixed(2)})`; g.beginPath(); g.arc(x, y, X(e.z), 0, T); g.fill() } }
    /** Le globe : chaque graine tient au cœur par sa tige ; celles de devant sont plus grandes et plus vives. */
    function globe(ch, k, a, { cx = W / 2, cy = H / 2, R = H * 0.6, taille = 78, plein = 1, or = false, tour = 0.09, loin = 0 } = {}) {
      const h = ch.h, w = h * tour, s = sin(w), c = cos(w), i = 0.38, si = sin(i), ci = cos(i), souffle = 1 + 0.022 * sin(h * 0.9)
      const L = places.map((p) => { const x = p.x * c - p.z * s, z = p.x * s + p.z * c; return { p, x, y: p.y * ci - z * si, z: p.y * si + z * ci } }).sort((u, v) => u.z - v.z)
      const d = g.createRadialGradient(cx, cy, 0, cx, cy, R * 0.9); d.addColorStop(0, rgb(or ? C.or[0] : VIOLET, 0.3 * a)); d.addColorStop(1, rgb(BLEU, 0)); g.globalAlpha = 1; g.fillStyle = d; g.fillRect(cx - R, cy - R, 2 * R, 2 * R)
      for (const { p, x, y, z } of L) {
        if (p.p > plein) continue
        const e = R * souffle * (1 + loin * (0.5 + p.p)), px = cx + x * e, py = cy + y * e, v = a * (0.1 + 0.9 * borne((z + 1) / 1.7)) * ici(k, px, py) * (1 - borne(loin * 0.8)); if (v < 0.16 * a) continue
        const q = or ? C.or[p.c % 2] : teinte(ch, borne(px / W), borne(py / H), FAMILLE[p.c])
        g.globalAlpha = v * 0.4; g.strokeStyle = rgb(mele(q, BLANC, 0.3)); g.lineWidth = X(1.7); g.beginPath(); g.moveTo(cx + x * e * 0.3, cy + y * e * 0.3); g.lineTo(px, py); g.stroke()
        poser(q, px, py, X(taille) * (0.62 + 0.38 * (z + 1) / 2), v, p.p * 6)
      }
      g.globalAlpha = 1
    }
    /** Les graines en vol : elles viennent des bords et ralentissent en se posant ; `sens` -1 : elles s'envolent. */
    function voler(ch, k, a, { cx = W / 2, cy = H / 2, R = H * 0.6, vite = 0, or = false, sens = 1, grand = 1 } = {}) {
      const M = hypot(W, H) * 0.56
      for (const v of vols) {
        const t0 = (v.p + ch.h * v.v * (1 + vite * 4)) % 1, t = sens > 0 ? t0 : 1 - t0, e = 1 - (1 - t) ** 1.7, d = M + (R - M) * e, b = v.a + (v.b - v.a) * e + 0.05 * sin(ch.h * 0.7 + v.s), x = cx + cos(b) * d * (M > R ? 1.12 : 1), y = cy + sin(b) * d, z = a * lisse(t * 7) * lisse((1 - t) * 7) * ici(k, x, y); if (z < 0.03) continue
        const c = or ? C.or[v.c % 2] : teinte(ch, borne(x / W), borne(y / H), FAMILLE[v.c]), Q = X(v.z) * grand, ux = cos(b), uy = sin(b)
        // la tige et sa graine, tournées vers le globe : on voit où elle va
        g.globalAlpha = z * 0.8; g.strokeStyle = rgb(mele(c, BLANC, 0.4)); g.lineWidth = X(2); g.lineCap = 'round'; g.beginPath(); g.moveTo(x, y); g.lineTo(x - ux * Q * 1.7, y - uy * Q * 1.7); g.stroke(); g.fillStyle = rgb(BLANC); g.beginPath(); g.ellipse(x - ux * Q * 1.8, y - uy * Q * 1.8, Q * 0.17, Q * 0.06, b, 0, T); g.fill()
        poser(c, x, y, Q, z, v.s + ch.h * 0.3)
      }
      g.globalAlpha = 1
    }
    const couronne = (c, cx, cy, R, n, z, a, tour = 0) => { for (let i = 0; i < n; i++) { const b = (i / n) * T + tour; poser(typeof c === 'function' ? c(i) : c, cx + cos(b) * R, cy + sin(b) * R, z * (i % 2 ? 0.78 : 1), a, b) } g.globalAlpha = 1 }
    return {
      ombre: NUIT,
      fond(ch, k, { force, vite, bas }) {
        nuit(ch, force, vite); etincelles(ch, k, force)
        // pendant la remontée et le podium : le globe se couche sous l'horizon, le ciel reste aux drapeaux
        if (bas) { globe(ch, k, force * 0.8, { cy: H * 1.38, R: H * 0.62, taille: 60 }); ombrer(k, 0.95, NUIT); return }
        globe(ch, k, force, {}); voler(ch, k, force, { vite }); ombrer(k, 0.95 * force, NUIT)
      },
      // un drapeau dans la lumière du globe : des rais partent du milieu, des aigrettes y sont posées en couronnes
      matiere(image, h, x, y, l, b) {
        if (!image) return
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); couvrir(g, image, x, y, l, b)
        const cx = x + l / 2, cy = y + b * 0.5, M = hypot(l, b) * 0.6, n = 40
        for (let i = 0; i < n; i++) { const a = (i / n) * T + h * 0.03, e = (T / n) * (0.16 + 0.12 * sin(i * 2.4 + h * 0.6)); g.fillStyle = i % 2 ? 'rgba(5,6,40,.2)' : 'rgba(255,255,255,.22)'; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + cos(a - e) * M, cy + sin(a - e) * M); g.lineTo(cx + cos(a + e) * M, cy + sin(a + e) * M); g.fill() }
        const petit = Math.min(l, b)
        for (let j = 1; j <= 3; j++) couronne(BLANC, cx, cy, petit * (0.2 + j * 0.2) * (1 + 0.02 * sin(h * 1.1 + j)), 8 + j * 6, petit * 0.075, 0.85, h * 0.05 * (j % 2 ? 1 : -1))
        g.restore()
      },
      // la victoire : le globe souffle ses graines, en or
      fete(ch, k) { const u = (ch.h * 0.22) % 1; globe(ch, k, 1, { or: true, loin: u * 1.5, taille: 92 }); voler(ch, k, 1, { or: true, sens: -1, vite: 1.2, R: H * 0.1, grand: 1.7 }); voler({ ...ch, h: ch.h + 9 }, k, 1, { or: true, sens: -1, vite: 1.6, R: H * 0.1, grand: 1.1 }); ombrer(k, 0.9, NUIT) },
      // à chaque seconde, la couronne d'avant s'envole et une autre se pose
      chiffre(ch, n, f) {
        const plein = new Float32Array(48 * 27).fill(1), cx = W / 2, cy = H * 0.52, R = H * 0.36, c = [TURQUOISE, ROSE, VIOLET, BLEU, TURQUOISE, ROSE], o = sort(f / 0.45); nuit(ch, 1, 1); etincelles(ch, plein, 1)
        g.strokeStyle = rgb(mele(c[n], BLANC, 0.35)); g.lineWidth = X(2.4); g.globalAlpha = 0.55; for (let i = 0; i < 44; i++) { const a = (i / 44) * T + ch.h * 0.06, q = R * (1 + 0.42 * o * (i % 2 ? 0.72 : 1)); g.beginPath(); g.moveTo(cx + cos(a) * R * 0.86, cy + sin(a) * R * 0.86); g.lineTo(cx + cos(a) * q, cy + sin(a) * q); g.stroke() }
        couronne((i) => (i % 2 ? c[n] : BLANC), cx, cy, R * (1 + 0.42 * o), 22, X(88), 0.95, ch.h * 0.06); couronne(c[n], cx, cy, R * (1 + 0.3 * o), 22, X(60), 0.9, ch.h * 0.06 + T / 44)
        if (n < 5) couronne(c[n + 1], cx, cy, R * (1.42 + 1.9 * sort(f / 0.9)), 22, X(88), 1 - borne(f / 0.75), ch.h * 0.06)
        g.fillStyle = rgb(NUIT, 0.88); g.beginPath(); g.arc(cx, cy, R * 0.93, 0, T); g.fill(); g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(520), cx, cy, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) { for (let i = 0; i <= 8; i++) poser(m ? [TURQUOISE, VIOLET][m - 1] : C.or[i % 2], x - l / 2 + (i / 8) * l, y - X(2) + X(5) * sin(ch.h * 1.6 + i), X(i % 2 ? 24 : 34), 1, i + ch.h * 0.3); g.globalAlpha = 1 },
      // le passage : une couronne d'aigrettes s'ouvre depuis le milieu
      ouvrir(p) { const c = new Path2D(); c.arc(W / 2, H / 2, max(1, sort(p) * hypot(W, H) * 0.56), 0, T); return c },
      front(p) { const R = sort(p) * hypot(W, H) * 0.56; couronne((i) => FAMILLE[i % 5], W / 2, H / 2, max(1, R), 40, X(110), 1 - 0.3 * p, p); couronne(BLANC, W / 2, H / 2, max(1, R - X(46)), 40, X(54), 0.8, p + T / 80) },
    }
  })
}
