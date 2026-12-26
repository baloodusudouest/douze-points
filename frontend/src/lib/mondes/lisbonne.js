// 1.51 : 2018 Lisbonne : le monde qui flotte. Du plancton dessiné à la ligne claire dérive et tourne lentement, chaque être a sa forme ;
// dessous, des vagues transparentes s'entrelacent, bleues, vertes, jaunes. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, nouvelle, rgb, sort, T } from './commun.js'

export function filaments(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const r = hasard(18), CYAN = [96, 226, 244], VERT = [168, 224, 92], JAUNE = [255, 208, 48], BLEU = [70, 150, 255], LILAS = [196, 180, 255], MARINE = [12, 42, 104], BLANC = [255, 255, 255], CIEL = [156, 218, 246]
    const Z = 340, { sin, cos, PI } = Math, planches = new Map()
    const tour = (k, n, f) => { for (let i = 0; i < n; i++) { const a = (i / n) * T; f(i, a, cos(a), sin(a)) } }, point = (k, x, y, R) => { k.beginPath(); k.arc(x, y, R, 0, T); k.fill() }, ligne = (k, ...p) => { k.beginPath(); p.forEach(([x, y], i) => (i ? k.lineTo(x, y) : k.moveTo(x, y))); k.stroke() }
    // les êtres du plancton, au trait, dans un carré de 200 (centre 0, 0) ; c2 : la seconde couleur
    const ETRES = [
      // un radiolaire : une coque à jour et ses épines
      (k, c, c2) => { tour(k, 18, (i, a, x, y) => { const R = i % 3 ? 74 : 94; ligne(k, [x * 50, y * 50], [x * R, y * R]); point(k, x * R, y * R, i % 3 ? 2.6 : 4.4) }); for (const [R, n, d] of [[50, 12, 0], [35, 9, 0.2], [20, 6, 0.4]]) { k.beginPath(); tour(k, n, (i, a) => k.lineTo(cos(a + d) * R, sin(a + d) * R)); k.closePath(); k.stroke() } tour(k, 12, (i, a, x, y) => { k.beginPath(); k.arc(x * 42, y * 42, 5, 0, T); k.stroke() }); k.fillStyle = c2; point(k, 0, 0, 10) },
      // une diatomée : une navette et ses côtes
      (k, c, c2) => { k.fillStyle = c2; k.globalAlpha = 0.35; k.beginPath(); k.ellipse(0, 0, 90, 30, 0, 0, T); k.fill(); k.globalAlpha = 1; for (const q of [1, 0.82]) { k.beginPath(); k.ellipse(0, 0, 90 * q, 30 * q, 0, 0, T); k.stroke() } for (let i = -11; i <= 11; i++) { const x = i * 6.3, y = 24.6 * Math.sqrt(Math.max(0, 1 - (x / 73.8) ** 2)); ligne(k, [x, -y], [x, -5]); ligne(k, [x, 5], [x, y]) } ligne(k, [-72, 0], [72, 0]) },
      // une étoile de mer larvaire : des bras frangés
      (k, c, c2) => { tour(k, 7, (i, a) => { k.save(); k.rotate(a); k.beginPath(); k.moveTo(12, -9); k.quadraticCurveTo(60, -13, 92, 0); k.quadraticCurveTo(60, 13, 12, 9); k.stroke(); for (let q = 0; q < 8; q++) { const x = 22 + q * 8.5; ligne(k, [x, -8], [x + 5, -17 + q]); ligne(k, [x, 8], [x + 5, 17 - q]) } k.fillStyle = c2; point(k, 92, 0, 4.5); k.restore() }); k.fillStyle = c; point(k, 0, 0, 12) },
      // un cténophore : un citron à peignes, deux longs filaments
      (k, c, c2) => { k.save(); k.translate(0, -24); for (const q of [1, 0.72, 0.42, 0.12]) { k.setLineDash(q === 1 ? [] : [5, 4]); k.beginPath(); k.ellipse(0, 0, 44 * q, 60, 0, 0, T); k.stroke() } k.setLineDash([]); k.fillStyle = c2; k.beginPath(); k.ellipse(0, 6, 9, 22, 0, 0, T); k.fill(); k.restore(); for (const s of [-1, 1]) { k.beginPath(); k.moveTo(s * 16, 30); k.bezierCurveTo(s * 50, 52, s * 4, 72, s * 40, 97); k.stroke(); for (let q = 0; q < 5; q++) ligne(k, [s * (27 - q * 1.5), 50 + q * 9], [s * (43 - q), 52 + q * 9]) } },
      // une chaîne de cellules à soies
      (k, c, c2) => { for (let i = -3; i <= 3; i++) { const x = i * 24, y = 10 * sin(i * 0.9); k.beginPath(); k.roundRect(x - 9, y - 15, 18, 30, 8); k.stroke(); k.fillStyle = i % 2 ? c2 : c; point(k, x, y, 4.5); for (const s of [-1, 1]) { k.beginPath(); k.moveTo(x - 6, y + s * 14); k.quadraticCurveTo(x - 14, y + s * 40, x - 24, y + s * 62); k.moveTo(x + 6, y + s * 14); k.quadraticCurveTo(x + 14, y + s * 40, x + 24, y + s * 62); k.stroke() } } },
      // une méduse, vue de côté
      (k, c, c2) => { k.save(); k.translate(0, -30); k.fillStyle = c2; k.globalAlpha = 0.3; k.beginPath(); k.moveTo(-62, 6); k.bezierCurveTo(-62, -78, 62, -78, 62, 6); k.closePath(); k.fill(); k.globalAlpha = 1; for (const q of [1, 0.66, 0.33]) { k.beginPath(); k.moveTo(-62 * q, 6); k.bezierCurveTo(-62 * q, -78, 62 * q, -78, 62 * q, 6); k.stroke() } k.beginPath(); for (let i = 0; i < 8; i++) k.arc(-54.200 + i * 15.5, 6, 7.75, PI, 0, true); k.stroke(); for (let i = 0; i < 9; i++) { const x = -52 + i * 13; k.beginPath(); k.moveTo(x, 12); k.bezierCurveTo(x + 14, 45, x - 14, 74, x + 5, 100 + 20 * sin(i * 2)); k.stroke() } k.restore() },
      // un dinoflagellé : trois cornes, une ceinture
      (k, c, c2) => { k.beginPath(); k.moveTo(-34, 0); k.quadraticCurveTo(-24, -26, -9, -36); k.quadraticCurveTo(-2, -62, 0, -97); k.quadraticCurveTo(2, -62, 9, -36); k.quadraticCurveTo(24, -26, 34, 0); k.quadraticCurveTo(38, 40, 52, 78); k.quadraticCurveTo(22, 50, 10, 36); k.quadraticCurveTo(-8, 60, -20, 92); k.quadraticCurveTo(-24, 40, -34, 0); k.closePath(); k.stroke(); k.fillStyle = c2; k.beginPath(); k.ellipse(0, 1, 37, 7, 0, 0, T); k.fill(); for (let i = 0; i < 9; i++) point(k, -20 + (i % 3) * 20, -22 + ((i / 3) | 0) * 24 + (i > 2 ? 4 : 0), 2.4) },
    ]
    function planche(i, c, c2, e) {
      const cle = `${i}|${c.map((x) => x >> 4)}|${c2.map((x) => x >> 4)}|${e}`; if (planches.has(cle)) return planches.get(cle)
      if (planches.size > 160) planches.clear()
      const [t, k] = nouvelle(Z, Z); k.translate(Z / 2, Z / 2); k.scale(Z / 236, Z / 236); k.lineCap = k.lineJoin = 'round'; k.lineWidth = e; k.strokeStyle = k.fillStyle = rgb(c); ETRES[i](k, rgb(c), rgb(c2)); planches.set(cle, t); return t
    }
    // chacun sa place, sa taille, sa dérive ; les grands devant, les petits au fond
    const flotte = [[0.09, 0.2, 170, 5], [0.9, 0.24, 190, 0], [0.2, 0.62, 118, 3], [0.8, 0.66, 150, 2], [0.68, 0.1, 104, 1], [0.33, 0.09, 96, 6], [0.05, 0.56, 92, 4], [0.95, 0.55, 88, 6], [0.5, 0.05, 74, 0], [0.62, 0.8, 84, 3], [0.38, 0.83, 90, 1], [0.13, 0.42, 58, 0], [0.86, 0.45, 60, 4], [0.24, 0.27, 54, 2], [0.76, 0.3, 52, 5], [0.5, 0.95, 62, 6]].map(([x, y, z, i], j) => ({ x, y, z, i, p: r() * T, v: (0.06 + r() * 0.1) * (j % 2 ? 1 : -1) }))
    const grains = Array.from({ length: 90 }, () => ({ x: r(), y: r(), r: 1.6 + r() * r() * 8, v: 0.012 + r() * 0.03, p: r() * T, c: (r() * 4) | 0 })), DROIT = new Set([3, 5])
    const eau = (a, clair) => { const d = g.createLinearGradient(0, 0, W * 0.2, H); (clair ? ['#d3eefa', '#a6def5', '#5cc6ec'] : ['#0f86bd', '#0a5796', '#06305f']).forEach((c, i) => d.addColorStop(i / 2, c)); g.globalAlpha = a; g.fillStyle = d; g.fillRect(0, 0, W, H); g.fillStyle = `rgba(255,255,255,${clair ? 0.3 : 0.06})`; for (const [x, l] of [[0.1, 0.17], [0.52, 0.1], [0.78, 0.2]]) { g.beginPath(); g.moveTo(W * x, 0); g.lineTo(W * (x + l), 0); g.lineTo(W * (x + l + 0.22), H); g.lineTo(W * (x + 0.12), H); g.fill() } g.globalAlpha = 1 }
    function grainer(ch, k, a, vite, or, clair) {
      for (const b of grains) {
        const y = 1.05 - ((b.y + ch.h * b.v * (1 + vite * 7)) % 1.1), x = b.x + 0.014 * sin(ch.h * 0.6 + b.p), z = a * ici(k, x * W, y * H) * (0.6 + 0.4 * sin(ch.h * 1.4 + b.p)); if (z < 0.05) continue
        const c = or ? C.or[b.c % 2] : clair ? [BLEU, MARINE, [0, 150, 200], BLANC][b.c] : teinte(ch, borne(x), borne(y), [CYAN, BLANC, JAUNE, VERT][b.c]); g.fillStyle = rgb(c, 0.85 * z); g.beginPath(); g.arc(x * W, y * H, X(b.r * (or ? 1.5 : 1)), 0, T); g.fill()
      }
    }
    function deriver(ch, k, a, { vite = 0, or = false, clair = false, taille = 1 } = {}) {
      for (const f of flotte) {
        const h = ch.h, x = (f.x + 0.022 * sin(h * 0.21 + f.p)) * W, y = (f.y + 0.035 * sin(h * 0.27 + f.p * 2)) * H, z = a * lisse((Math.min(ici(k, x, y), ici(k, x + X(f.z * 1.2) * 0.6, y), ici(k, x - X(f.z * 1.2) * 0.6, y), ici(k, x, y + X(f.z * 1.2) * 0.6), ici(k, x, y - X(f.z * 1.2) * 0.6)) - 0.45) * 2.4); if (z < 0.03) continue
        const base = [CYAN, BLANC, VERT, LILAS, JAUNE, CYAN, BLANC][f.i], c = or ? C.or[0] : clair ? MARINE : teinte(ch, borne(x / W), borne(y / H), base), c2 = or ? BLANC : clair ? [JAUNE, BLEU, JAUNE][f.i % 3] : [JAUNE, BLEU, JAUNE, VERT, BLEU, BLEU, JAUNE][f.i]
        const t = planche(f.i, c.map((v) => Math.min(255, v)), c2, f.z < 80 ? 5 : 3.4), nage = 1 + 0.05 * sin(h * 1.8 + f.p), d = 2 * X(f.z * 1.2) * taille
        g.save(); g.globalAlpha = z * (f.z < 80 ? 0.7 : 0.96); g.translate(x, y); g.rotate(DROIT.has(f.i) ? 0.22 * sin(h * 0.4 + f.p) : f.p + h * f.v * (1 + vite * 6)); g.scale(nage, 2 - nage); g.drawImage(t, -d / 2, -d / 2, d, d); g.restore()
      }
    }
    /** Les vagues : des bandes transparentes qui se croisent, comme une tresse. */
    function vagues(ch, h, a, y0, { or = false, sens = 1, clair = false, ample = 1 } = {}) {
      const L = or ? [C.or[0], C.or[1], [255, 150, 40]] : clair ? [[0, 170, 214], VERT, JAUNE, BLEU] : [CYAN, VERT, BLEU, JAUNE]
      L.forEach((c0, i) => {
        const c = or || clair ? c0 : teinte(ch, 0.2 + i * 0.2, 0.92, c0), P = (u, s) => H * (y0 + 0.012 * i) + sens * H * ample * (0.045 * sin(u * 8.2 + h * (0.5 + i * 0.07) + i * 1.57) + s * (0.012 + 0.036 * (0.5 + 0.5 * sin(u * 8.2 + h * 0.4 + i * 1.57 + PI / 2)))), p = new Path2D()
        for (let q = 0; q <= 48; q++) p.lineTo((q / 48) * W, P(q / 48, -1)); for (let q = 48; q >= 0; q--) p.lineTo((q / 48) * W, P(q / 48, 1)); p.closePath(); g.fillStyle = rgb(c, (clair ? 0.62 : 0.46) * a); g.fill(p)
        g.strokeStyle = rgb(mele(c, BLANC, 0.55), 0.6 * a); g.lineWidth = X(2.2); g.beginPath(); for (let q = 0; q <= 48; q++) g.lineTo((q / 48) * W, P(q / 48, -1)); g.stroke()
      })
    }
    return {
      ombre: [4, 36, 72],
      fond(ch, k, { force, vite, bas }) { eau(force); ombrer(k, 0.72 * force, [4, 40, 78]); grainer(ch, k, force, vite); if (!bas) deriver(ch, k, force, { vite }); vagues(ch, ch.h * (1 + vite), force, 0.95); ombrer(k, 0.9 * force, [5, 42, 82]) },
      vif(ch, k) { eau(1, true); ombrer(k, 0.9, C.vif.nuit); grainer(ch, k, 0.9, 0, false, true); deriver(ch, k, 1, { clair: true }); vagues(ch, ch.h, 1, 0.93, { clair: true, ample: 1.3 }) },
      // un drapeau vu à travers l'eau : il ondule, des vagues claires le traversent
      matiere(image, h, x, y, l, b) {
        if (!image) return
        const n = Math.max(18, Math.round(b / X(22))), w = image.width, m = image.height
        g.imageSmoothingEnabled = true
        for (let i = 0; i < n; i++) { const dx = X(13) * sin(i * 0.42 - h * 1.7) + X(5) * sin(i * 0.9 + h * 2.3); g.drawImage(image, w * 0.02, (i * m) / n, w * 0.96, m / n, x + dx - X(20), y + (i * b) / n, l + X(40), b / n + 0.8) }
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip()
        for (let j = 0; j < 4; j++) { const p = new Path2D(), c = y + b * (0.14 + j * 0.25), P = (u, s) => c + b * (0.045 * sin(u * 6 + h * 0.8 + j * 1.8) + s * 0.05 * (0.4 + 0.6 * sin(u * 6 + h * 0.6 + j * 1.8 + 1.5) ** 2)); for (let q = 0; q <= 24; q++) p.lineTo(x + (q / 24) * l, P(q / 24, -1)); for (let q = 24; q >= 0; q--) p.lineTo(x + (q / 24) * l, P(q / 24, 1)); p.closePath(); g.fillStyle = j % 2 ? 'rgba(4,50,110,.2)' : 'rgba(255,255,255,.17)'; g.fill(p) }
        g.restore()
      },
      fete(ch, k) { deriver(ch, k, 1, { or: true, vite: 0.6, taille: 1.1 }); grainer(ch, k, 1, 1, true); vagues(ch, ch.h * 1.6, 1.4, 0.94, { or: true, ample: 1.4 }); vagues(ch, ch.h * 1.6, 1.4, 0.05, { or: true, ample: 1, sens: -1 }) },
      // le chiffre dans une coque de radiolaire ; à chaque seconde, les épines poussent
      chiffre(ch, n, f) {
        const plein = new Float32Array(48 * 27).fill(1); eau(1); grainer(ch, plein, 1, 0.3 * (5 - n)); vagues(ch, ch.h * 1.5, 1, 0.94, { ample: 1.3 })
        const cx = CX(), cy = H * 0.52, R = H * 0.34, o = sort(f / 0.6), c = [CYAN, JAUNE, VERT, LILAS, CYAN, JAUNE][n]
        g.save(); g.translate(cx, cy); g.rotate(ch.h * 0.12 * (n % 2 ? 1 : -1)); g.lineCap = 'round'
        tour(g, 30, (i, a, x, y) => { const L = R * (1.12 + (i % 3 ? 0.2 : 0.42) * o); g.strokeStyle = rgb(c, 0.9); g.lineWidth = X(5); ligne(g, [x * R, y * R], [x * L, y * L]); g.fillStyle = rgb(i % 3 ? BLANC : c); point(g, x * L, y * L, X(i % 3 ? 7 : 13)) })
        g.fillStyle = 'rgba(4,44,92,.86)'; point(g, 0, 0, R); g.strokeStyle = rgb(c); g.lineWidth = X(7); g.beginPath(); g.arc(0, 0, R, 0, T); g.stroke(); g.lineWidth = X(3.4); tour(g, 24, (i, a, x, y) => { g.beginPath(); g.arc(x * R * 0.9, y * R * 0.9, R * 0.075, 0, T); g.stroke() }); g.restore()
        g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(500), cx, cy, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m, ch) { g.lineCap = 'round'; [[JAUNE, 0], [CYAN, 2.1], [BLANC, 4.2]].forEach(([c, d], i) => { g.strokeStyle = rgb(m ? [CYAN, VERT, BLANC][i] : [C.or[0], JAUNE, BLANC][i], 0.95); g.lineWidth = X(i === 2 ? 4 : 8); g.beginPath(); for (let q = 0; q <= 18; q++) g.lineTo(x - l / 2 + (q / 18) * l, y + X(16) + X(10) * sin((q / 18) * 10 + ch.h * 2 + d)); g.stroke() }) },
      // le passage : la mer monte, ses vagues entrelacées devant
      ouvrir(p) { const y = H * (1.12 - 1.3 * lisse(p)), c = new Path2D(); c.moveTo(0, H + 2); for (let q = 0; q <= 32; q++) c.lineTo((q / 32) * W, y + H * 0.045 * sin((q / 32) * 8.2 + p * 5)); c.lineTo(W, H + 2); c.closePath(); return c },
      front(p) { vagues({ sujet: {}, h: 0 }, p * 10, 1.9, 1.12 - 1.3 * lisse(p) - 0.012, { ample: 1.3 }) },
    }
    function CX() { return W / 2 }
  })
}
