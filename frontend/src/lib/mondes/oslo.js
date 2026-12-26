// 1.53 : 2010 Oslo : les sphères. De grosses perles blanches, roses et dorées flottent dans le noir ; autour d'elles, une foule de petites
// billes se rassemble et se disperse, comme des gens qui se retrouvent. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, nouvelle, rgb, sort, T } from './commun.js'

export function spheres(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const { sin, cos, max, hypot, PI } = Math, r = hasard(10), BLANC = [255, 255, 255], NUIT = [6, 5, 8]
    const PERLE = [236, 234, 240], ROSE = [232, 32, 152], OR = [214, 168, 62], JAIS = [74, 70, 82], FAMILLE = [PERLE, ROSE, PERLE, OR, JAIS]
    // une sphère : son reflet en haut à gauche, son ombre en bas, un liseré de lumière ; peinte une fois par couleur
    const Z = 256, faites = new Map()
    function sphere(c) {
      const cle = c.map((x) => (x / 14) | 0).join(); if (faites.has(cle)) return faites.get(cle)
      if (faites.size > 120) faites.clear()
      const [t, k] = nouvelle(Z, Z), d = k.createRadialGradient(92, 80, 4, 128, 128, 124); d.addColorStop(0, rgb(mele(c, BLANC, 0.9))); d.addColorStop(0.32, rgb(mele(c, BLANC, 0.28))); d.addColorStop(0.68, rgb(c)); d.addColorStop(0.93, rgb(mele(c, NUIT, 0.62))); d.addColorStop(1, rgb(mele(c, NUIT, 0.4)))
      k.fillStyle = d; k.beginPath(); k.arc(128, 128, 123, 0, T); k.fill()
      const b = k.createRadialGradient(150, 206, 0, 150, 206, 86); b.addColorStop(0, rgb(mele(c, BLANC, 0.6), 0.5)); b.addColorStop(1, rgb(c, 0)); k.fillStyle = b; k.beginPath(); k.arc(128, 128, 121, 0, T); k.fill()
      faites.set(cle, t); return t
    }
    const poser = (c, x, y, R, a) => { g.globalAlpha = a; g.drawImage(sphere(c), x - R, y - R, 2 * R, 2 * R) }
    // les grosses : leur place, leur taille ; les petites : leur tour autour des textes
    const GROSSES = [[0.07, 0.2, 190, 0], [0.2, 0.02, 105, 1], [0.155, 0.46, 64, 3], [0.015, 0.62, 120, 1], [0.12, 0.9, 175, 2], [0.29, 0.99, 78, 3], [0.94, 0.8, 205, 0], [0.8, 0.97, 112, 1], [0.86, 0.56, 58, 3], [0.985, 0.42, 128, 1], [0.9, 0.12, 160, 4], [0.76, 0.03, 88, 0], [0.5, -0.02, 70, 1], [0.52, 1.02, 82, 0], [0.38, 0.03, 46, 3], [0.66, 0.99, 50, 3]].map(([x, y, R, c]) => ({ x, y, R, c, p: r() * T, v: 0.25 + r() * 0.3 })).sort((a, b) => a.R - b.R)
    const FOULE = Array.from({ length: 520 }, () => { const e = r() + r() + r() - 1.5; return { a: r() * T, e: e * 0.5, z: 2.4 + 11 * r() ** 3, c: (r() * 5) | 0, p: r() * T, v: 0.02 + r() * 0.05 } })
    function foule(ch, k, a, { cx = W / 2, cy = H / 2, rx = W * 0.4, ry = H * 0.39, large = 1, vite = 0, or = false } = {}) {
      for (const b of FOULE) {
        const t = b.a + ch.h * b.v * (1 + vite * 6), s = 1 + b.e * large * (0.75 + 0.45 * sin(ch.h * 0.35 + b.a * 2)), x = cx + cos(t) * rx * s, y = cy + sin(t) * ry * s, z = a * ici(k, x, y); if (z < 0.05 || x < -20 || x > W + 20 || y < -20 || y > H + 20) continue
        poser(or ? C.or[b.c % 2] : teinte(ch, borne(x / W), borne(y / H), FAMILLE[b.c]), x, y, X(b.z) * (0.85 + 0.25 * sin(ch.h * 1.3 + b.p)), z)
      }
      g.globalAlpha = 1
    }
    function grosses(ch, a, { vite = 0, or = false } = {}) {
      for (const b of GROSSES) { const h = ch.h * b.v * (1 + vite * 2), x = (b.x + 0.012 * sin(h + b.p)) * W, y = (b.y + 0.03 * cos(h * 0.8 + b.p)) * H; poser(or ? mele(C.or[b.c % 2], C.or[0], 0.3) : teinte(ch, borne(b.x), borne(b.y), FAMILLE[b.c]), x, y, X(b.R) * (1 + 0.03 * sin(h * 2)), a) }
      g.globalAlpha = 1
    }
    const lueurs = (ch, a) => { g.globalCompositeOperation = 'lighter'; for (const [x, y, c] of [[0.06, 0.3, PERLE], [0.02, 0.8, ROSE], [0.96, 0.7, PERLE], [0.96, 0.25, ROSE], [0.5, 1.05, OR]]) { const q = teinte(ch, borne(x), borne(y), c), d = g.createRadialGradient(x * W, y * H, 0, x * W, y * H, H * 0.55); d.addColorStop(0, rgb(q, 0.2 * a)); d.addColorStop(1, rgb(q, 0)); g.fillStyle = d; g.fillRect(0, 0, W, H) } g.globalCompositeOperation = 'source-over' }
    // un drapeau vu à travers des bulles : la même place pour toutes les images
    const BULLES = Array.from({ length: 34 }, () => ({ x: r(), y: r(), R: 0.09 + 0.2 * r() ** 2, p: r() * T })).sort((a, b) => b.R - a.R)
    const rond = (x, y, R) => { const p = new Path2D(); p.arc(x, y, max(1, R), 0, T); return p }
    return {
      ombre: NUIT,
      fond(ch, k, { force, vite, bas }) {
        lueurs(ch, force)
        if (bas) { for (let i = 0; i < 26; i++) { const x = ((i + 0.5) / 26) * W, b = FOULE[i]; poser(teinte(ch, x / W, 1, FAMILLE[b.c]), x, H * 1.01 + X(14) * sin(ch.h * 0.7 + b.p), X(30 + b.z * 4), force) } g.globalAlpha = 1; ombrer(k, 0.92, NUIT); return }
        foule(ch, k, force, { vite }); grosses(ch, force, { vite }); ombrer(k, 0.95 * force, NUIT)
      },
      matiere(image, h, x, y, l, b) {
        if (!image) return
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); couvrir(g, image, x, y, l, b); const m = Math.min(l, b)
        for (const u of BULLES) {
          const R = u.R * m * 1.25, cx = x + (((u.x + h * 0.006) % 1.2) - 0.1) * l, cy = y + (u.y + 0.03 * sin(h * 0.5 + u.p)) * b, d = g.createRadialGradient(cx - R * 0.34, cy - R * 0.4, R * 0.04, cx, cy, R)
          d.addColorStop(0, 'rgba(255,255,255,.7)'); d.addColorStop(0.3, 'rgba(255,255,255,.2)'); d.addColorStop(0.7, 'rgba(255,255,255,.02)'); d.addColorStop(0.92, 'rgba(6,5,8,.3)'); d.addColorStop(1, 'rgba(255,255,255,.4)'); g.fillStyle = d; g.beginPath(); g.arc(cx, cy, R, 0, T); g.fill()
        }
        g.restore()
      },
      fete(ch, k) { foule({ ...ch, h: ch.h * 2 }, k, 1, { or: true, large: 1.5, vite: 0.6 }); grosses(ch, 1, { or: true, vite: 1 }); ombrer(k, 0.88, NUIT) },
      // le chiffre dans une grande perle ; la foule s'écarte à chaque seconde et revient
      chiffre(ch, n, f) {
        const plein = new Float32Array(48 * 27).fill(1), cx = W / 2, cy = H * 0.52, R = H * 0.36, o = 1 + 0.5 * (1 - sort(f / 0.8)); lueurs(ch, 1.4)
        foule(ch, plein, 1, { cx, cy, rx: H * 0.62 * o, ry: H * 0.5 * o, large: 0.9 }); poser(ROSE, cx - R * 1.02, cy + R * 0.55, R * 0.44, 1); poser(OR, cx + R * 1.06, cy - R * 0.5, R * 0.26, 1); poser(JAIS, cx + R * 0.98, cy + R * 0.66, R * 0.33, 1)
        poser(PERLE, cx, cy, R * (1 + 0.05 * (1 - sort(f / 0.25))), 1); g.globalAlpha = 1; g.fillStyle = rgb(NUIT); ecrire(String(n), X(470), cx, cy, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      marche: (x, y, l) => { const p = new Path2D(), c = l * 0.12; p.moveTo(x - l / 2, H + 2); p.lineTo(x - l / 2, y + c); p.quadraticCurveTo(x - l / 2, y, x - l / 2 + c, y); p.lineTo(x + l / 2 - c, y); p.quadraticCurveTo(x + l / 2, y, x + l / 2, y + c); p.lineTo(x + l / 2, H + 2); p.closePath(); return p },
      sommet(x, y, l, h, m, ch) { for (let i = 0; i <= 10; i++) poser(m ? [PERLE, ROSE][(i + m) % 2] : C.or[i % 2], x - l * 0.45 + (i / 10) * l * 0.9, y + X(15) + X(4) * sin(ch.h * 1.5 + i), X(i % 2 ? 11 : 17), 1); g.globalAlpha = 1 },
      // le passage : une bulle grossit depuis le milieu, sa couronne de perles sur le bord
      ouvrir(p) { return rond(W / 2, H / 2, lisse(p) * hypot(W, H) * 0.56) },
      front(p) { const R = max(1, lisse(p) * hypot(W, H) * 0.56); for (let i = 0; i < 64; i++) { const a = (i / 64) * T + p, b = FOULE[i]; poser(FAMILLE[b.c], W / 2 + cos(a) * R, H / 2 + sin(a) * R, X(14 + b.z * 6) * (0.6 + 0.4 * sin(i * 1.7 + PI * p)), 1) } g.globalAlpha = 1 },
    }
  })
}
