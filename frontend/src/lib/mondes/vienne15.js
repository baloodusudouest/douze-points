// 1.52 : 2015 Vienne : les ponts. Des rubans de boules lumineuses traversent l'écran, se tordent et se croisent, d'un bord à l'autre de
// l'arc-en-ciel ; vus de face, leurs boules grossissent, de profil, elles se serrent en un fil. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, nouvelle, rgb, sort, T } from './commun.js'

export function ponts(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const { sin, cos, abs, max, PI } = Math, r = hasard(15), BLANC = [255, 255, 255], NUIT = [5, 4, 12]
    const GAMME = [[92, 70, 232], [176, 76, 230], [255, 72, 176], [255, 52, 82], [255, 130, 40], [255, 212, 54], [120, 220, 80], [40, 200, 226]]
    const dans = (t) => { t = (((t % 1) + 1) % 1) * 8; const i = Math.floor(t); return mele(GAMME[i], GAMME[(i + 1) % 8], t - i) }
    // une boule : pleine, claire au milieu, avec son halo ; peinte une fois par couleur
    const Z = 64, boules = new Map()
    function boule(c) {
      const cle = c.map((x) => (x / 14) | 0).join(); if (boules.has(cle)) return boules.get(cle)
      if (boules.size > 260) boules.clear()
      const [t, k] = nouvelle(Z, Z), d = k.createRadialGradient(32, 32, 0, 32, 32, 32); d.addColorStop(0, rgb(c, 0.9)); d.addColorStop(0.5, rgb(c, 0.5)); d.addColorStop(1, rgb(c, 0)); k.fillStyle = d; k.fillRect(0, 0, Z, Z)
      const b = k.createRadialGradient(28, 27, 1, 32, 32, 17); b.addColorStop(0, rgb(mele(c, BLANC, 0.97))); b.addColorStop(0.55, rgb(mele(c, BLANC, 0.6))); b.addColorStop(1, rgb(c)); k.fillStyle = b; k.beginPath(); k.arc(32, 32, 16, 0, T); k.fill(); boules.set(cle, t); return t
    }
    const poser = (c, x, y, R, a) => { g.globalAlpha = a; g.drawImage(boule(c), x - 2 * R, y - 2 * R, 4 * R, 4 * R) }
    /** Un ruban : `n` colonnes de `m` boules le long d'un chemin ; `chemin(u)` rend [x, y, dx, dy] (dx, dy : l'unité en travers), `torsion(u)` son angle. */
    function ruban(ch, k, a, { n = 86, m = 11, large = 0.3, R = 11, chemin, torsion, couleur, or = false, u0 = 0, u1 = 1 }) {
      for (let i = Math.ceil(u0 * n); i <= u1 * n; i++) {
        const u = i / n, [x, y, dx, dy] = chemin(u), t = torsion(u), q = cos(t), face = 0.3 + 0.7 * abs(q)
        for (let j = 0; j < m; j++) {
          const v = (j / (m - 1) - 0.5) * large * H, px = x + dx * v * q, py = y + dy * v * q, prof = sin(t) * (j / (m - 1) - 0.5) * 2, z = a * ici(k, px, py) * (0.62 + 0.38 * face) * borne(0.92 + 0.3 * prof); if (z < 0.04 || px < -40 || px > W + 40 || py < -40 || py > H + 40) continue
          const c0 = couleur(u, j / m); poser(or ? c0 : teinte(ch, borne(px / W), borne(py / H), c0), px, py, X(R) * face * (0.72 + 0.4 * (prof + 1) / 2), z)
        }
      }
      g.globalAlpha = 1
    }
    // les deux ponts de tous les jours : l'un au-dessus des textes, l'autre dessous ; ils se rejoignent aux bords
    const chemins = (h) => [
      { chemin: (u) => [u * W * 1.08 - W * 0.04, H * (0.16 + 0.09 * sin(u * 5.2 + h * 0.32) - 0.05 * sin(u * PI)), 0.1, 1], torsion: (u) => u * 6.4 - h * 0.42, couleur: (u) => dans(u * 0.8 + 0.02 - h * 0.012) },
      { chemin: (u) => [u * W * 1.08 - W * 0.04, H * (0.84 + 0.09 * sin(u * 4.6 + 2 - h * 0.28) + 0.05 * sin(u * PI)), -0.1, 1], torsion: (u) => u * 5.8 + 1.3 + h * 0.36, couleur: (u) => dans(u * 0.8 + 0.42 + h * 0.012) }]
    const semis = Array.from({ length: 240 }, () => ({ x: r(), y: r(), p: r() * T, z: 0.8 + r() * 1.8 }))
    function nuit(ch, k, a) {
      g.globalAlpha = a; g.fillStyle = rgb(NUIT); g.fillRect(0, 0, W, H); g.globalCompositeOperation = 'lighter'
      for (const [x, y, q] of [[0.1, 0.2, 0], [0.5, 0.05, 0.3], [0.92, 0.22, 0.62], [0.08, 0.85, 0.45], [0.55, 0.98, 0.72], [0.95, 0.8, 0.98]]) { const c = teinte(ch, x, y, dans(q - ch.h * 0.012)), d = g.createRadialGradient(x * W, y * H, 0, x * W, y * H, H * 0.52); d.addColorStop(0, rgb(c, 0.3)); d.addColorStop(1, rgb(c, 0)); g.fillStyle = d; g.fillRect(0, 0, W, H) }
      g.globalCompositeOperation = 'source-over'
      for (const s of semis) { const x = s.x * W, y = s.y * H, z = a * ici(k, x, y) * (0.15 + 0.5 * sin(ch.h * 0.9 + s.p) ** 2); g.fillStyle = rgb(mele(dans(s.x * 0.8 - ch.h * 0.012), BLANC, 0.4), z); g.beginPath(); g.arc(x, y, X(s.z), 0, T); g.fill() }
      g.globalAlpha = 1
    }
    const DORE = (h) => (u, j) => mele(C.or[0], C.or[1], 0.5 + 0.5 * sin(u * 26 - h * 5 + j * 2))
    return {
      ombre: NUIT,
      fond(ch, k, { force, vite, bas }) {
        const h = ch.h * (1 + vite * 2); nuit(ch, k, force); ombrer(k, 0.6 * force, NUIT)
        if (bas) { ruban(ch, k, force * 0.9, { ...chemins(h)[1], chemin: (u) => [u * W * 1.08 - W * 0.04, H * (0.97 + 0.03 * sin(u * 4.6 + 2 - h * 0.28)), 0, 1], large: 0.16, m: 7 }); ombrer(k, 0.94, NUIT); return }
        for (const c of chemins(h)) ruban(ch, k, force, c); ombrer(k, 0.93 * force, NUIT)
      },
      // un drapeau traversé par des files de boules : la lumière y passe en vagues
      matiere(image, h, x, y, l, b) {
        if (!image) return
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); couvrir(g, image, x, y, l, b)
        const pas = Math.min(b / 9, X(92)), n = Math.ceil(b / pas) + 1
        for (let i = 0; i < 4; i++) { const p = new Path2D(), c = b * (i / 3.2), V = (u, s) => y + c + b * (0.09 * sin(u * 5 + h * 0.7 + i * 1.9) + s * 0.1 * (0.35 + 0.65 * sin(u * 5 + h * 0.5 + i) ** 2)); for (let q = 0; q <= 22; q++) p.lineTo(x + (q / 22) * l, V(q / 22, -1)); for (let q = 22; q >= 0; q--) p.lineTo(x + (q / 22) * l, V(q / 22, 1)); p.closePath(); g.fillStyle = i % 2 ? 'rgba(5,4,30,.26)' : 'rgba(255,255,255,.17)'; g.fill(p) }
        g.fillStyle = '#fff'
        for (let j = 0; j < n; j++) for (let q = 0; q * pas * 0.5 < l + pas; q++) { const u = (q * pas * 0.5) / W, t = sin(u * 9 + j * 0.62 - h * 1.5), R = pas * 0.13 * max(0, t) ** 1.5; if (R < 0.6) continue; g.globalAlpha = 0.3 + 0.45 * t; g.beginPath(); g.arc(x + q * pas * 0.5, y + j * pas + pas * 0.42 * sin(u * 6 + h * 0.6), R, 0, T); g.fill() }
        g.restore(); g.globalAlpha = 1
      },
      fete(ch, k) { const h = ch.h * 1.8; for (const c of chemins(h)) ruban(ch, k, 1, { ...c, couleur: DORE(h), or: true, R: 14, large: 0.34 }); ombrer(k, 0.9, NUIT) },
      // le ruban se referme en couronne ; une vague en fait le tour à chaque seconde
      chiffre(ch, n, f) {
        const plein = new Float32Array(48 * 27).fill(1), cx = W / 2, cy = H * 0.52, h = ch.h; nuit(ch, plein, 1); for (const c of chemins(h * 1.4)) ruban(ch, plein, 0.35, { ...c, m: 5, n: 60 })
        g.fillStyle = rgb(NUIT, 0.75); g.beginPath(); g.arc(cx, cy, H * 0.47, 0, T); g.fill()
        const a0 = -PI / 2 + f * T, bosse = (u) => { let d = abs(((u * T - PI / 2 - a0) % T + T) % T); d = Math.min(d, T - d); return Math.exp(-((d / 0.5) ** 2)) }
        ruban(ch, plein, 1, { n: 104, m: 9, large: 0.2, R: 11, u1: 0.999, chemin: (u) => { const a = u * T - PI / 2, R = H * (0.37 + 0.025 * bosse(u)); return [cx + cos(a) * R, cy + sin(a) * R, cos(a), sin(a)] }, torsion: (u) => u * T * 1.5 + h * 0.7, couleur: (u) => mele(dans(u + n * 0.2), BLANC, 0.7 * bosse(u)) })
        g.fillStyle = rgb(NUIT, 0.92); g.beginPath(); g.arc(cx, cy, H * 0.265, 0, T); g.fill(); g.strokeStyle = rgb(BLANC, 0.9); g.lineWidth = X(3); g.beginPath(); g.arc(cx, cy, H * 0.265, 0, T); g.stroke()
        g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(450), cx, cy, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) { for (let j = 0; j < 3; j++) for (let i = 0; i <= 12; i++) { const u = i / 12, t = sin(u * 6 - ch.h * 2 + j * 0.8); poser(m ? dans(u * 0.5 + m * 0.35) : C.or[(i + j) % 2], x - l / 2 + u * l, y + X(4 + j * 15) + X(5) * t, X(6.5 + 2.5 * t), 1) } g.globalAlpha = 1 },
      // le passage : un ruban traverse l'écran de gauche à droite et découvre le suivant
      ouvrir(p) { const x = (1.24 * lisse(p) - 0.12) * W, c = new Path2D(); c.moveTo(-2, -2); for (let q = 0; q <= 24; q++) c.lineTo(x + W * 0.05 * sin((q / 24) * 5 + p * 5), (q / 24) * H); c.lineTo(-2, H + 2); c.closePath(); return c },
      front(p) { const x = (1.24 * lisse(p) - 0.12) * W, faux = { h: 0, sujet: {} }; ruban(faux, new Float32Array(48 * 27).fill(1), 1, { n: 54, m: 10, large: 0.3, R: 14, chemin: (u) => [x + W * 0.05 * sin(u * 5 + p * 5), u * H * 1.04 - H * 0.02, 1, 0], torsion: (u) => u * 4.4 + p * 6, couleur: (u) => dans(u * 0.9 + p * 0.3) }) },
    }
  })
}
