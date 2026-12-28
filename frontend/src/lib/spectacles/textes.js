// Les textes posés par-dessus la 3D : tout en 1920 × 1080, tout ne dépend que du temps donné.
import { cl, floor, max, mix, rebond, sortie } from './outils.js'
export class Textes {
  constructor(x, A, typo) { Object.assign(this, { x, A, sprites: new Map(), typo, D: null }) }
  sprite(t, px, o) {
    const Y = this.typo, sec = o.f === 2, f = sec ? 'Barlow Condensed' : Y.f, g = sec ? 600 : 700, ls = sec ? 0.01 * px : 0
    const cle = `${t}|${px}|${o.c || ''}|${o.f || 1}`
    let v = this.sprites.get(cle)
    if (v) return v
    const c = document.createElement('canvas'), x = c.getContext('2d'), font = `${g} ${px}px "${f}", "Barlow Condensed", Inter, sans-serif`
    x.font = font; x.letterSpacing = ls + 'px'
    const L = x.measureText(t).width, M = px * 0.55
    c.width = Math.ceil(L + 2 * M); c.height = Math.ceil(px * 1.5 + 2 * M)
    x.font = font; x.letterSpacing = ls + 'px'; x.textBaseline = 'middle'
    const y = c.height / 2 + (Y.dy || 0) * px
    x.shadowColor = 'rgba(0,0,0,.92)'; x.shadowBlur = px * 0.32; x.fillStyle = 'rgba(0,0,0,.8)'; x.fillText(t, M, y); x.fillText(t, M, y); x.shadowBlur = 0
    if (o.c) x.fillStyle = o.c
    else if (sec) x.fillStyle = '#fff'
    else { const gr = x.createLinearGradient(0, y - px * 0.42, 0, y + px * 0.42); Y.t.forEach((k, i) => gr.addColorStop(i / max(1, Y.t.length - 1), k)); x.fillStyle = gr }
    x.fillText(t, M, y)
    v = { c, L, M, h: c.height }
    if (this.sprites.size > 420) this.sprites.clear()
    this.sprites.set(cle, v)
    return v
  }
  /** Un texte ; `p` : son entrée (0 à 1), `q` : sa sortie, `al` : g, c ou d, `max` : sa largeur au plus. Rend sa largeur. */
  T(t, x0, y0, px, o = {}) {
    const p = cl(o.p ?? 1), q = cl(o.q ?? 0)
    if (p <= 0 || q >= 1 || !t) return 0
    const X = this.x
    px = Math.max(8, Math.round(px))
    let v = this.sprite(t, px, o)
    if (o.max && v.L > o.max) { px = Math.max(16, floor(px * o.max / v.L)); v = this.sprite(t, px, o) }
    const al = o.al || 'c', gx = x0 - v.M - (al === 'c' ? v.L / 2 : al === 'd' ? v.L : 0), gy = y0 - v.h / 2, avant = X.globalAlpha
    X.save(); X.globalAlpha = avant * (1 - q)
    if (p >= 1) X.drawImage(v.c, gx, gy)
    else {
      const e = sortie(p)
      if (o.an === 'zoom') { const s = mix(1.7, 1, e); X.globalAlpha *= cl(p * 2.5); X.translate(gx + v.c.width / 2, y0); X.scale(s, s); X.drawImage(v.c, -v.c.width / 2, -v.h / 2) }
      else { X.globalAlpha *= cl(p * 2); X.drawImage(v.c, gx, gy + (1 - e) * px * 0.8) }
    }
    X.restore()
    return v.L
  }
  /** Un drapeau net, au bord blanc, de hauteur `h`. */
  puce(code, x, y, h, a = 1) {
    const i = this.A.drapeaux[code]
    if (!i || a <= 0) return
    const X = this.x, w = h * 4 / 3
    X.save(); X.globalAlpha *= cl(a); X.shadowColor = 'rgba(0,0,0,.8)'; X.shadowBlur = h * 0.4; X.fillStyle = '#fff'; X.fillRect(x - w / 2 - 2, y - h / 2 - 2, w + 4, h + 4)
    X.shadowBlur = 0; X.drawImage(i, x - w / 2, y - h / 2, w, h); X.restore()
  }
  /** Le visage d'un invité dans un rond, avec le 12 qu'il a donné. */
  visage(v, x, y, r, k, bord, or) {
    const img = this.A.visages[v]
    if (k <= 0 || !img) return
    const X = this.x
    X.save(); X.translate(x, y); X.scale(k, k); X.beginPath(); X.arc(0, 0, r, 0, Math.PI * 2); X.save(); X.clip(); X.drawImage(img, -r, -r, 2 * r, 2 * r); X.restore()
    X.lineWidth = 6; X.strokeStyle = bord; X.stroke(); X.restore()
    this.T('12', x + r * 0.7, y + r * 0.75, 44 * Math.min(1, r / 46), { c: or })
  }
  /** Le QR code des invités (une image), sur son carton blanc. */
  qr(x, y, s) {
    const q = this.A.qr
    if (!q) return
    const X = this.x
    X.save(); X.shadowColor = 'rgba(0,0,0,.6)'; X.shadowBlur = 40; X.fillStyle = '#fff'; X.beginPath(); X.roundRect(x - s / 2, y - s / 2, s, s, 18); X.fill(); X.shadowBlur = 0
    X.drawImage(q, x - s / 2 + 10, y - s / 2 + 10, s - 20, s - 20); X.restore()
    this.T('Scanne pour entrer', x, y + s / 2 + 44, 42, { f: 2 })
  }
  /** Les points du dernier pays à l'instant t de la remontée (14,65 s) : il part de ses points du jury. */
  score(t) {
    const D = this.D, a = D.pays[D.dernier], J = a.jury, T1 = a.total, S1 = Math.min(T1, Math.max(J, D.gagne && D.classement.length > 1 ? D.pays[D.classement[1]].total : T1 - 1))
    if (t < 0.6) return J
    if (t < 10.6) return floor(mix(J, S1, 1 - Math.pow(1 - (t - 0.6) / 10, 1.7)))
    if (t < 12.4) return S1
    return Math.round(mix(S1, T1, cl((t - 12.4) / 0.7)))
  }
  /** Où en est ce score parmi les pays devant lui : k + 0,96 quand il égale le (k + 1)e. */
  position(s) {
    const D = this.D, L = D.devant.map((i) => D.pays[i].total), J = D.pays[D.dernier].jury, n = L.length
    if (!n) return (s - J) / max(1, D.pays[D.dernier].total - J) * 0.92
    if (s < L[0]) return (s - J) / max(1, L[0] - J) * 0.92
    for (let k = 0; k < n; k++) {
      const a = L[k], b = k + 1 < n ? L[k + 1] : a + 8
      if (s === a && (k + 1 >= n || L[k + 1] !== a)) return k + 0.96
      if (s < b) return k + 1.12 + 0.78 * (s - a) / max(1, b - a)
    }
    return n + 1
  }
}
