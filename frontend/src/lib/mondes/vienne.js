// 1.51 : 2026 Vienne : la lumière en mouvement
import { C, E } from '../habillage.js'
import { chiffreA, GH, GL, MARCHES, MARCHE_L } from '../coeurs.js'
import { borne, caseDe, couvrir, hasard, libre, lisse, mele, nouvelle, peindreMonde, rgb, sort, T, voiles } from './commun.js'

export function trainees(toile) {
  const g = toile.getContext('2d'), W = toile.width, H = toile.height, ech = H / 1080, X = (x) => x * ech, incl = Math.tan((-13 * Math.PI) / 180)
  const r = hasard(26), police = () => `${E.textes.police.graisse}`
  // les traits se serrent en deux faisceaux, le reste est semé
  const traits = Array.from({ length: 210 }, (_, k) => {
    const f = k < 105 ? 0.86 : k < 160 ? 0.3 : 0.5, d = k < 160 ? (r() + r() + r() - 1.5) * 0.34 : (r() - 0.5) * 1.5
    return { y: f + d, coeur: k < 160 ? 1 - Math.min(1, Math.abs(d) / 0.3) : 0.15, l: 0.22 + r() * 0.75, x: r() * 2, v: 0.03 + r() * 0.09, e: 1 + r() * r() * 6, tirets: r() > 0.5 ? [40 + r() * 260, 10 + r() * 50, 6 + r() * 20, 8 + r() * 26] : null, p: r() * T }
  })
  const feuille = new Path2D('M0 0C14 -34 52 -44 100 0C52 26 18 24 0 0Z')
  const [voile, gv] = nouvelle(GL, GH), ombre = gv.createImageData(GL, GH)
  /** L'ombre douce sous les textes d'un écran plein (un drapeau). */
  function ombrer(k, force) {
    for (let i = 0; i < k.length; i++) { ombre.data[i * 4] = C.nuit[0]; ombre.data[i * 4 + 1] = C.nuit[1]; ombre.data[i * 4 + 2] = C.nuit[2]; ombre.data[i * 4 + 3] = 255 * force * (1 - k[i]) }
    gv.putImageData(ombre, 0, 0); g.globalAlpha = 1; g.imageSmoothingEnabled = true; g.drawImage(voile, 0, 0, W, H)
  }
  function filer(ch, k, { force = 1, bas = 0, plus = 0 } = {}) {
    const h = ch.h, N = 10, s = ch.sujet, couleur = s.couleur, propre = s.propre ?? 0
    g.globalCompositeOperation = 'lighter'; g.lineCap = 'butt'
    traits.forEach((t, j) => {
      const L = t.l * 1.5, x0 = ((t.x + h * (t.v + plus * 0.2)) % (2 + L)) - L * 0.75 - 0.25, scint = 0.72 + 0.28 * Math.sin(h * 1.9 + t.p)
      if (bas && t.y < bas) return
      if (t.tirets) { g.setLineDash(t.tirets.map(X)); g.lineDashOffset = -h * 90 * ech } else g.setLineDash([])
      let teinte = mele(C.attente[j % 3], [255, 240, 200], t.coeur * 0.65)
      if (propre && couleur) { const c = couleur(caseDe(borne(x0 + L / 2), borne(t.y)), h), m = Math.max(60, ...c); teinte = mele(teinte, mele(c.map((x) => (x * 255) / m), [255, 250, 235], t.coeur * 0.4), propre) }
      for (let q = 0; q < N; q++) {
        const u = x0 + (L * q) / N, u2 = u + L / N
        if (u2 < 0 || u > 1) continue
        const y = t.y + ((u - 0.5) * W * incl) / H, y2 = t.y + ((u2 - 0.5) * W * incl) / H, vm = (y + y2) / 2
        if (vm < -0.02 || vm > 1.02) continue
        const a = force * scint * (0.1 + 0.9 * k[caseDe((u + u2) / 2, vm)]) * (0.3 + 0.7 * Math.sin((Math.PI * (q + 0.5)) / N)) * (0.55 + 0.45 * t.coeur)
        g.strokeStyle = rgb(teinte, a); g.lineWidth = X(t.e * (1.45 + plus)); g.beginPath(); g.moveTo(u * W, y * H); g.lineTo(u2 * W + 0.5, y2 * H); g.stroke()
      }
    })
    g.setLineDash([]); g.globalCompositeOperation = 'source-over'
  }
  function courbes(k, h, force) {
    g.globalCompositeOperation = 'lighter'; g.lineCap = 'round'
    for (const [cx, cy, A, B, e, dep] of [[0.5, 1.02, 0.62, 0.44, 5, 0], [0.56, -0.06, 0.74, 0.3, 2.6, 2.4]]) {
      let vu = null
      for (let s = 0; s <= 80; s++) {
        const a = (s / 80) * T + dep, x = (cx + 0.02 * Math.sin(h * 0.35 + dep) + Math.cos(a) * A) * W, y = (cy + Math.sin(a) * B + 0.02 * Math.sin(h * 0.5 + a)) * H
        if (vu && x > -W * 0.05 && x < W * 1.05 && y > -9 && y < H + 9) {
          const z = k[caseDe((x + vu[0]) / 2 / W, (y + vu[1]) / 2 / H)] * force * (0.55 + 0.45 * Math.sin(a - h * 0.6) ** 2)
          if (z > 0.02) for (const [l, o, c] of [[6, 0.08, [159, 212, 255]], [2.6, 0.2, [190, 225, 255]], [1, 0.95, [255, 255, 255]]]) { g.strokeStyle = rgb(c, o * z); g.lineWidth = X(e * l); g.beginPath(); g.moveTo(...vu); g.lineTo(x, y); g.stroke() }
        }
        vu = [x, y]
      }
    }
    g.globalCompositeOperation = 'source-over'
  }
  // un rinceau : une tige en arc et ses feuilles
  function rinceau(x0, y0, R, a0, a1, n, h, k, g0, force) {
    const q = hasard(g0), souffle = 0.03 * Math.sin(h * 0.7 + g0), P = (u) => { const a = a0 + (a1 - a0) * u + souffle * u; return [x0 + Math.cos(a) * R, y0 + Math.sin(a) * R, a] }
    const la = (x, y) => (x < 0 || y < 0 || x > W || y > H ? 0 : k[caseDe(x / W, y / H)]) * force
    g.lineWidth = X(4); g.lineCap = 'round'
    for (let s = 0; s < 24; s++) { const [x, y] = P(s / 24), [x2, y2] = P((s + 1) / 24), z = la(x, y); if (z < 0.02) continue; g.strokeStyle = rgb([240, 182, 90], 0.9 * z); g.beginPath(); g.moveTo(x, y); g.lineTo(x2, y2); g.stroke() }
    for (let j = 0; j < n; j++) {
      const [x, y, a] = P((j + 0.5) / n), taille = R * (0.13 + q() * 0.08) * (1 - 0.35 * (j / n)), m = j % 2 ? 1 : -1, z = la(x, y)
      if (z < 0.6) continue                                    // une feuille est entière ou absente, jamais à moitié éteinte près d'un texte
      g.save(); g.translate(x, y); g.rotate(a + (a1 > a0 ? 1 : -1) * (Math.PI / 2) + m * (0.84 + 0.07 * Math.sin(h * 1.1 + j))); g.scale(taille / 100, taille / 100); g.globalAlpha *= z
      const d = g.createLinearGradient(0, -30, 80, 20); d.addColorStop(0, '#fff3cf'); d.addColorStop(0.5, '#f0b65a'); d.addColorStop(1, '#8a4a1c')
      g.fillStyle = d; g.fill(feuille); g.restore()
    }
  }
  function feuillages(k, h, force = 1) {
    rinceau(-0.02 * W, 1.02 * H, 0.42 * H, -1.5, -0.12, 17, h, k, 3, force); rinceau(-0.05 * W, 1.05 * H, 0.27 * H, -1.4, -0.1, 11, h, k, 5, force)
    rinceau(1.02 * W, -0.02 * H, 0.42 * H, 1.64, 3.02, 17, h, k, 7, force); rinceau(1.05 * W, -0.05 * H, 0.27 * H, 1.74, 3.04, 11, h, k, 9, force)
  }
  // un drapeau tissé de lumière : son image, assombrie, et par-dessus la même au travers de traits qui filent
  const [tissage, gt] = nouvelle(1024, 576), [couche, gc] = nouvelle(W >> 1, H >> 1)
  { const q = hasard(5); gt.lineCap = 'butt'
    for (let j = 0; j < 520; j++) { const y = q() * 576, x = q() * 1024, l = 120 + q() * 620; gt.strokeStyle = `rgba(255,255,255,${(0.35 + q() * 0.65).toFixed(2)})`; gt.lineWidth = 0.8 + q() * q() * 5; for (const d of [-1024, 0]) { gt.beginPath(); gt.moveTo(x + d, y); gt.lineTo(x + d + l, y); gt.stroke() } } }
  function tisser(image, h, x, y, l, H2, fort = 1) {
    if (!image) return
    g.globalAlpha = 0.62; couvrir(g, image, x, y, l, H2); g.globalAlpha = 1
    // à demi-taille : quatre fois moins de points à mêler, et des traits plus doux
    const a = Math.floor(x / 2), b = Math.floor(y / 2), m = Math.min(couche.width - a, Math.ceil(l / 2)), n = Math.min(couche.height - b, Math.ceil(H2 / 2))
    if (m < 1 || n < 1) return
    gc.save(); gc.setTransform(1, 0, 0, 1, 0, 0); gc.beginPath(); gc.rect(a, b, m, n); gc.clip()
    gc.globalCompositeOperation = 'copy'; gc.drawImage(image, x / 2, y / 2, l / 2, H2 / 2); gc.globalCompositeOperation = 'destination-in'
    gc.setTransform(1, incl, 0, 1.55, 0, 0)                                           // penché comme les traînées
    gc.drawImage(tisse(Math.floor((h * 70) % 1024)), 0, 0, couche.width * 1.05, couche.height); gc.restore()
    g.save(); g.globalCompositeOperation = 'lighter'; g.globalAlpha = 0.62 * fort; g.drawImage(couche, a, b, m, n, x, y, l, H2); g.restore()
  }
  const [rouleau, gr] = nouvelle(1024, 576)
  function tisse(d) { gr.globalCompositeOperation = 'copy'; gr.drawImage(tissage, d - 1024, 0); gr.globalCompositeOperation = 'source-over'; gr.drawImage(tissage, d, 0); return rouleau }
  // des points lumineux en cercle, comme des projecteurs suspendus
  function cercle(x, y, rx, ry, n, h, or, a, allumes = n) {
    g.globalCompositeOperation = 'lighter'
    g.strokeStyle = rgb(or, 0.55 * a); g.lineWidth = X(2.4); g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, T); g.stroke()
    for (let p = 0; p < n; p++) {
      const b = (p / n) * T - Math.PI / 2 + h, on = p < allumes, px = x + Math.cos(b) * rx, py = y + Math.sin(b) * ry
      g.fillStyle = rgb(or, (on ? 1 : 0.18) * a); g.beginPath(); g.arc(px, py, X(on ? 5.5 : 3.5), 0, T); g.fill()
      if (on) { g.fillStyle = rgb(or, 0.16 * a); g.beginPath(); g.arc(px, py, X(16), 0, T); g.fill() }
    }
    g.globalCompositeOperation = 'source-over'
  }
  const OR = [255, 226, 160], BLANC = [234, 245, 255], nuit = () => { g.globalAlpha = 1; g.fillStyle = rgb(C.nuit); g.fillRect(0, 0, W, H) }
  const [un, deux] = [new Path2D('M28 34l15-11v60'), new Path2D('M62 38c0-9.5 7-16 16-16s16 6.5 16 15.500c0 7.500-4.500 12.500-12.500 20L62 82h33')]
  const scenes = {
    calme(ch, k) { nuit(); filer(ch, k, { bas: ch.sujet.bas ?? 0 }); courbes(k, ch.h, ch.sujet.bas ? 0 : 1); if (!ch.sujet.bas) feuillages(k, ch.h) },
    drapeau(ch, k) {
      const s = ch.sujet
      nuit(); tisser(s.image, ch.h, 0, 0, W, H); voiles(g, W, H, s)
      if (s.fete) { filer({ ...ch, sujet: { type: 'calme' } }, k, { force: 0.9, plus: 0.6 }) }
      ombrer(k, 0.93)
      if (s.fete) feuillages(k, ch.h)
    },
    mosaique(ch, k) {
      nuit(); filer({ ...ch, sujet: { type: 'calme' } }, k)
      for (const c of ch.sujet.cases) if (c.age > 0) {
        const m = X(9), x = c.x * W + m, y = c.y * H + m, l = c.l * W - 2 * m, h = c.h * H - 2 * m, o = sort(c.age / 0.3)
        g.save(); g.beginPath(); g.rect(x, y, l * o, h); g.clip(); g.fillStyle = rgb(C.nuit); g.fillRect(x, y, l, h); tisser(c.image, ch.h, x, y, l, h); g.restore()
      }
      ombrer(k, 0.9)
    },
    rebours(ch) {
      const { t } = ch.sujet, n = chiffreA(t), f = ch.sujet.calme ? 0.4 : t % 1, plein = new Float32Array(GL * GH).fill(1)
      nuit()
      // un cadran de lumières : elles s'éteignent une à une pendant la seconde ; tout s'emballe à mesure que l'heure approche
      filer({ ...ch, h: ch.h + t * 0.25 }, libre([{ x: 0.3, y: 0.08, l: 0.4, h: 0.84 }], null, 1).map((x, i) => x * plein[i]), { force: 0.45 + 0.1 * (5 - n), plus: 0.1 * (5 - n) })
      cercle(W / 2, H * 0.52, H * 0.42, H * 0.42, 60, 0, OR, 1, Math.ceil(60 * (1 - f)))
      const z = 1 + 0.1 * (1 - sort(f / 0.22)), G = g.createLinearGradient(0, H * 0.2, 0, H * 0.85); G.addColorStop(0, '#fff6e0'); G.addColorStop(1, '#ffb84a')
      g.save(); g.translate(W / 2, H * 0.535); g.scale(z, z); g.globalAlpha = sort(f / 0.12); g.font = `${police()} ${X(700)}px "${E.textes.police.famille}", Georgia, serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = G; g.fillText(String(n), 0, 0); g.restore()
    },
    podium(ch, k) {
      const plein = k
      nuit(); filer({ ...ch, sujet: { type: 'calme' } }, plein, { force: 0.75, bas: 0.55 })
      MARCHES.forEach(({ x, haut, dans }, m) => {
        const o = sort((ch.sujet.k - dans) / 0.6)
        if (o <= 0) return
        const l = MARCHE_L * W * 0.94, X0 = x * W - l / 2, Y = H - (1 - haut) * H * o, or = m === 0 ? OR : BLANC
        g.save(); g.beginPath(); g.rect(X0, Y, l, H - Y); g.clip(); g.fillStyle = rgb(C.nuit); g.fillRect(X0, Y, l, H - Y); tisser(ch.sujet.images[m], ch.h, X0, Y, l, H - Y); g.restore()
        // les faisceaux tombent du cercle de projecteurs
        g.globalCompositeOperation = 'lighter'
        for (let q = 0; q < 6; q++) { const cx = X0 + ((q + 0.5) / 6) * l, d = g.createLinearGradient(0, Y, 0, H); d.addColorStop(0, rgb(or, 0.34 + 0.08 * Math.sin(ch.h * 1.7 + q + m))); d.addColorStop(1, rgb(or, 0)); g.fillStyle = d; g.beginPath(); g.moveTo(cx - l * 0.018, Y); g.lineTo(cx + l * 0.018, Y); g.lineTo(cx + l * 0.06, H); g.lineTo(cx - l * 0.06, H); g.fill() }
        g.globalCompositeOperation = 'source-over'
        cercle(x * W, Y + X(36), l / 2 + X(8), X(24), 34, ch.h * 0.3, or, o); cercle(x * W, Y + X(36), l * 0.29, X(13), 18, -ch.h * 0.3, or, o)
      })
      if (ch.sort) ombrer(k, 0.93)
    },
    douze(ch, k) {
      const { feu, s } = ch.sujet, allume = s === null ? 0 : sort(s / 0.25)
      nuit()
      if (allume) { const z = libre([{ x: 0.34, y: 0.12, l: 0.32, h: 0.54 }, ...ch.trous], null, 1); filer({ ...ch, sujet: { type: 'calme' } }, z, { force: allume, plus: 0.5 * Math.exp(-s) }); feuillages(z, ch.h, allume) }
      g.save(); g.translate(W / 2 - X(61.5 * 8), X(420 - 52.5 * 8)); g.scale(X(8), X(8)); g.lineCap = g.lineJoin = 'round'; g.lineDashOffset = 0
      const part = allume ? 1 : 0.15 + 0.85 * feu
      g.setLineDash([150 * part, 400])
      for (const [l, a, c] of [[16, 0.1, C.or[0]], [11, 0.2, C.or[0]], [7, 1, allume ? [255, 214, 130] : [120, 62, 20]], [2.4, allume, [255, 250, 230]]]) { g.strokeStyle = rgb(c, a * (allume || 0.35 + 0.5 * feu)); g.lineWidth = l; g.stroke(un); g.stroke(deux) }
      g.restore()
    },
  }
  // le passage : un rayon incliné balaie l'écran de gauche à droite
  const bord = (part) => -0.2 * W + lisse(part) * 1.45 * W
  return peindreMonde(g, W, H, {
    scene: (ch, k) => scenes[ch.sujet.type](ch, k),
    ouvrir(part) { const x = bord(part), c = new Path2D(); c.moveTo(-W, 0); c.lineTo(x + W * 0.16, 0); c.lineTo(x - W * 0.16, H); c.lineTo(-W, H); c.closePath(); return c },
    front(part) {
      const x = bord(part), q = hasard(3); g.globalCompositeOperation = 'lighter'; g.lineCap = 'round'
      for (const [l, o, c] of [[120, 0.07, C.or[0]], [46, 0.16, C.or[0]], [9, 0.9, [255, 250, 235]]]) { g.strokeStyle = rgb(c, o * Math.sin(Math.PI * borne(part))); g.lineWidth = X(l); g.beginPath(); g.moveTo(x + W * 0.17, -H * 0.03); g.lineTo(x - W * 0.17, H * 1.03); g.stroke() }
      for (let j = 0; j < 46; j++) { const y = q() * H, l = (0.05 + q() * 0.22) * W, x1 = x + W * 0.16 * (1 - (2 * y) / H); g.strokeStyle = rgb(j % 3 ? C.or[0] : [255, 244, 214], 0.75 * Math.sin(Math.PI * borne(part))); g.lineWidth = X(1 + q() * 5); g.beginPath(); g.moveTo(x1, y); g.lineTo(x1 - l, y - l * incl); g.stroke() }
      g.globalCompositeOperation = 'source-over'
    },
  })
}
