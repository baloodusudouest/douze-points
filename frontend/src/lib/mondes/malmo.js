// 1.51 : 2024 Malmö : une aurore boréale, en rideaux
import { drapeauJuste } from '../drapeauJuste.js'
import { C, E, pinceau } from '../habillage.js'
import { chiffreA, MARCHES, MARCHE_L } from '../coeurs.js'
import { borne, caseDe, lisse, mele, peindreMonde, rgb, sort, voiles } from './commun.js'

export function colonnes(toile) {
  const g = pinceau(toile), W = toile.width, H = toile.height, ech = H / 1080, X = (x) => x * ech, N = 24, L = W / N
  const cyclique = (p, x) => { const t = (((x % 1) + 1) % 1) * p.length, n = Math.floor(t); return mele(p[n], p[(n + 1) % p.length], lisse(t - n)) }
  const VERT = [143, 232, 178], VIOLET = [90, 28, 192], BLEU = [70, 90, 232], ROSE = [255, 75, 224]
  const froide = () => [VIOLET, BLEU, C.attente[2], VERT, C.attente[2], ROSE], chaude = () => [C.attente[0], C.attente[1], C.or[0]]
  const nuit = () => {                                                                    // le ciel : presque noir en haut, violet à l'horizon
    const d = g.createLinearGradient(0, 0, 0, H); d.addColorStop(0, rgb(C.nuit)); d.addColorStop(1, '#22084a'); g.globalAlpha = 1; g.fillStyle = d; g.fillRect(0, 0, W, H)
  }
  /** Un rideau : chaque colonne porte sa lumière, plus haute ou plus basse que sa voisine ; vive au pied, elle s'éteint vers le ciel. */
  function rideau(ch, { y0, amp, long, palette, vit, ph, force }) {
    const h = ch.h, s = ch.sujet, propre = s.propre ?? 0
    g.globalCompositeOperation = 'lighter'
    for (let c = 0; c < N; c++) {
      const u = c / N, pied = y0 + amp * Math.sin(u * 5.2 - h * vit + ph) + amp * 0.45 * Math.sin(u * 11 + h * vit * 1.7 + ph), haut = pied - long * (0.75 + 0.25 * Math.sin(u * 7 + h * 0.5 + ph))
      const eclat = Math.min(1, force * (0.7 + 0.3 * Math.sin(u * 9 - h * 0.9 + ph) * Math.sin(u * 23 + h * 1.3)))
      const t = (v) => { const z = cyclique(palette, u * 0.9 + v * 0.45 - h * 0.05 + ph); return propre && s.couleur ? mele(z, s.couleur(caseDe(u + 0.5 / N, borne(pied + (v - 0.6) * 0.5)), h), propre) : z }
      const d = g.createLinearGradient(0, haut * H, 0, (pied + 0.07) * H)
      d.addColorStop(0, rgb(t(0), 0)); d.addColorStop(0.45, rgb(t(0.35), 0.42 * eclat)); d.addColorStop(0.88, rgb(t(0.8), 0.95 * eclat)); d.addColorStop(0.93, rgb(mele(t(1), [255, 255, 255], 0.45), eclat)); d.addColorStop(1, rgb(t(1), 0))
      g.fillStyle = d; g.fillRect(c * L, haut * H, L + 0.6, (pied + 0.07 - haut) * H)
    }
    g.globalCompositeOperation = 'source-over'
  }
  /** Derrière un texte, les colonnes baissent la lumière : le rideau s'ouvre, colonne par colonne. */
  function ecarter(trous, force, teinte = C.nuit, large = 0.05) {
    for (let c = 0; c < N; c++) for (const t of trous) {
      if (t.plein || t.serre || t.rond) continue
      const marge = t.serre || t.rond ? 0.034 : large
      const u = (c + 0.5) / N, loin = Math.max(0, Math.abs(u - t.x - t.l / 2) - t.l / 2), a = force * (t.o ?? 1) * (1 - lisse((loin - 0.012) / (t.serre || t.rond ? 0.025 : 0.05)))
      if (a < 0.02) continue
      const y0 = (t.y - marge) * H, y1 = (t.y + t.h + marge) * H, f = borne((t.serre || t.rond ? 0.8 * marge : 0.09) / (t.h + 2 * marge)), d = g.createLinearGradient(0, y0, 0, y1)
      d.addColorStop(0, rgb(teinte, 0)); d.addColorStop(f, rgb(teinte, a)); d.addColorStop(1 - f, rgb(teinte, a)); d.addColorStop(1, rgb(teinte, 0))
      g.fillStyle = d; g.fillRect(c * L, y0, L + 0.6, y1 - y0)
    }
  }
  /** Les grands aplats des écrans courts : la couleur glisse d'une colonne à l'autre. */
  function aplats(h, n = 20, palette = chaude(), x = 0, y = 0, l = W, b = H, ph = 0) {
    for (let c = 0; c < n; c++) {
      const d = g.createLinearGradient(0, y, 0, y + b), o = -h * 0.09 + c * 0.075 + 0.05 * Math.sin(c * 1.7) + ph
      for (let q = 0; q <= 6; q++) d.addColorStop(q / 6, rgb(cyclique(palette, o + (q / 6) * 0.75)))
      g.fillStyle = d; g.fillRect(x + (c * l) / n, y, l / n + 0.6, b)
    }
  }
  /** Un drapeau pris dans l'aurore : ses colonnes glissent l'une contre l'autre, la lumière passe de l'une à l'autre. */
  function flotter(image, h, x, y, l, b, n = N, ample = 1) {
    if (!image) return
    image = drapeauJuste(image, l, b)
    const w = image.width, m = image.height
    g.imageSmoothingEnabled = true
    for (let c = 0; c < n; c++) {
      const e = 1.07, dy = ample * 0.028 * b * Math.sin(c * (9 / n) - h * 1.1) , x1 = x + (c * l) / n, z = Math.sin(c * (14 / n) - h * 1.6)
      g.drawImage(image, (c * w) / n, 0, w / n, m, x1, y - ((e - 1) / 2) * b + dy, l / n + 0.6, b * e)
      g.fillStyle = z > 0 ? `rgba(255,255,255,${(z * 0.13).toFixed(3)})` : `rgba(12,6,18,${(-z * 0.22).toFixed(3)})`; g.fillRect(x1, y, l / n + 0.6, b)
    }
  }
  const ecrire = (mot, corps, x, y, z = 1) => { g.save(); g.translate(x, y); g.scale(z, z); g.font = `${E.textes.police.graisse} ${corps}px "${E.textes.police.famille}", sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(mot, 0, 0); g.restore() }
  const AURORE = [{ y0: 0.5, amp: 0.13, long: 0.72, vit: 0.33, ph: 0, force: 1.05 }, { y0: 0.9, amp: 0.1, long: 0.74, vit: 0.45, ph: 2.1, force: 1.3 }]
  const aurore = (ch, f = 1) => { rideau(ch, { ...AURORE[0], palette: froide(), force: AURORE[0].force * f }); rideau(ch, { ...AURORE[1], palette: [...chaude(), ROSE, VIOLET], force: AURORE[1].force * f }) }
  const scenes = {
    calme(ch) {
      if (ch.vif) return aplats(ch.h)
      nuit(); aurore(ch); ecarter(ch.trous, 0.94)
    },
    drapeau(ch) {
      const s = ch.sujet
      nuit(); flotter(s.image, ch.h, 0, 0, W, H); voiles(g, W, H, s)
      if (s.fete) {                                                                        // la victoire : des colonnes d'or montent tout autour
        for (let c = 0; c < N; c++) { const t = (ch.h * (0.22 + 0.13 * ((c * 7) % 5) / 5) + c * 0.37) % 1, d = g.createLinearGradient(0, H * (1.3 - 1.9 * t), 0, H * (1.9 - 1.9 * t)); d.addColorStop(0, rgb(C.or[0], 0)); d.addColorStop(0.1, rgb(C.or[0], 0.8)); d.addColorStop(1, rgb(C.or[1], 0)); if (c % 2) continue; g.fillStyle = d; g.fillRect(c * L, 0, L + 0.6, H) }
      }
      ecarter(ch.trous, 0.95, [18, 6, 42], 0.045)
    },
    mosaique(ch) {
      nuit(); aurore(ch)
      for (const c of ch.sujet.cases) if (c.age > 0) {
        const m = X(9), x = c.x * W + m, y = c.y * H + m, l = c.l * W - 2 * m, h = c.h * H - 2 * m, n = 8
        for (let q = 0; q < n; q++) { const o = sort((c.age - q * 0.03) / 0.28); if (o <= 0) continue; g.save(); g.beginPath(); g.rect(x + (q * l) / n, y + h * (1 - o), l / n + 0.6, h * o); g.clip(); flotter(c.image, ch.h, x, y, l, h, n, 0.6); g.restore() }
      }
      ecarter(ch.trous, 0.95, [18, 6, 42], 0.03)
    },
    rebours(ch) {
      const { t } = ch.sujet, n = chiffreA(t), f = ch.sujet.calme ? 0.3 : t % 1
      nuit()
      // à chaque seconde le rideau se lève, puis retombe colonne par colonne
      for (let c = 0; c < N; c++) {
        const loin = Math.abs(c - (N - 1) / 2) / (N / 2), monte = sort(f / 0.16), tombe = lisse((f - 0.25 - 0.3 * (1 - loin)) / 0.5), y = H * (1 - monte * (1 - 0.86 * tombe))
        const d = g.createLinearGradient(0, y, 0, H), o = n * 0.17 + c * 0.05; for (let q = 0; q <= 4; q++) d.addColorStop(q / 4, rgb(cyclique([VIOLET, ROSE, C.attente[0], VIOLET, BLEU], o + (q / 4) * 0.6)))
        g.fillStyle = d; g.fillRect(c * L, y, L + 0.6, H - y)
      }
      g.fillStyle = '#ffffff'; g.globalAlpha = sort(f / 0.1); ecrire(String(n), X(980), W / 2, H * 0.56, 1 + 0.08 * (1 - sort(f / 0.2))); g.globalAlpha = 1
    },
    podium(ch) {
      g.fillStyle = rgb(C.vif ? C.vif.nuit : C.nuit); g.fillRect(0, 0, W, H)
      MARCHES.forEach(({ x, haut, dans }, m) => {
        const l = MARCHE_L * W, x0 = x * W - l / 2, n = 8, b = (1 - haut) * H
        for (let q = 0; q < n; q++) {                                                        // la marche monte colonne par colonne, du milieu vers les bords
          const o = sort((ch.sujet.k - dans - Math.abs(q - 3.5) * 0.05) / 0.55)
          if (o <= 0) continue
          g.save(); g.beginPath(); g.rect(x0 + (q * l) / n, H - b * o, l / n + 0.6, b * o); g.clip(); flotter(ch.sujet.images[m], ch.h, x0, H - b, l, b, n, 0.5); g.restore()
        }
      })
      if (ch.sort) ecarter(ch.trous, 0.95, C.vif ? C.vif.nuit : C.nuit)
    },
    douze(ch) {
      const { feu, s } = ch.sujet, allume = s === null ? 0 : sort(s / 0.3)
      nuit()
      if (allume) { g.globalAlpha = 1; const b = H * allume; g.save(); g.beginPath(); g.rect(0, H - b, W, b); g.clip(); aplats(ch.h, 20, [C.attente[0], C.attente[1], VIOLET, C.attente[2]]); g.restore(); g.fillStyle = '#ffffff'; ecrire('12', X(760), W / 2, X(420)); ecarter(ch.trous, 0.96) }
      else { rideau(ch, { ...AURORE[1], palette: froide(), force: 0.25 + 0.5 * feu }); g.fillStyle = rgb([255, 255, 255], 0.06 + 0.3 * feu); ecrire('12', X(760), W / 2, X(420)) }
    },
  }
  // le passage : chaque colonne se remplit du bas vers le haut, l'une après l'autre
  const niveau = (c, part) => sort((part * 1.55 - 0.55 * Math.abs(Math.sin(c * 1.9 + 0.6))) / 1)
  return peindreMonde(g, W, H, {
    scene: (ch) => scenes[ch.sujet.type](ch),
    ouvrir(part) { const p = new Path2D(); for (let c = 0; c < N; c++) { const o = niveau(c, part); p.rect(c * L, H * (1 - o), L + 0.6, H * o + 1) } return p },
    front(part, ch) { g.globalCompositeOperation = 'lighter'; for (let c = 0; c < N; c++) { const o = niveau(c, part); if (o <= 0 || o >= 1) continue; const y = H * (1 - o), d = g.createLinearGradient(0, y - X(6), 0, y + X(110)); d.addColorStop(0, 'rgba(255,255,255,.95)'); d.addColorStop(0.1, rgb(C.or[0], 0.7)); d.addColorStop(1, rgb(C.or[0], 0)); g.fillStyle = d; g.fillRect(c * L, y - X(6), L + 0.6, X(116)) } g.globalCompositeOperation = 'source-over'
      // 1.58 : la lumière du passage ne traverse jamais un texte (comme dans les autres mondes)
      if (ch.trous.length && !ch.vif) ecarter(ch.trous, 0.95, [18, 6, 42], 0.045)
    },
  })
}
