// 1.53 : 2013 Malmö : les papillons. Un battement d'ailes, et tout l'air se met à tourner : des papillons aux ailes toutes différentes,
// turquoise, magenta, jaune, volent dans un nuage de poussière cyan et rouge. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, nouvelle, rgb, sort, T } from './commun.js'

export function papillons(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const { sin, cos, abs, max, PI, hypot } = Math, r = hasard(13), BLANC = [255, 255, 255], NUIT = [4, 10, 20], NOIR = [8, 8, 18]
    const MENTHE = [104, 246, 196], CYAN = [22, 200, 222], MAGENTA = [176, 42, 178], ROSE = [255, 52, 104], JAUNE = [246, 240, 80], FAMILLE = [MENTHE, CYAN, MAGENTA, ROSE, JAUNE]
    // l'aile droite, dans un carré de 100 : celle de devant, celle de derrière (la gauche est son reflet)
    const DEVANT = 'M4 0C14 -30 48 -74 84 -78C102 -80 104 -58 94 -38C84 -16 56 0 30 5C18 7 8 6 4 0Z', DERRIERE = 'M4 3C24 4 58 8 68 26C76 42 66 62 56 80C50 88 44 82 38 70C28 50 12 24 4 3Z'
    const Z = 260, faites = new Map()
    /** Les deux ailes de droite, peintes une fois : chaque morceau d'aile a sa matière (points, traits, écailles, uni). */
    function aile(c, s) {
      const cle = c.map((x) => x.map((y) => (y / 20) | 0).join('.')).join() + s; if (faites.has(cle)) return faites.get(cle)
      if (faites.size > 90) faites.clear()
      const [t, k] = nouvelle(Z, Z * 1.5), q = hasard(s * 97 + 5); k.translate(4, Z * 0.78); k.scale(Z / 108, Z / 108)
      for (const [trace, i] of [[DERRIERE, 0], [DEVANT, 1]]) {
        const f = new Path2D(trace), a = c[(i + s) % 3], b = c[(i + s + 1) % 3], e = c[(i + s + 2) % 3]; k.save(); k.clip(f)
        const d = k.createLinearGradient(0, 0, i ? 96 : 60, i ? -70 : 76); d.addColorStop(0, rgb(mele(a, BLANC, 0.75))); d.addColorStop(0.42, rgb(a)); d.addColorStop(1, rgb(mele(a, NOIR, 0.12))); k.fillStyle = d; k.fillRect(-10, -100, 130, 200)
        // le bout de l'aile, une autre couleur ; puis une tache
        k.fillStyle = rgb(b); k.beginPath(); if (i) k.ellipse(92, -72, 34, 26, -0.6, 0, T); else k.ellipse(58, 78, 34, 24, 0.9, 0, T); k.fill()
        k.fillStyle = rgb(e); k.beginPath(); if (i) k.ellipse(86, -22, 17, 12, 0.7, 0, T); else k.ellipse(66, 28, 17, 12, 0.6, 0, T); k.fill()
        k.fillStyle = rgb(NOIR, 0.85); for (let n = 0; n < 26; n++) { const u = q(), v = q(); if (s % 3 === 0) { k.beginPath(); k.arc(20 + u * 80, i ? -80 * v : 80 * v, 0.8 + q() * 2.4, 0, T); k.fill() } else if (s % 3 === 1) { k.save(); k.translate(14 + u * 50, i ? -46 * v : 46 * v); k.rotate(q() * T); k.beginPath(); k.moveTo(0, 0); k.lineTo(5 + q() * 6, 1); k.lineTo(3, 4 + q() * 4); k.fill(); k.restore() } }
        k.strokeStyle = rgb(NOIR, 0.5); k.lineWidth = 0.9; for (let n = 0; n < 8; n++) { const b0 = i ? -1.35 + n * 0.17 : 0.1 + n * 0.17; k.beginPath(); k.moveTo(4, 0); k.quadraticCurveTo(cos(b0) * 50, sin(b0) * 50 + (i ? -6 : 6), cos(b0) * 112, sin(b0) * 112); k.stroke() }
        k.restore(); k.strokeStyle = rgb(NOIR, 0.9); k.lineWidth = 2.6; k.lineJoin = 'round'; k.stroke(f)
      }
      faites.set(cle, t); return t
    }
    /** Un papillon : `S` la longueur d'une aile, `a` sa direction, `v` l'ouverture des ailes (0 : fermées). */
    function papillon(x, y, S, a, v, c, s, z) {
      const t = aile(c, s), l = S * 1.08; g.save(); g.globalAlpha = z; g.translate(x, y); g.rotate(a)
      for (const d of [1, -1]) { g.save(); g.transform(d * (0.16 + 0.84 * v), (1 - v) * -0.22, 0, 1, 0, 0); g.drawImage(t, (-4 / Z) * l, -l * 0.78, l, l * 1.5); g.restore() }
      g.fillStyle = rgb(NOIR); g.beginPath(); g.ellipse(0, S * 0.02, S * 0.042, S * 0.28, 0, 0, T); g.fill(); g.strokeStyle = rgb(BLANC, 0.8); g.lineWidth = max(0.8, S * 0.016); for (let i = 0; i < 5; i++) { g.beginPath(); g.moveTo(-S * 0.03, S * (0.02 + i * 0.05)); g.lineTo(S * 0.03, S * (0.02 + i * 0.05)); g.stroke() }
      g.strokeStyle = rgb(mele(c[0], BLANC, 0.5)); g.lineWidth = max(0.8, S * 0.013); g.beginPath(); g.moveTo(0, -S * 0.24); g.quadraticCurveTo(-S * 0.04, -S * 0.42, -S * 0.17, -S * 0.5); g.moveTo(0, -S * 0.24); g.quadraticCurveTo(S * 0.04, -S * 0.42, S * 0.17, -S * 0.5); g.stroke(); g.restore(); g.globalAlpha = 1
    }
    const bat = (h, v, p) => { const t = sin(h * v + p); return 0.5 + 0.5 * t * (1.5 - 0.5 * t * t) }
    const trois = (i) => [FAMILLE[i % 5], FAMILLE[(i + 2) % 5], FAMILLE[(i + 3) % 5]]
    // les nuages de poussière : cyan d'un côté, rouge de l'autre
    const NUAGES = [[0.06, 0.3, 0.6, 1], [0.2, 0.9, 0.5, 1], [0.0, 0.7, 0.42, 0], [0.92, 0.22, 0.62, 0], [0.84, 0.88, 0.56, 0], [1, 0.55, 0.46, 1], [0.5, -0.05, 0.44, 0], [0.48, 1.08, 0.42, 1]].map(([x, y, R, c]) => ({ x, y, R, c, p: r() * T }))
    const POUDRE = Array.from({ length: 420 }, () => ({ a: r() * T, d: 0.3 + 0.8 * r(), z: 0.8 + 3.2 * r() ** 3, c: r(), v: 0.03 + r() * 0.05, p: r() * T }))
    function air(ch, k, a, { vite = 0, or = false } = {}) {
      g.globalCompositeOperation = 'lighter'
      for (const n of NUAGES) { const x = (n.x + 0.04 * sin(ch.h * 0.21 + n.p)) * W, y = (n.y + 0.05 * cos(ch.h * 0.17 + n.p)) * H, c = or ? C.or[n.c] : teinte(ch, borne(n.x), borne(n.y), n.c ? [205, 34, 72] : [0, 150, 178]), R = n.R * H * (1.1 + 0.1 * sin(ch.h * 0.3 + n.p)), d = g.createRadialGradient(x, y, 0, x, y, R); d.addColorStop(0, rgb(c, 0.62 * a)); d.addColorStop(0.45, rgb(c, 0.26 * a)); d.addColorStop(1, rgb(c, 0)); g.fillStyle = d; g.fillRect(x - R, y - R, 2 * R, 2 * R) }
      g.globalCompositeOperation = 'source-over'
      // la poudre tourne : l'ouragan parti d'une aile
      for (const p of POUDRE) { const b = p.a + (ch.h * p.v * (1 + vite * 5)) / p.d, x = W / 2 + cos(b) * p.d * W * 0.58, y = H / 2 + sin(b) * p.d * H * 0.62, z = a * (0.35 + 0.65 * sin(ch.h + p.p) ** 2) * ici(k, x, y); if (z < 0.06) continue; g.strokeStyle = rgb(or ? C.or[1] : mele(teinte(ch, borne(x / W), borne(y / H), p.c > 0.5 ? CYAN : ROSE), BLANC, 0.45), z); g.lineWidth = X(p.z); g.lineCap = 'round'; const q = 0.012 + vite * 0.05; g.beginPath(); g.moveTo(x, y); g.lineTo(W / 2 + cos(b - q) * p.d * W * 0.58, H / 2 + sin(b - q) * p.d * H * 0.62); g.stroke() }
    }
    const VOLS = [[0.115, 0.28, 300, -0.35, 0], [0.885, 0.74, 310, 0.4, 1], [0.9, 0.2, 200, 0.5, 3], [0.1, 0.81, 210, -0.6, 4], [0.31, 0.07, 84, 0.7, 2], [0.69, 0.94, 92, -0.4, 2], [0.29, 0.95, 66, 0.3, 1], [0.7, 0.06, 70, -0.8, 4], [0.5, 0.05, 50, 0.4, 0], [0.5, 0.965, 48, -0.3, 3]]
    function vols(ch, a, { or = false, vite = 0 } = {}) { VOLS.forEach(([x, y, S, d, i], n) => { const h = ch.h * (1 + vite), px = (x + 0.016 * sin(h * 0.5 + n * 2)) * W, py = (y + 0.03 * sin(h * 0.7 + n)) * H, c = or ? [C.or[0], C.or[1], mele(C.or[0], [150, 60, 0], 0.4)] : trois(i).map((q) => teinte(ch, borne(x), borne(y), q)); papillon(px, py, X(S), d + 0.12 * sin(h * 0.6 + n), 0.25 + 0.75 * bat(h, S > 150 ? 1.5 : 4 + (n % 3), n * 1.3), c, i, a) }) }
    // les écailles d'une aile, vues de près : posées sur les drapeaux
    const [ecaille, ge] = nouvelle(64, 48)
    for (const [x, y] of [[32, 48], [0, 24], [64, 24], [32, 0], [0, -24], [64, -24]]) { const d = ge.createLinearGradient(0, y - 20, 0, y + 24); d.addColorStop(0, 'rgba(4,10,20,.3)'); d.addColorStop(0.45, 'rgba(255,255,255,0)'); d.addColorStop(1, 'rgba(255,255,255,.3)'); ge.fillStyle = d; ge.beginPath(); ge.moveTo(x - 32, y - 24); ge.lineTo(x - 32, y); ge.quadraticCurveTo(x - 30, y + 22, x, y + 24); ge.quadraticCurveTo(x + 30, y + 22, x + 32, y); ge.lineTo(x + 32, y - 24); ge.closePath(); ge.save(); ge.clip(); ge.clearRect(0, 0, 64, 48); ge.fill(); ge.strokeStyle = 'rgba(4,10,20,.5)'; ge.lineWidth = 3; ge.stroke(); ge.restore() }
    const ailes = (R, cx = W / 2, cy = H / 2) => { const p = new Path2D(), z = R / 100; for (const t of [DEVANT, DERRIERE]) for (const d of [z, -z]) p.addPath(new Path2D(t), { a: d, d: z, e: cx, f: cy }); return p }
    const passe = (p) => lisse(p) * hypot(W, H) * 0.6
    return {
      ombre: NUIT,
      fond(ch, k, { force, vite, bas }) {
        air(ch, k, force, { vite })
        if (bas) { for (let i = 0; i < 9; i++) papillon(((i + 0.5) / 9) * W, H * (0.97 + 0.012 * sin(ch.h + i)), X(i % 2 ? 60 : 84), 0.3 * sin(i * 2), 0.25 + 0.75 * bat(ch.h, 1.6, i), trois(i), i, force); ombrer(k, 0.93, NUIT); return }
        vols(ch, force, { vite }); ombrer(k, 0.95 * force, NUIT)
      },
      // un drapeau devenu aile : ses écailles frémissent, ses nervures partent d'un coin
      matiere(image, h, x, y, l, b) {
        if (!image) return
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); couvrir(g, image, x, y, l, b)
        const e = max(X(92), Math.min(l, b) / 8), f = e * 0.75; for (let j = -1; j * f < b + f; j++) for (let i = -1; i * e < l + e; i++) { const q = 0.62 + 0.38 * sin(i * 0.5 + j * 0.42 - h * 1.5); g.globalAlpha = q; g.drawImage(ecaille, x + i * e, y + j * f, e + 0.5, f + 0.5) }
        g.globalAlpha = 1; g.lineCap = 'round'; for (let i = 0; i < 7; i++) { const a = 0.08 + i * 0.235, L = hypot(l, b) * 1.1; g.strokeStyle = 'rgba(4,10,20,.4)'; g.lineWidth = X(5); g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + cos(a) * L * 0.5, y + sin(a) * L * 0.5 + b * 0.06 * sin(h * 0.5 + i), x + cos(a) * L, y + sin(a) * L); g.stroke() }
        g.restore()
      },
      fete(ch, k) { const h = { ...ch, h: ch.h * 1.5 }; air(h, k, 0.4, { or: true, vite: 1 }); vols(h, 1, { or: true, vite: 0.6 }); ombrer(k, 0.88, NUIT) },
      // un grand papillon ouvre ses ailes à chaque seconde ; le chiffre sur elles
      chiffre(ch, n, f) {
        const plein = new Float32Array(48 * 27).fill(1), v = f < 0.3 ? 0.35 + 0.65 * sort(f / 0.3) : 1 - 0.65 * lisse((f - 0.3) / 0.7); air(ch, plein, 1.2, { vite: 0.3 + (1 - f) }); papillon(W / 2, H * 0.55, H * 0.72, 0, v, trois(n), n, 1)
        g.fillStyle = rgb(NUIT, 0.86); g.beginPath(); g.arc(W / 2, H * 0.52, H * 0.27, 0, T); g.fill(); g.strokeStyle = rgb(mele(trois(n)[0], BLANC, 0.4)); g.lineWidth = X(6); g.stroke(); g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(430), W / 2, H * 0.52, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) { for (const [u, S] of m ? [[-0.4, 46], [0.36, 58]] : [[-0.42, 60], [0, 44], [0.42, 72]]) papillon(x + u * l, y + X(S * 0.86), X(S), u * 0.8, 0.3 + 0.7 * bat(ch.h, 1.8, u * 9 + m), m ? trois(m) : [C.or[0], C.or[1], JAUNE], m, 1) },
      // le passage : deux ailes s'ouvrent depuis le milieu
      ouvrir(p) { const R = max(1, passe(p)), c = ailes(R * 1.5); c.addPath((() => { const o = new Path2D(); o.ellipse(W / 2, H / 2, R * lisse(p) + 1, R * lisse(p) + 1, 0, 0, T); return o })()); return c },
      front(p) { const R = max(1, passe(p)); g.strokeStyle = rgb(BLANC, 0.9 * (1 - lisse((p - 0.7) / 0.3))); g.lineWidth = X(7); if (p < 0.98) g.stroke(ailes(R * 1.5)); for (let i = 0; i < 12; i++) { const a = (i / 12) * T + p * 2, d = R * (0.9 + 0.3 * sin(i * 2)); papillon(W / 2 + cos(a) * d * 1.2, H / 2 + sin(a) * d * 0.8, X(50 + 26 * (i % 3)), a + PI / 2, abs(sin(p * 14 + i)), trois(i), i, 1) } },
    }
  })
}
