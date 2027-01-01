// Les textes d'un monde : ceux de tous les décors (../textes.js), avec les polices, les contours, les lueurs et les entrées de chaque monde.
import { Textes } from '../textes.js'
import { cl, floor, max, min, mix, rebond, sortie } from '../outils.js'
const SUITE = '"Barlow Condensed", Inter, sans-serif'
export class TextesMonde extends Textes {
  sprite(t, px, o) {
    const Y = this.typo, sec = o.f === 2, g = sec ? 600 : (Y.g ?? 400), ls = (sec ? 0.01 : (Y.ls ?? 0)) * px, s = Y.caps && !sec ? t.toLocaleUpperCase('fr') : t
    const cle = `${s}|${px}|${o.c || ''}|${o.f || 1}`
    let v = this.sprites.get(cle)
    if (v) return v
    const c = document.createElement('canvas'), x = c.getContext('2d'), font = `${g} ${px}px ${sec ? '' : `"${Y.f}", `}${SUITE}`
    x.font = font; x.letterSpacing = ls + 'px'
    const L = x.measureText(s).width, M = px * 0.55, pos = []
    if (s.length < 40) for (let i = 0; i <= s.length; i++) pos.push(M + x.measureText(s.slice(0, i)).width)
    c.width = Math.ceil(L + 2 * M); c.height = Math.ceil(px * 1.5 + 2 * M)
    x.font = font; x.letterSpacing = ls + 'px'; x.textBaseline = 'middle'; x.lineJoin = 'round'
    const y = c.height / 2 + (sec ? 0 : (Y.dy ?? 0)) * px
    x.shadowColor = 'rgba(0,0,0,.92)'; x.shadowBlur = px * 0.32; x.fillStyle = 'rgba(0,0,0,.8)'; x.fillText(s, M, y); x.fillText(s, M, y); x.shadowBlur = 0
    if (Y.lueur && !sec && !o.c) { x.shadowColor = Y.lueur; x.shadowBlur = px * 0.38; x.fillStyle = Y.lueur; x.fillText(s, M, y); x.shadowBlur = 0 }
    if (Y.trait && !sec) { x.strokeStyle = Y.trait; x.lineWidth = px * (Y.te ?? 0.06); x.strokeText(s, M, y) }
    if (o.c) x.fillStyle = o.c
    else if (sec) x.fillStyle = '#fff'
    else { const gr = x.createLinearGradient(0, y - px * 0.42, 0, y + px * 0.42); Y.t.forEach((k, i) => gr.addColorStop(i / max(1, Y.t.length - 1), k)); x.fillStyle = gr }
    x.fillText(s, M, y)
    v = { c, L, M, pos, h: c.height }
    if (this.sprites.size > 420) this.sprites.clear()
    this.sprites.set(cle, v)
    return v
  }
  T(t, x0, y0, px, o = {}) {
    const p = cl(o.p ?? 1), q = cl(o.q ?? 0)
    if (p <= 0 || q >= 1 || !t) return 0
    const X = this.x
    px = max(8, Math.round(px))
    let v = this.sprite(t, px, o)
    if (o.max && v.L > o.max) { px = max(16, floor(px * o.max / v.L)); v = this.sprite(t, px, o) }
    const al = o.al || 'c', gx = x0 - v.M - (al === 'c' ? v.L / 2 : al === 'd' ? v.L : 0), gy = y0 - v.h / 2, an = o.an || (o.f === 2 ? 'montee' : this.typo.an) || 'montee', fond = X.globalAlpha * (1 - q)
    X.save(); X.globalAlpha = fond
    if (p >= 1) X.drawImage(v.c, gx, gy)
    else {
      const e = sortie(p), n = v.pos.length - 1, milieu = (sx, sy) => { X.translate(gx + v.c.width / 2, y0); X.scale(sx, sy); X.drawImage(v.c, -v.c.width / 2, -v.h / 2) }
      if (['lettres', 'chute', 'machine', 'volets'].includes(an) && n > 0) for (let i = 0; i < n; i++) {
        const a = i ? v.pos[i] : 0, b = i === n - 1 ? v.c.width : v.pos[i + 1], k = cl(p * (1 + n * 0.09) - i * 0.09 * (n > 12 ? 12 / n : 1)), s = an === 'machine' ? 1 : rebond(k), l = b - a
        if (k <= 0 || l <= 0) continue
        X.globalAlpha = fond * (an === 'machine' ? (k > 0.12 ? 1 : 0) : cl(k * 3))
        if (an === 'volets') X.drawImage(v.c, a, 0, l, v.h, gx + a + (l - l * s) / 2, gy, l * s, v.h)
        else X.drawImage(v.c, a, 0, l, v.h, gx + a, gy + (an === 'chute' ? -1 : 1) * (1 - s) * px * 0.9, l, v.h)
      }
      else if (an === 'zoom') { const s = mix(1.7, 1, e); X.globalAlpha = fond * cl(p * 2.5); milieu(s, s) }
      else if (an === 'bascule') milieu(1, max(0.01, rebond(p)))
      else if (an === 'masque') { const w = min(v.c.width, v.c.width * e); if (w > 1) X.drawImage(v.c, 0, 0, w, v.h, gx, gy, w, v.h) }
      else if (an === 'flou') { X.globalAlpha = fond * e; milieu(mix(0.9, 1, e), 1) }
      else { X.globalAlpha = fond * cl(p * 2); X.drawImage(v.c, gx, gy + (1 - e) * px * 0.8) }
    }
    X.restore()
    return v.L
  }
}
