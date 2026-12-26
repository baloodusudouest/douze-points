// 1.51 : 2027 Burgas : la houle. De larges lames de couleur partent de deux coins, roses d'un côté, vertes de l'autre, et déferlent vers la mer
// nocturne du milieu, chacune posée sur l'ombre de la suivante. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, rgb, sort, T } from './commun.js'

export function houle(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const MARINE = [12, 14, 82], NOIR = [5, 4, 40], ROSES = [[255, 34, 104], [226, 18, 116], [178, 16, 122], [122, 22, 124], [70, 24, 116], [32, 20, 100], MARINE], VERTS = [[190, 255, 118], [132, 238, 112], [78, 202, 108], [34, 150, 112], [16, 98, 112], [14, 48, 100], MARINE]
    const dans = (L, t) => { t = borne(t) * (L.length - 1); const i = Math.min(L.length - 2, Math.floor(t)); return mele(L[i], L[i + 1], t - i) }
    const r = hasard(27), ecume = Array.from({ length: 120 }, () => ({ a: r(), j: (r() * 9) | 0, z: 1.5 + r() * r() * 5, p: r() * T, c: r() > 0.5 }))
    /** Le bord d'une lame : un grand arc qui ondule ; la crête avance plus vite par endroits. */
    const front = (cx, cy, R, a0, a1, h, i) => { const p = new Path2D(), n = a1 - a0 > 3 ? 132 : 44; for (let q = 0; q <= n; q++) { const a = a0 + (a1 - a0) * (q / n), d = R * (1 + 0.035 * Math.sin(a * 5 + h * 0.7 + i * 0.35) + 0.014 * Math.sin(a * 11 - h * 0.9 + i * 0.6)); p.lineTo(cx + Math.cos(a) * d, cy + Math.sin(a) * d) } p.lineTo(cx, cy); p.closePath(); return p }
    /** Une mer : des lames de la plus lointaine à la plus proche du coin ; elles naissent dans le coin et s'éteignent au large. */
    function mer(ch, h, a, { cx, cy, a0, a1, L, portee = 1.05, n = 8, v = 0.1, or = false }) {
      const av = (h * v) % 1, tour = Math.floor(h * v)
      for (let i = n; i >= 0; i--) {
        const t = (i + av) / n, R = H * portee * (0.12 + t * 0.95), j = i - tour, c0 = or ? mele(C.or[1], C.or[0], ((j % 3) + 3) % 3 / 2) : dans(L, t * 0.86), m = (a0 + a1) / 2, c = or ? c0 : teinte(ch, borne((cx + Math.cos(m) * R) / W), borne((cy + Math.sin(m) * R) / H), c0), voir = a * borne((1.06 - t) * 5)
        if (voir < 0.02) continue
        const p = front(cx, cy, R, a0, a1, h, j), d = g.createRadialGradient(cx, cy, Math.max(1, R * 0.72), cx, cy, R * 1.03)
        d.addColorStop(0, rgb(mele(c, NOIR, or ? 0.35 : 0.62))); d.addColorStop(0.55, rgb(mele(c, NOIR, 0.16))); d.addColorStop(1, rgb(mele(c, [255, 255, 255], 0.1)))
        // son ombre sur la suivante
        g.globalAlpha = voir * 0.4; g.fillStyle = rgb(NOIR); g.translate(X(12) * Math.sign(W / 2 - cx || 1), X(12) * Math.sign(H / 2 - cy || 1)); g.fill(p); g.setTransform(1, 0, 0, 1, 0, 0)
        g.globalAlpha = voir; g.fillStyle = d; g.fill(p); g.strokeStyle = 'rgba(255,255,255,.28)'; g.lineWidth = X(2.4); g.stroke(p)
      }
      g.globalAlpha = 1
    }
    const BAS = { cx: -W * 0.05, cy: H * 1.12, a0: -Math.PI / 2 - 0.15, a1: 0.15, L: ROSES }, HAUT = { cx: W * 1.05, cy: -H * 0.12, a0: Math.PI / 2 - 0.15, a1: Math.PI + 0.15, L: VERTS }
    const nuit = (a) => { const d = g.createLinearGradient(0, H, W, 0); d.addColorStop(0, '#2a0f66'); d.addColorStop(0.5, rgb(MARINE)); d.addColorStop(1, '#0a3a5e'); g.globalAlpha = a; g.fillStyle = d; g.fillRect(0, 0, W, H); g.globalAlpha = 1 }
    function embruns(ch, k, h, a, or) {
      for (const e of ecume) { const s = e.c ? BAS : HAUT, t = (e.j + ((h * 0.1 + e.p) % 1)) / 9, R = H * 1.05 * (0.16 + t * 0.95), b = s.a0 + (s.a1 - s.a0) * e.a, x = s.cx + Math.cos(b) * R, y = s.cy + Math.sin(b) * R, z = a * (0.35 + 0.65 * Math.sin(h * 2 + e.p) ** 2) * ici(k, x, y); if (x < 0 || y < 0 || x > W || y > H || z < 0.05) continue; g.fillStyle = rgb(or ? C.or[1] : [255, 255, 255], z); g.beginPath(); g.arc(x, y, X(e.z * (or ? 1.6 : 1)), 0, T); g.fill() }
    }
    return {
      ombre: MARINE,
      fond(ch, k, { force, vite, bas }) {
        const h = ch.h * (1 + vite * 3); nuit(force)
        if (bas) { mer(ch, h, force, { cx: W * 0.5, cy: H * 2.35, a0: -Math.PI * 0.82, a1: -Math.PI * 0.18, L: [MARINE, MARINE, MARINE, ROSES[4], ROSES[3], ROSES[1], ROSES[0], ROSES[0]], portee: 1.52, n: 9 }); ombrer(k, 0.93, MARINE); return }
        mer(ch, h, force, HAUT); mer(ch, h + 3, force, BAS); embruns(ch, k, h, force); ombrer(k, 0.965, MARINE)
      },
      // un drapeau sur la houle : des lames d'ombre et de lumière le parcourent depuis un coin
      matiere(image, h, x, y, l, b) {
        if (!image) return
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); couvrir(g, image, x, y, l, b)
        const cx = x - l * 0.05, cy = y + b * 1.12, M = Math.hypot(l, b) * 1.12, n = 7, av = (h * 0.16) % 1, tour = Math.floor(h * 0.16)
        for (let i = n; i >= 0; i--) { const R = M * ((i + av) / n) + 1, p = front(cx, cy, R, -Math.PI / 2 - 0.2, 0.2, h, i - tour), d = g.createRadialGradient(cx, cy, Math.max(0, R - M / n), cx, cy, R * 1.03); d.addColorStop(0, 'rgba(5,4,60,.34)'); d.addColorStop(0.45, 'rgba(5,4,60,0)'); d.addColorStop(0.9, 'rgba(255,255,255,.2)'); d.addColorStop(1, 'rgba(255,255,255,.04)'); const bague = new Path2D(p); if (i) bague.addPath(front(cx, cy, Math.max(1, R - M / n), -Math.PI / 2 - 0.2, 0.2, h, i - tour - 1)); g.fillStyle = d; g.fill(bague, 'evenodd') }
        g.restore()
      },
      fete(ch, k) { const o = { portee: 0.62, n: 5, v: 0.32, or: true }; mer(ch, ch.h, 1, { ...BAS, ...o }); mer(ch, ch.h + 2, 1, { ...HAUT, ...o }); embruns(ch, k, ch.h * 2.5, 1, true) },
      // les lames convergent sur le chiffre ; la couleur change de rive à chaque seconde
      chiffre(ch, n, f) {
        const L = n % 2 ? ROSES : VERTS, N = 9, cx = W / 2, cy = H * 0.52, h = ch.h * 1.6; g.fillStyle = rgb(mele(L[0], [255, 255, 255], 0.08)); g.fillRect(0, 0, W, H)
        for (let i = 0; i < N; i++) { const R = H * (1.12 - 0.088 * (i + sort(f))), c = dans(L, (i + 1) / N), p = front(cx, cy, R, 0, T, h, i), d = g.createRadialGradient(cx, cy, R * 0.78, cx, cy, R * 1.03); d.addColorStop(0, rgb(mele(c, NOIR, 0.1))); d.addColorStop(1, rgb(mele(c, [255, 255, 255], 0.14))); g.globalAlpha = 0.35; g.fillStyle = rgb(NOIR); g.translate(0, X(10)); g.fill(p); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.fillStyle = d; g.fill(p) }
        g.fillStyle = rgb(MARINE); g.fill(front(cx, cy, H * 0.345, 0, T, h, N)); g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(540), cx, cy, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) {
        const L = m ? (m === 1 ? VERTS : ROSES) : [C.or[1], C.or[0], [226, 120, 20], [226, 120, 20]]
        g.save(); g.beginPath(); g.rect(x - l / 2, y, l, h); g.clip()
        for (let i = 2; i >= 0; i--) { g.fillStyle = rgb(L[i]); g.beginPath(); g.moveTo(x - l / 2, y - 2); for (let q = 0; q <= 20; q++) g.lineTo(x - l / 2 + (q / 20) * l, y + X(16 + i * 17) + X(7) * Math.sin((q / 20) * 9 + ch.h * 1.8 + i * 0.9)); g.lineTo(x + l / 2, y - 2); g.fill() }
        g.restore()
      },
      // le passage : une lame part du coin et recouvre tout
      ouvrir(p) { return front(BAS.cx, BAS.cy, Math.max(1, lisse(p) * Math.hypot(W, H) * 1.3), -Math.PI / 2 - 0.3, 0.3, p * 4, 1) },
      front(p) {
        const R = lisse(p) * Math.hypot(W, H) * 1.3
        ;[...ROSES.slice(0, 4), ...VERTS.slice(0, 2)].reverse().forEach((c, i, l) => { const e = X(34), q = l.length - 1 - i, a = new Path2D(front(BAS.cx, BAS.cy, Math.max(1, R + e * (q + 1)), -Math.PI / 2 - 0.3, 0.3, p * 4, 1 + q * 0.25)); a.addPath(front(BAS.cx, BAS.cy, Math.max(1, R + e * q), -Math.PI / 2 - 0.3, 0.3, p * 4, 1 + Math.max(0, q - 1) * 0.25)); g.fillStyle = rgb(c); g.fill(a, 'evenodd') })
      },
    }
  })
}
