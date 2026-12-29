// 1.52 : 2014 Copenhague : la pierre taillée. L'écran est une gemme vue de face : la table au milieu, pour les textes, et sa couronne de
// facettes autour, qui prennent la lumière l'une après l'autre quand la pierre tourne, du cyan au magenta. Dehors, ses éclats filent dans le
// noir. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, rgb, sort, T } from './commun.js'

export function prisme(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    const { sin, cos, PI, hypot, max } = Math, r = hasard(14)
    const CYAN = [59, 220, 245], BLEU = [22, 60, 226], VIOLET = [110, 34, 214], MAGENTA = [240, 36, 208], BLANC = [255, 255, 255], NUIT = [4, 5, 26], GAMME = [CYAN, BLEU, VIOLET, MAGENTA]
    const dans = (t) => { t = borne(t) * 3; const i = Math.min(2, Math.floor(t)); return mele(GAMME[i], GAMME[i + 1], t - i) }
    // 1.67 (demande du propriétaire du 29/12/2026) : au compte à rebours, la couronne est sertie de quatre pierres, un quart chacune ; dehors, à côté
    // de chaque pierre, la lumière d'une autre qui tranche avec elle (diamant et émeraude, rubis et lapis…). [ombre, corps, éclat]
    const RUBIS = [[74, 0, 16], [222, 14, 52], [255, 150, 160]], EMERAUDE = [[0, 48, 30], [6, 172, 98], [150, 255, 205]], DIAMANT = [[96, 124, 156], [206, 230, 246], BLANC], LAPIS = [[5, 14, 82], [26, 70, 214], [130, 172, 255]]
    const SERTIES = [EMERAUDE, DIAMANT, RUBIS, LAPIS], DEHORS = [RUBIS, EMERAUDE, LAPIS, DIAMANT], quart = (a) => Math.floor((((a % T) + T) % T) / (T / 4) + 1e-6) % 4
    // la taille : n pans ; rayon et hauteur de la table, des étoiles, du rondiste ; chaque facette est un triangle
    function tailler(n, table) {
      const P = (a, R, z) => ({ a: (a / n) * T, R, z }), F = []
      for (let i = 0; i < n; i++) {
        const t0 = P(i, table, 0.42), t1 = P(i + 1, table, 0.42), e = P(i + 0.5, (table + 1) / 2 + 0.02, 0.25), e0 = P(i - 0.5, (table + 1) / 2 + 0.02, 0.25), g0 = P(i, 1, 0), m = P(i + 0.5, 1.02, 0), g1 = P(i + 1, 1, 0)
        for (const x of [t0, t1, e, e0, g0, m, g1]) x.i = i
        F.push([t0, t1, e], [t0, e, g0], [t0, g0, e0], [e, g0, m], [e, m, g1])
      }
      return F.map((p) => ({ p, h: r(), v: 0.6 + r() }))
    }
    const PIERRE = tailler(12, 0.6), PETITE = tailler(12, 0.7), DRAP = tailler(10, 0.3)
    /** La pierre : `rx`, `ry` ses rayons, `tour` son angle. `encre(facette, éclat)` : sa couleur. Les couleurs vives naissent de la lumière qui passe. */
    function pierre(F, ch, k, a, { cx = W / 2, cy = H / 2, rx, ry, tour, or = false, eclat = 0, traits = 0.5, pierres = null }) {
      const h = ch.h, lx = cos(h * 0.55) * 0.75, ly = sin(h * 0.55) * 0.75
      for (const { p, h: q, v } of F) {
        const s = p.map((e) => ({ x: cos(e.a + tour) * e.R, y: sin(e.a + tour) * e.R, z: e.z })), [u, w, t] = s
        // la normale de la facette, et la lumière qu'elle renvoie
        const ax = w.x - u.x, ay = w.y - u.y, az = w.z - u.z, bx = t.x - u.x, by = t.y - u.y, bz = t.z - u.z; let nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx; const m = hypot(nx, ny, nz) * (nz < 0 ? -1 : 1); nx /= m; ny /= m; nz /= m
        const l = borne(0.5 + 0.62 * (nx * lx + ny * ly)), vif = max(0, sin(h * 0.5 * v + q * 30)) ** 14 * 0.8 + eclat, X0 = s.map((e) => [cx + e.x * rx, cy + e.y * ry]), gx = (X0[0][0] + X0[1][0] + X0[2][0]) / 3, gy = (X0[0][1] + X0[1][1] + X0[2][1]) / 3
        if (gx < -W * 0.15 || gx > W * 1.15 || gy < -H * 0.2 || gy > H * 1.2) continue
        const gemme = pierres?.[Math.floor(p[0].i / 3)], base = gemme ? mele(gemme[0], gemme[1], borne(0.3 + 0.85 * l + (q - 0.5) * 0.3)) : or ? mele([120, 60, 6], C.or[q > 0.5 ? 0 : 1], l) : teinte(ch, borne(gx / W), borne(gy / H), mele(NUIT, dans(borne(q * 0.45 + 0.72 * (0.5 + 0.5 * cos(p[0].a + tour * 2 + h * 0.16)))), 0.2 + 0.72 * l)), clair = mele(base, gemme ? gemme[2] : or ? BLANC : mele(CYAN, BLANC, 0.6), borne(0.12 + 0.5 * l * l + vif)), sombre = mele(base, gemme ? gemme[0] : NUIT, 0.62)
        const d = g.createLinearGradient(...X0[(q * 3) | 0], ...X0[((q * 3) | 0) === 2 ? 0 : ((q * 3) | 0) + 1]); d.addColorStop(0, rgb(clair)); d.addColorStop(0.5, rgb(base)); d.addColorStop(1, rgb(sombre))
        g.globalAlpha = a; g.fillStyle = d; g.beginPath(); X0.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.fill()
        // un reflet à l'intérieur : la facette d'en face, vue à travers
        g.globalAlpha = a * (0.1 + 0.22 * l); g.fillStyle = rgb(q > 0.55 ? (gemme ? gemme[2] : mele(CYAN, BLANC, 0.4)) : gemme ? gemme[0] : NUIT); g.beginPath(); g.moveTo(...X0[0]); g.lineTo((X0[0][0] + X0[1][0]) / 2, (X0[0][1] + X0[1][1]) / 2); g.lineTo(gx + (X0[2][0] - gx) * 0.5, gy + (X0[2][1] - gy) * 0.5); g.fill()
        g.globalAlpha = a * traits * (0.35 + 0.65 * l); g.strokeStyle = rgb(mele(gemme ? gemme[2] : or ? C.or[1] : CYAN, BLANC, 0.55)); g.lineWidth = X(1.6); g.stroke()
      }
      g.globalAlpha = 1
    }
    /** Un éclat à quatre branches, posé sur une arête. */
    function scintille(x, y, R, a, c = BLANC) { if (a < 0.03) return; g.globalAlpha = a; g.fillStyle = rgb(c); g.beginPath(); for (let i = 0; i < 8; i++) { const b = (i / 8) * T, d = i % 2 ? R * 0.07 : i % 4 ? R * 0.55 : R; g.lineTo(x + cos(b) * d, y + sin(b) * d) } g.fill() }
    const feux = Array.from({ length: 26 }, () => ({ a: r() * T, R: 0.56 + r() * 0.5, p: r() * T, v: 0.7 + r() * 1.3, z: 22 + r() * 60 }))
    const etinceler = (ch, k, a, { rx, ry, cy = H / 2, or = false, n = 26 }) => { for (const f of feux.slice(0, n)) { const x = W / 2 + cos(f.a + ch.h * 0.05) * f.R * rx, y = cy + sin(f.a + ch.h * 0.05) * f.R * ry, z = max(0, sin(ch.h * f.v + f.p)) ** 9; scintille(x, y, X(f.z) * (0.6 + 0.6 * z) * (or ? 1.6 : 1), a * z * ici(k, x, y), or ? C.or[1] : BLANC) } g.globalAlpha = 1 }
    // les éclats : des lames de lumière transparentes qui partent de la pierre, à travers le noir
    const lames = Array.from({ length: 34 }, (_, i) => ({ a: (i / 34) * T + r() * 0.12, l: 0.02 + r() * 0.1, c: r(), v: (r() - 0.5) * 0.05, p: r() * T }))
    function eclats(ch, a, { cx = W / 2, cy = H / 2, vite = 0, or = false, quarts = null } = {}) {
      const M = hypot(W, H) * 0.62; g.globalCompositeOperation = 'lighter'
      for (const e of lames) { const b = e.a + ch.h * e.v * (1 + vite * 5), z = a * (0.12 + 0.3 * sin(ch.h * 0.5 + e.p) ** 2), c = quarts !== null ? DEHORS[quart(b - quarts)][e.c > 0.6 ? 2 : 1] : or ? C.or[e.c > 0.5 ? 1 : 0] : dans(e.c), d = g.createRadialGradient(cx, cy, 0, cx, cy, M); d.addColorStop(0, rgb(c, z)); d.addColorStop(0.55, rgb(c, z * 0.8)); d.addColorStop(1, rgb(c, z * 0.12)); g.fillStyle = d; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + cos(b - e.l) * M, cy + sin(b - e.l) * M); g.lineTo(cx + cos(b + e.l) * M, cy + sin(b + e.l) * M); g.fill() }
      g.globalCompositeOperation = 'source-over'
    }
    const nuit = (a) => { const d = g.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, W * 0.62); d.addColorStop(0, '#0c1a6e'); d.addColorStop(0.6, '#070a38'); d.addColorStop(1, rgb(NUIT)); g.globalAlpha = a; g.fillStyle = d; g.fillRect(0, 0, W, H); g.globalAlpha = 1 }
    /** Un polygone régulier : la forme de la table. */
    const table = (n, R, tour, q = 1) => { const p = new Path2D(); for (let i = 0; i < n; i++) p.lineTo(W / 2 + cos((i / n) * T + tour) * R, H / 2 + sin((i / n) * T + tour) * R * q); p.closePath(); return p }
    // 1.67 (demande du propriétaire du 29/12/2026) : ce qu'on lit est dans la pierre, jamais sur sa couronne : elle s'ouvre à la taille des textes.
    // En parts de l'écran : rayons et centre ; la couronne reste visible au bord, même quand un écran est plein.
    const TABLE = 0.6 * cos(PI / 12) * 0.985, LARGE = 0.78, HAUTE = 0.8, PHOTO = { rx: 0.61, ry: 0.58, cy: 0.4, tient: true }
    function ajuster(trous) {
      if (trous === 'photo') return PHOTO
      const l = (trous ?? []).filter((t) => (t.o ?? 1) > 0.15 && t.l > 0 && t.h > 0), f = { rx: 0.55, ry: 0.63, cy: 0.5, tient: true }
      if (!l.length) return f
      const haut = Math.min(...l.map((t) => t.y)), bas = max(...l.map((t) => t.y + t.h)); f.cy = Math.min(0.56, max(0.44, (haut + bas) / 2))
      for (let n = 0; n < 60; n++) {
        let pire = 1, u = 0, v = 0
        for (const t of l) { const x = max(Math.abs(t.x - 0.5), Math.abs(t.x + t.l - 0.5)) / (f.rx * TABLE), y = max(Math.abs(t.y - f.cy), Math.abs(t.y + t.h - f.cy)) / (f.ry * TABLE), d = hypot(x, y); if (d > pire) { pire = d; u = x; v = y } }
        if (pire <= 1) return f
        if (f.rx >= LARGE && f.ry >= HAUTE) break
        if ((u >= v && f.rx < LARGE) || f.ry >= HAUTE) f.rx = Math.min(LARGE, f.rx * 1.02); else f.ry = Math.min(HAUTE, f.ry * 1.02)
      }
      f.tient = false
      return f
    }
    const entre = (a, b, p) => ({ rx: a.rx + (b.rx - a.rx) * p, ry: a.ry + (b.ry - a.ry) * p, cy: a.cy + (b.cy - a.cy) * p, tient: b.tient })
    let posee = null, vue = 0
    /** L'ouverture du moment. Le film dit d'où elle vient et où elle va (`ouvre`) ; à l'écran elle suit les textes, en douceur. */
    function ouverture(ch) {
      let f
      if (ch.ouvre) f = entre(ajuster(ch.ouvre.de), ajuster(ch.ouvre.vers), lisse(borne(ch.ouvre.o)))
      else if (ch.sort && posee) f = posee
      else { const but = ajuster(ch.trous), dt = ch.h - vue; f = posee = posee && dt > 0 && dt < 0.5 ? entre(posee, but, 1 - Math.exp(-dt * 7)) : but; vue = ch.h }
      return { rx: f.rx * W, ry: f.ry * H, cy: f.cy * H, tient: f.tient }
    }
    let floue = null
    /** La photo dans la table de la pierre. Elle la remplit, sans perdre plus de trois dixièmes de sa taille (une photo en hauteur garde ses gens) : le
     * reste est la même photo, floue et sombre. */
    function sertir({ image, alpha, z = 1 }, { cy, rx, ry }, tour) {
      const iw = image.naturalWidth || image.width, ih = image.naturalHeight || image.height, l = 1.2 * rx, h = 1.2 * ry, plein = max(l / iw, h / ih), q = Math.min(plein, Math.min(l / iw, h / ih) * 1.42) * z
      if (floue?.de !== image) { const c = Object.assign(document.createElement('canvas'), { width: 24, height: 16 }), x = c.getContext('2d'); x.drawImage(image, 0, 0, 24, 16); floue = { de: image, c } }
      g.save(); g.beginPath(); for (let i = 0; i < 12; i++) g.lineTo(W / 2 + cos((i / 12) * T + tour) * rx * 0.66, cy + sin((i / 12) * T + tour) * ry * 0.66)
      g.clip(); g.globalAlpha = alpha; g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'
      if (q < plein * 0.99) { g.drawImage(floue.c, W / 2 - (iw * plein * 1.15) / 2, cy - (ih * plein * 1.15) / 2, iw * plein * 1.15, ih * plein * 1.15); g.fillStyle = rgb(NUIT, 0.45); g.fillRect(0, 0, W, H) }
      g.drawImage(image, W / 2 - (iw * q) / 2, cy - (ih * q) / 2, iw * q, ih * q); g.restore()
    }
    return {
      ombre: NUIT,
      fond(ch, k, { force, vite, bas }) {
        nuit(force)
        if (bas) { eclats(ch, force * 0.85, { cx: W * 0.5, cy: H * 1.04, vite }); ombrer(k, 0.95, NUIT); return }
        const o = ouverture(ch), tour = ch.h * 0.045 * (1 + vite)
        eclats(ch, force * 0.8, { vite, cy: o.cy })
        if (ch.serti?.image && ch.serti.alpha > 0) sertir(ch.serti, o, tour)
        pierre(PIERRE, ch, k, force, { ...o, tour }); ombrer(k, (o.tient ? 0.88 : 0.965) * force, NUIT); etinceler(ch, k, force, o)
      },
      // un drapeau taillé dans la pierre : ses couleurs restent, les facettes y jouent en clair et en ombre
      matiere(image, h, x, y, l, b) {
        if (!image) return
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); couvrir(g, image, x, y, l, b)
        const cx = x + l / 2, cy = y + b / 2, R = 0.78, L = h * 0.7
        for (const { p, h: q } of DRAP) for (const [ext, f] of [[1, 1], [2.1, 0.8]]) {
          if (ext > 1 && p[0].R > 0.5) continue
          const s = p.map((e) => [cx + cos(e.a + h * 0.03 + (ext > 1 ? 0.3 : 0)) * e.R * l * R * ext, cy + sin(e.a + h * 0.03 + (ext > 1 ? 0.3 : 0)) * e.R * b * R * ext]), a = (p[0].a + p[1].a + p[2].a) / 3, z = cos(a - L + q * 1.5) * f
          g.fillStyle = z > 0 ? `rgba(255,255,255,${(0.36 * z).toFixed(3)})` : `rgba(4,5,40,${(-0.4 * z).toFixed(3)})`; g.beginPath(); s.forEach((t, i) => (i ? g.lineTo(...t) : g.moveTo(...t))); g.fill()
          if (ext === 1) { g.strokeStyle = 'rgba(255,255,255,.22)'; g.lineWidth = X(1.6); g.stroke() }
        }
        g.restore()
      },
      fete(ch, k) { const o = { rx: W * 0.55, ry: H * 0.63 }; eclats(ch, 1.5, { or: true, vite: 1 }); g.save(); const p = new Path2D(); p.rect(0, 0, W, H); p.addPath(table(12, H * 0.88, ch.h * 0.12, 0.72)); g.clip(p, 'evenodd'); pierre(PIERRE, ch, k, 0.9, { rx: W * 0.7, ry: H * 0.84, tour: ch.h * 0.12, or: true }); g.restore(); ombrer(k, 0.9, NUIT); etinceler({ ...ch, h: ch.h * 1.7 }, k, 1, { ...o, or: true }) },
      // 1.67 : la couronne aux quatre pierres tourne d'un quart de tour à chaque seconde, la lumière du dehors avec elle, et s'allume
      chiffre(ch, n, f) {
        const plein = new Float32Array(48 * 27).fill(1), o = sort(f / 0.45), tour = T / 8 + ((5 - n) - 1 + o) * (T / 4), R = H * 0.66, M = hypot(W, H); nuit(1)
        for (let i = 0; i < 4; i++) { const b = tour + (i * T) / 4, c = DEHORS[i], d = g.createRadialGradient(W / 2, H * 0.52, R * 0.7, W / 2, H * 0.52, M * 0.6); d.addColorStop(0, rgb(c[1], 0.75)); d.addColorStop(1, rgb(c[0], 0.9)); g.fillStyle = d; g.beginPath(); g.moveTo(W / 2, H * 0.52); g.lineTo(W / 2 + cos(b) * M, H * 0.52 + sin(b) * M); g.lineTo(W / 2 + cos(b + T / 8) * M * 1.5, H * 0.52 + sin(b + T / 8) * M * 1.5); g.lineTo(W / 2 + cos(b + T / 4) * M, H * 0.52 + sin(b + T / 4) * M); g.fill() }
        eclats({ ...ch, h: ch.h * 0.4 }, 1.1, { cy: H * 0.52, vite: 0.4, quarts: tour })
        pierre(PETITE, ch, plein, 1, { cx: W / 2, cy: H * 0.52, rx: R, ry: R, tour, eclat: 0.4 * (1 - borne(f / 0.4)), traits: 0.8, pierres: SERTIES })
        const p = new Path2D(); for (let i = 0; i < 12; i++) p.lineTo(W / 2 + cos((i / 12) * T + tour) * R * 0.7, H * 0.52 + sin((i / 12) * T + tour) * R * 0.7); p.closePath()
        g.fillStyle = rgb(NUIT, 0.94); g.fill(p); g.strokeStyle = rgb(BLANC); g.lineWidth = X(4); g.stroke(p)
        g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(540), W / 2, H * 0.52, 1 + 0.1 * (1 - sort(f / 0.2))); for (let i = 0; i < 4; i++) scintille(W / 2 + cos((i * 3 / 12) * T + tour) * R * 0.7, H * 0.52 + sin((i * 3 / 12) * T + tour) * R * 0.7, X(130) * (1 - f * 0.6), 1 - borne(f / 0.8)); g.globalAlpha = 1
      },
      // une marche aux coins taillés
      marche: (x, y, l) => { const p = new Path2D(), c = l * 0.16; p.moveTo(x - l / 2 + c, y); p.lineTo(x + l / 2 - c, y); p.lineTo(x + l / 2, y + c); p.lineTo(x + l / 2, H + 2); p.lineTo(x - l / 2, H + 2); p.lineTo(x - l / 2, y + c); p.closePath(); return p },
      sommet(x, y, l, h, m, ch, forme) { g.strokeStyle = rgb(m ? [CYAN, MAGENTA][m - 1] : C.or[0]); g.lineWidth = X(9); g.lineJoin = 'miter'; g.stroke(forme); const c = l * 0.16; scintille(x + l / 2 - c, y, X(m ? 46 : 78) * (0.7 + 0.3 * sin(ch.h * 2 + m)), 0.95); g.globalAlpha = 1 },
      // le passage : la table s'ouvre en tournant, bordée de lumière
      ouvrir(p) { return table(12, max(1, lisse(p) * hypot(W, H) * 0.56), p * 1.1) },
      front(p) { const R = max(1, lisse(p) * hypot(W, H) * 0.56); for (const [e, c, a] of [[70, BLEU, 0.6], [44, VIOLET, 0.75], [22, MAGENTA, 0.9], [7, BLANC, 1]]) { g.globalAlpha = a; g.strokeStyle = rgb(c); g.lineWidth = X(e); g.stroke(table(12, R, p * 1.1)) } for (let i = 0; i < 12; i += 2) scintille(W / 2 + cos((i / 12) * T + p * 1.1) * R, H / 2 + sin((i / 12) * T + p * 1.1) * R, X(110), 1 - p * 0.5); g.globalAlpha = 1 },
    }
  })
}
