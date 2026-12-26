// 1.51 : 2023 Liverpool : une onde sonore parcourt l'écran, en barres rose, bleue et jaune ; de grands aplats, des textes sur plaque.
import { C } from '../habillage.js'
import { borne, monde, rgb, sort } from './commun.js'

export function barres(toile) {
  return monde(toile, ({ g, W, H, X, ecrire, teinte, ombrer }) => {
    const ROSE = [255, 10, 125], BLEU = [31, 85, 255], JAUNE = [255, 242, 0], BLANC = [255, 255, 255], MARINE = [10, 5, 80]
    /** Le son au point u : des paquets qui voyagent, comme une voix. */
    const son = (u, h, vite = 0) => { const v = (c, l) => Math.exp(-(((((u - c) % 1.4) + 2.1) % 1.4 - 0.7) ** 2) / l); return borne((0.2 + 0.8 * v(h * (0.11 + vite * 0.3), 0.012) + 0.7 * v(h * 0.07 + 0.6, 0.02) + 0.5 * v(-h * 0.09 + 0.2, 0.008)) * (0.55 + 0.45 * Math.abs(Math.sin(u * 61 + h * 2.1) * Math.cos(u * 23 - h * 1.7)))) }
    function onde(y, ample, h, n, couleurs, a, { sens = 0, vite = 0, ch = null } = {}) {
      const l = W / n; g.globalAlpha = a
      for (let i = 0; i < n; i++) { const u = (i + 0.5) / n, z = Math.max(X(7), ample * son(u, h, vite)), c = couleurs[i % couleurs.length]; g.fillStyle = rgb(ch ? teinte(ch, u, borne(y / H), c) : c); g.fillRect(i * l + l * 0.2, sens < 0 ? y - z : sens > 0 ? y : y - z, l * 0.6, sens ? z : 2 * z) }
      g.globalAlpha = 1
    }
    return {
      droit: true, ombre: MARINE,
      fond(ch, k, { force, vite, bas }) { g.fillStyle = rgb(MARINE, force); g.fillRect(0, 0, W, H); if (bas > 0.8) return; if (bas) onde(H, H * 0.26, ch.h, 80, [ROSE, BLEU, JAUNE, BLANC], force, { sens: -1, ch }); else { onde(H * 0.5, H * 0.5, ch.h, 80, [ROSE, BLEU, JAUNE, BLANC], force, { vite, ch }); ombrer(k, 0.985, MARINE) } },
      vif(ch, k) { g.fillStyle = rgb(C.vif.nuit); g.fillRect(0, 0, W, H); onde(H, H * 0.2, ch.h, 80, [ROSE, BLEU, MARINE], 1, { sens: -1 }); onde(0, H * 0.12, ch.h + 7, 80, [BLEU, ROSE, MARINE], 1, { sens: 1 }); ombrer(k, 1, C.vif.nuit) },
      // un drapeau en barres de son : leurs bouts montent et descendent avec la voix
      matiere(image, h, x, y, l, b) {
        if (!image) return
        const n = Math.max(12, Math.round(l / X(40))), w = image.width, m = image.height, e = l / n
        g.fillStyle = rgb(MARINE); g.fillRect(x, y, l, b)
        for (let i = 0; i < n; i++) { const z = 0.8 + 0.2 * Math.abs(Math.sin(i * 0.55 - h * 2.2) * Math.cos(i * 0.21 + h * 1.1)), s = m * (1 - z) * 0.5; g.drawImage(image, (i * w) / n, s, w / n, m * z, x + i * e + e * 0.06, y + (b * (1 - z)) / 2, e * 0.88, b * z) }
      },
      fete(ch) { onde(H, H * 0.34, ch.h * 2, 64, [JAUNE, ROSE, JAUNE, BLANC], 0.95, { sens: -1, vite: 0.6 }) },
      // à chaque seconde, un battement traverse l'écran, puis la ligne redevient presque plate
      chiffre(ch, n, f) {
        g.fillStyle = rgb(ROSE); g.fillRect(0, 0, W, H); const N = 90, l = W / N
        for (let i = 0; i < N; i++) { const u = Math.abs((i + 0.5) / N - 0.5) * 2, p = f * 1.7, z = Math.max(X(5), H * 0.46 * Math.exp(-((u - p) ** 2) / 0.05) * (0.5 + 0.5 * Math.abs(Math.sin(i * 1.9))) * (1 - 0.5 * f)); g.fillStyle = rgb([JAUNE, MARINE, BLANC][i % 3]); g.fillRect(i * l + l * 0.2, H * 0.52 - z, l * 0.6, 2 * z) }
        const z = 1 + 0.06 * (1 - sort(f / 0.2)), a = H * 0.36 * z, b = H * 0.38 * z; g.fillStyle = rgb(MARINE); g.fillRect(W / 2 - a - X(12), H * 0.52 - b - X(12), 2 * a + X(24), 2 * b + X(24)); g.fillStyle = '#ffffff'; g.fillRect(W / 2 - a, H * 0.52 - b, 2 * a, 2 * b)
        g.fillStyle = rgb(MARINE); for (const s of [-1, 1]) { g.beginPath(); g.arc(W / 2 + s * a * 0.88, H * 0.52, X(8), 0, 7); g.fill() } ecrire(String(n), X(740), W / 2, H * 0.52, z)
      },
      sommet(x, y, l, h, m, ch) { const n = 14, e = l / n; for (let i = 0; i < n; i++) { const z = X(20 + 70 * Math.abs(Math.sin(i * 0.9 + ch.h * 3 + m))); g.fillStyle = rgb([ROSE, BLEU, MARINE][i % 3]); g.fillRect(x - l / 2 + i * e + e * 0.15, H - z, e * 0.7, z) } },
      // le passage : des barres s'ouvrent depuis le milieu, l'onde file vers les bords
      ouvrir(p) { const c = new Path2D(), n = 40, l = W / n; for (let i = 0; i < n; i++) { const u = Math.abs((i + 0.5) / n - 0.5) * 2, o = sort((p * 1.5 - 0.5 * u - 0.12 * ((i * 7) % 3) / 3) / 0.75); if (o > 0) c.rect(i * l, (H * (1 - o)) / 2, l + 0.6, H * o) } return c },
      front(p) { const n = 40, l = W / n; for (let i = 0; i < n; i++) { const u = Math.abs((i + 0.5) / n - 0.5) * 2, o = sort((p * 1.5 - 0.5 * u - 0.12 * ((i * 7) % 3) / 3) / 0.75); if (o <= 0 || o >= 0.995) continue; g.fillStyle = rgb([ROSE, BLEU, JAUNE][i % 3]); g.fillRect(i * l + l * 0.15, (H * (1 - o)) / 2 - X(18), l * 0.7, X(36)); g.fillRect(i * l + l * 0.15, (H * (1 + o)) / 2 - X(18), l * 0.7, X(36)) } },
    }
  })
}
