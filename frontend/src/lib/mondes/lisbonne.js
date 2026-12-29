// 1.68 (demande du propriétaire du 29/12/2026, essai choisi « A et B selon l'écran ») : le fond de la mer. Des milliers de filaments ondulent dans le
// courant ; un drapeau est peint dessus : vu de biais quand il est seul à l'écran, de face sous un tableau et sur le podium.
// Dessins originaux. (De la 1.51 à la 1.67 : du plancton à la ligne claire sur des vagues.)
import { C, enVrai } from '../habillage.js'
import { borne, hasard, lisse, mele, monde, rgb, sort, T } from './commun.js'

export function filaments(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const r = hasard(18), CYAN = [96, 226, 244], VERT = [168, 224, 92], JAUNE = [255, 208, 48], BLEU = [70, 150, 255], LILAS = [196, 180, 255], MARINE = [12, 42, 104], BLANC = [255, 255, 255], CIEL = [156, 218, 246]
    const { sin, cos, PI } = Math
    const tour = (k, n, f) => { for (let i = 0; i < n; i++) { const a = (i / n) * T; f(i, a, cos(a), sin(a)) } }, point = (k, x, y, R) => { k.beginPath(); k.arc(x, y, R, 0, T); k.fill() }, ligne = (k, ...p) => { k.beginPath(); p.forEach(([x, y], i) => (i ? k.lineTo(x, y) : k.moveTo(x, y))); k.stroke() }
    const grains = Array.from({ length: 90 }, () => ({ x: r(), y: r(), r: 1.6 + r() * r() * 8, v: 0.012 + r() * 0.03, p: r() * T, c: (r() * 4) | 0 }))
    const eau = (a, clair) => { const d = g.createLinearGradient(0, 0, W * 0.2, H); (clair ? ['#d3eefa', '#a6def5', '#5cc6ec'] : ['#0f86bd', '#0a5796', '#06305f']).forEach((c, i) => d.addColorStop(i / 2, c)); g.globalAlpha = a; g.fillStyle = d; g.fillRect(0, 0, W, H); g.fillStyle = `rgba(255,255,255,${clair ? 0.3 : 0.06})`; for (const [x, l] of [[0.1, 0.17], [0.52, 0.1], [0.78, 0.2]]) { g.beginPath(); g.moveTo(W * x, 0); g.lineTo(W * (x + l), 0); g.lineTo(W * (x + l + 0.22), H); g.lineTo(W * (x + 0.12), H); g.fill() } g.globalAlpha = 1 }
    function grainer(ch, k, a, vite, or, clair) {
      for (const b of grains) {
        const y = 1.05 - ((b.y + ch.h * b.v * (1 + vite * 7)) % 1.1), x = b.x + 0.014 * sin(ch.h * 0.6 + b.p), z = a * ici(k, x * W, y * H) * (0.6 + 0.4 * sin(ch.h * 1.4 + b.p)); if (z < 0.05) continue
        const c = or ? C.or[b.c % 2] : clair ? [BLEU, MARINE, [0, 150, 200], BLANC][b.c] : teinte(ch, borne(x), borne(y), [CYAN, BLANC, JAUNE, VERT][b.c]); g.fillStyle = rgb(c, 0.85 * z); g.beginPath(); g.arc(x * W, y * H, X(b.r * (or ? 1.5 : 1)), 0, T); g.fill()
      }
    }
    // ---- les filaments. Un champ : des rangs, du fond vers l'avant ; tirés une fois
    const semer = (rangs, pas, taille) => Array.from({ length: rangs }, (_, j) => { const v = (j + 0.5) / rangs, e = taille(v), p = pas * e; return { v, e, rang: Array.from({ length: Math.ceil(2230 / p) }, (_, i) => ({ x: (-154 + (i + r()) * p) / 1920, dy: r() - 0.5, l: 0.6 + r() * 0.75, p: r() * T, t: r(), k: r() })) } })
    const CHAMP = semer(27, 14, (v) => 0.34 + 1.35 * v ** 1.25), MUR = semer(20, 16, () => 1), lus = new WeakMap(), LU = 120, HU = 90
    /** Un drapeau lu point par point : (u, v) → sa couleur. */
    function deDrapeau(image) {
      let d = lus.get(image)
      if (!d) { const c = Object.assign(document.createElement('canvas'), { width: LU, height: HU }), k = c.getContext('2d', { willReadFrequently: true }); k.drawImage(image, 0, 0, LU, HU); lus.set(image, (d = k.getImageData(0, 0, LU, HU).data)) }
      return (u, v) => { const i = (Math.min(HU - 1, Math.max(0, Math.floor(v * HU))) * LU + Math.min(LU - 1, Math.max(0, Math.floor(u * LU)))) * 4; return [d[i], d[i + 1], d[i + 2]] }
    }
    /** Les nappes de couleur des écrans calmes, ou la couleur du moment (un invité, l'or). */
    const nappes = (ch, L) => (u, v) => { const t = (((u * 1.5 + v * 0.9 + 0.25 * sin(v * 5 + ch.h * 0.22) + ch.h * 0.03) % 1) + 1) % 1 * L.length, i = Math.floor(t); return teinte(ch, borne(u), borne(v), mele(L[i], L[(i + 1) % L.length], lisse(t - i))) }
    /** Les filaments d'un champ. `face` : de face, dans le rectangle [x, y, l, b] ; sinon couché, l'horizon à `haut`. `fond` : la teinte de l'ombre.
     * Un rang se peint en quelques coups : les filaments de couleurs voisines ensemble, le pied sombre puis la pointe claire. */
    function filaments(couleur, h, { haut = 0.3, a = 1, face = null, fond = [10, 44, 118] } = {}) {
      const [X0, Y0, L, B] = face ?? [0, 0, W, H], z = face ? Math.max(0.42, Math.min(1, L / W)) : 1, passe = Math.max(1, Math.round(1 / z)), saut = face ? Math.max(1, Math.round((MUR.length * 0.05 * H * z) / B)) : 1
      g.lineCap = 'round'
      ;(face ? MUR : CHAMP).forEach(({ v, e, rang }, j) => {
        if (j % saut) return
        const lots = new Map(), pointes = new Path2D(), y0 = face ? Y0 + B * (0.06 + 1.06 * v) : H * (haut + (1.12 - haut) * v ** 1.45), pente = face ? 0 : H * 0.24 * (1 - v), brume = face ? 0 : (1 - v) * 0.32
        for (let i = j % passe; i < rang.length; i += passe) {
          const f = rang[i]
          const u0 = f.x, bx = X0 + u0 * L, by = y0 + pente * (0.5 - u0) + f.dy * X(46) * e * z
          // le courant : une houle lente qui traverse le champ, et un frisson propre à chacun
          const houle = sin(u0 * 5.2 - h * 1.15 + v * 3.4), l = (face ? H * 0.115 * z : H * 0.15 * e) * f.l, pli = (0.42 + 0.6 * houle + 0.22 * sin(h * 2.1 + f.p)) * l * 0.55, tx = bx + pli, ty = by - l * (1 - 0.13 * Math.abs(houle))
          const c = face ? couleur((tx - X0) / L, (ty + l * 0.5 - Y0) / B) : couleur(0.5 + (u0 - 0.5) / (0.9 + 0.28 * v) + (0.5 - v) * 0.13, v), jour = Math.round((0.62 + 0.2 * houle + 0.3 * (f.t - 0.5)) * 6) / 6, gros = f.k > 0.5 ? 1 : 0, cle = `${c[0] >> 4},${c[1] >> 4},${c[2] >> 4},${jour},${gros}`
          let lot = lots.get(cle); if (!lot) lots.set(cle, (lot = { c, jour, gros, pied: new Path2D(), bout: new Path2D() }))
          const mx = bx + pli * 0.12, my = by - l * 0.55, qx = (mx + tx) / 2, qy = (my + ty) / 2, sx = (bx + 2 * mx + tx) / 4, sy = (by + 2 * my + ty) / 4
          lot.pied.moveTo(bx, by); lot.pied.quadraticCurveTo((bx + mx) / 2, (by + my) / 2, sx, sy); lot.bout.moveTo(sx, sy); lot.bout.quadraticCurveTo(qx, qy, tx, ty)
          if (f.t > 0.74) { const q = X((1.5 + 1.8 * f.k) * (face ? 1.5 * z : e)); pointes.moveTo(tx + q, ty); pointes.arc(tx, ty, q, 0, T) }
        }
        for (const { c, jour, gros, pied, bout } of lots.values()) {
          const vif = c.map((x, k) => Math.min(255, (x * (0.66 + 0.5 * jour) + 40 * jour) * (1 - brume) + fond[k] * brume)); g.lineWidth = X((gros ? 4.2 : 2.7) * (face ? 1.7 * z * (z < 1 ? 1.45 : 1) : e))
          g.strokeStyle = rgb(mele(c.map((x, k) => x * 0.42 + fond[k] * 0.32), vif, 0.12), a); g.stroke(pied); g.strokeStyle = rgb(vif, a); g.stroke(bout)
        }
        g.fillStyle = `rgba(255,255,255,${(a * (0.35 + 0.45 * (1 - brume))).toFixed(2)})`; g.fill(pointes)
      })
    }
    const FROID = [CYAN, BLEU, VERT, JAUNE, [60, 170, 250]]
    /** Les vagues : des bandes transparentes qui se croisent, comme une tresse. */
    function vagues(ch, h, a, y0, { or = false, sens = 1, clair = false, ample = 1 } = {}) {
      const L = or ? [C.or[0], C.or[1], [255, 150, 40]] : clair ? [[0, 170, 214], VERT, JAUNE, BLEU] : [CYAN, VERT, BLEU, JAUNE]
      L.forEach((c0, i) => {
        const c = or || clair ? c0 : teinte(ch, 0.2 + i * 0.2, 0.92, c0), P = (u, s) => H * (y0 + 0.012 * i) + sens * H * ample * (0.045 * sin(u * 8.2 + h * (0.5 + i * 0.07) + i * 1.57) + s * (0.012 + 0.036 * (0.5 + 0.5 * sin(u * 8.2 + h * 0.4 + i * 1.57 + PI / 2)))), p = new Path2D()
        for (let q = 0; q <= 48; q++) p.lineTo((q / 48) * W, P(q / 48, -1)); for (let q = 48; q >= 0; q--) p.lineTo((q / 48) * W, P(q / 48, 1)); p.closePath(); g.fillStyle = rgb(c, (clair ? 0.62 : 0.46) * a); g.fill(p)
        g.strokeStyle = rgb(mele(c, BLANC, 0.55), 0.6 * a); g.lineWidth = X(2.2); g.beginPath(); for (let q = 0; q <= 48; q++) g.lineTo((q / 48) * W, P(q / 48, -1)); g.stroke()
      })
    }
    const PLEIN_ECRAN = new Float32Array(48 * 27).fill(1)
    return {
      ombre: [4, 36, 72],
      fond(ch, k, { force, vite, bas }) { eau(force); const h = ch.h * (1 + vite * 2); filaments(nappes(ch, FROID), h, { a: force, haut: bas ? 0.62 : 0.3 }); grainer(ch, k, force, vite); ombrer(k, 0.9 * force, [5, 42, 82]) },
      vif(ch, k) { eau(1, true); filaments(nappes(ch, [[90, 214, 246], [255, 255, 255], [120, 226, 200], [255, 226, 96], [130, 200, 255]]), ch.h, { fond: [120, 196, 230] }); grainer(ch, k, 0.9, 0, false, true); ombrer(k, 0.9, C.vif.nuit) },
      // un drapeau : peint sur les filaments. Seul à l'écran : le champ couché ; sous un tableau, dans une case, sur une marche : de face
      matiere(image, h, x, y, l, b, ch) {
        if (!image) return
        const c = deDrapeau(image), couche = ch && !ch.trous.some((t) => t.droit && !t.serre && !t.plein)
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); eau(1)
        enVrai(() => (couche ? filaments(c, h) : filaments(c, h, { face: [x, y, l, b] })))
        g.restore(); if (couche) grainer(ch, ch.k ?? PLEIN_ECRAN, 0.8, 0)
      },
      fete(ch, k) { grainer(ch, k, 1, 1, true); grainer({ ...ch, h: ch.h + 40 }, k, 1, 1.4, true) },
      // le chiffre dans une coque de radiolaire ; à chaque seconde, les épines poussent
      chiffre(ch, n, f) {
        const plein = new Float32Array(48 * 27).fill(1); eau(1); filaments(nappes(ch, FROID), ch.h * (1 + 0.12 * (5 - n)), { haut: 0.42 }); grainer(ch, plein, 1, 0.3 * (5 - n))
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
