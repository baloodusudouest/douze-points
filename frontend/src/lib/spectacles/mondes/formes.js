// 1.79 : ce que savent faire les objets d'un monde : se ranger en drapeau ou en chiffre (S, imageForme, texteForme), voler d'une forme à
// l'autre (V), éclater (X), s'empiler par point (T), encadrer un invité (AU), relier deux jumeaux (LI) ; les places des invités (G), les caméras (CAM).
import { sin, cos, PI, mix, floor, hypot, sqrt, min, max, rvb, R3, cl, R2, R1, TAU, pow, abs, rebond, R4 } from '../outils.js'
export const pix = {}
export const S = {
  plat:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      q.x = u * w
      q.y = v * h
      q.z = o.z || 0
    },
  vague:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const a = o.a ?? 0.7,
        f = o.f ?? 3
      const g = sin(u * f - t * (o.v ?? 2.4) + v * 0.8) * a * (u + 1.2) * 0.5
      q.x = u * w
      q.y = v * h + g * 0.25
      q.z = g
      q.ry = ((-cos(u * f - t * (o.v ?? 2.4) + v * 0.8) * a * f) / w) * 0.8
    },
  cylindre:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const R5 = o.r ?? 12,
        s = o.creux ? -1 : 1,
        a = (u * w) / R5
      q.x = sin(a) * R5
      q.z = s * (cos(a) - 1) * R5
      q.y = v * h
      q.ry = s * a
    },
  tambour:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const R5 = (w / PI) * (o.k ?? 1),
        a = u * PI + (o.tour ?? 0.5) * t
      q.x = sin(a) * R5
      q.z = cos(a) * R5
      q.y = v * h
      q.ry = a
    },
  sol:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      q.x = u * w
      q.z = -v * h
      q.y = (o.y ?? 0) + sin(u * 4 + t * 2) * sin(v * 3 + t * 1.6) * (o.a ?? 0)
      q.rx = -PI / 2
    },
  pente:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const a = o.i ?? 0.6
      q.x = u * w
      q.y = v * h * cos(a)
      q.z = -v * h * sin(a)
      q.rx = -a
    },
  dome:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const a = u * (o.la ?? 1.1),
        b = v * (o.lb ?? 0.75),
        R5 = o.r ?? w
      q.x = sin(a) * cos(b) * R5
      q.y = sin(b) * R5
      q.z = (cos(a) * cos(b) - 1) * R5 * (o.creux ? -1 : 1)
      q.ry = o.creux ? -a : a
      q.rx = o.creux ? b : -b
    },
  eventail:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const a = u * (o.o ?? 1.15),
        r = mix(o.r0 ?? 3, h * 2 + 1.5, v * 0.5 + 0.5)
      q.x = sin(a) * r
      q.y = cos(a) * r - (o.b ?? h + 1)
      q.z = 0
      q.rz = -a
    },
  marches:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const n = o.n ?? 6,
        k = floor((v * 0.5 + 0.5) * n * 0.999)
      q.x = u * w
      q.y = v * h
      q.z = -k * (o.p ?? 0.9)
    },
  lames:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const n = o.n ?? 9,
        k = floor((u * 0.5 + 0.5) * n * 0.999),
        c = ((k + 0.5) / n) * 2 - 1,
        d = (u - c) * w,
        a = sin(t * (o.v ?? 0.8) + k * 0.6) * (o.a ?? 0.5)
      q.x = c * w + d * cos(a)
      q.z = -d * sin(a)
      q.y = v * h
      q.ry = a
    },
  etages:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const n = o.n ?? 5,
        k = floor((v * 0.5 + 0.5) * n * 0.999)
      q.x = u * w + sin(t * 0.8 + k) * (o.a ?? 0.5)
      q.y = v * h
      q.z = cos(t * 0.7 + k * 1.3) * 0.6
    },
  relief:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      q.x = u * w
      q.y = v * h
      q.z = sin(hypot(u * w, v * h) * (o.f ?? 0.9) - t * (o.v ?? 3)) * (o.a ?? 0.5)
    },
  voile:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const b = cos((u * PI) / 2) * cos((v * PI) / 2) * (o.b ?? 3) * (1 + 0.12 * sin(t * 1.7))
      q.x = u * w
      q.y = v * h
      q.z = b
      q.ry = sin((u * PI) / 2) * 0.7
      q.rx = -sin((v * PI) / 2) * 0.6
    },
  spirale:
    (o = {}) =>
    (u, v, w, h, t, q) => {
      const a = u * PI * (o.n ?? 1) + t * 0.35,
        R5 = o.r ?? 7
      q.x = sin(a) * R5
      q.z = cos(a) * R5
      q.y = v * h + u * (o.m ?? 3)
      q.ry = a
    },
}
export function imageForme(code, N, surf, w, h, reste, o = {}) {
  const px = pix[code] || pix.fr,
    W = 60,
    H = 45,
    part = o.part ?? 1,
    n0 = o.de ?? 0,
    n = floor(N * part),
    rows = Math.round(sqrt((n * h) / w)),
    cols = floor(n / rows),
    cell = (2 * w) / cols
  const dx = o.x || 0,
    dy = o.y || 0,
    dz = o.z || 0,
    A = o.A || [0, 0, 0],
    e = o.e || 1
  return (i, t, q) => {
    const j = i - n0
    if (j < 0 || j >= cols * rows) return reste(i, t, q)
    const c = j % cols,
      r = floor(j / cols)
    const u = ((c + 0.5) / cols) * 2 - 1,
      v = 1 - ((r + 0.5) / rows) * 2
    surf(u, v, w, h, t, q)
    q.x += dx + A[0]
    q.y += dy + A[1]
    q.z += dz + A[2]
    q.s = cell * e
    const k = (min(H - 1, floor(((r + 0.5) / rows) * H)) * W + min(W - 1, floor(((c + 0.5) / cols) * W))) * 3
    q.r = max(px[k], 0.012)
    q.g = max(px[k + 1], 0.012)
    q.b = max(px[k + 2], 0.014)
  }
}
export const caches = /* @__PURE__ */ new Map()
export function pointsTexte(txt, police, graisse, n) {
  const cle = txt + police + n
  if (caches.has(cle)) return caches.get(cle)
  const c = document.createElement('canvas'),
    H = 200
  let x = c.getContext('2d')
  const f = `${graisse} ${H * 0.8}px "${police}"`
  x.font = f
  const L = Math.ceil(x.measureText(txt).width + 24)
  c.width = L
  c.height = H * 1.15
  x = c.getContext('2d')
  x.font = f
  x.textBaseline = 'middle'
  x.textAlign = 'center'
  x.fillStyle = '#fff'
  x.fillText(txt, L / 2, H * 0.6)
  const d = x.getImageData(0, 0, L, c.height).data
  let aire = 0,
    x0 = 1e9,
    x1 = 0,
    y0 = 1e9,
    y1 = 0
  for (let y = 0; y < c.height; y += 2)
    for (let z = 0; z < L; z += 2)
      if (d[(y * L + z) * 4 + 3] > 120) {
        aire += 4
        x0 = min(x0, z)
        x1 = max(x1, z)
        y0 = min(y0, y)
        y1 = max(y1, y)
      }
  let g = sqrt(aire / n),
    pts = []
  for (let essai = 0; essai < 12; essai++) {
    pts = []
    let r = 0
    for (let y = y0 + g / 2; y <= y1; y += g, r++) for (let z = x0 + g / 2 + (r % 2 ? g / 2 : 0); z <= x1; z += g) if (d[(floor(y) * L + floor(z)) * 4 + 3] > 120) pts.push([z, y])
    if (pts.length > n) g *= 1.03
    else if (pts.length < n * 0.93) g *= 0.975
    else break
  }
  const mx = (x0 + x1) / 2,
    my = (y0 + y1) / 2,
    hh = (y1 - y0) / 2 || 1
  const res = { l: (x1 - x0) / 2 / hh, c: g / hh, p: pts.slice(0, n).map((p) => [(p[0] - mx) / hh, (my - p[1]) / hh]) }
  if (caches.size > 160) caches.clear()
  caches.set(cle, res)
  return res
}
export function texteForme(txt, W, N, surf, h, reste, col, o = {}) {
  const n = floor(N * (o.part ?? 0.86)),
    T3 = pointsTexte(txt, W.typo.m || W.typo.f, W.typo.mg || W.typo.g || 400, n)
  let e = h
  if (T3.l * e > (o.lmax ?? 13.5)) e = (o.lmax ?? 13.5) / T3.l
  const A = o.A || [0, 0, 0],
    c1 = rvb(col[0]),
    c = rvb(col[1] || col[0]),
    m = T3.p.length
  return (i, t, q) => {
    if (i >= m) return reste(i, t, q)
    const p = T3.p[i],
      w = T3.l * e
    surf(p[0] / T3.l, p[1], w, e, t, q)
    q.x += A[0] + (o.x || 0)
    q.y += A[1] + (o.y || 0)
    q.z += A[2] + (o.z || 0) + (R3[i] - 0.5) * (o.ep ?? 0.5)
    q.s = T3.c * e * (o.s ?? 1.05)
    const k = cl(p[1] * 0.5 + 0.5 + (R2[i] - 0.5) * 0.25)
    q.r = mix(c[0], c1[0], k)
    q.g = mix(c[1], c1[1], k)
    q.b = mix(c[2], c1[2], k)
  }
}
export const lerp = (a, b, p) => {
  a.x = mix(a.x, b.x, p)
  a.y = mix(a.y, b.y, p)
  a.z = mix(a.z, b.z, p)
  a.s = mix(a.s, b.s, p)
  a.r = mix(a.r, b.r, p)
  a.g = mix(a.g, b.g, p)
  a.b = mix(a.b, b.b, p)
  a.rx = mix(a.rx, b.rx, p)
  a.ry = mix(a.ry, b.ry, p)
  a.rz = mix(a.rz, b.rz, p)
}
export const V = {
  lerp,
  arc:
    (H = 4, tours = 1) =>
    (p, i, a, b) => {
      const e = p * p * (3 - 2 * p),
        k = sin(p * PI)
      lerp(a, b, e)
      a.y += k * H * (0.5 + R1[i])
      a.z += k * 2 * (R2[i] - 0.5)
      a.rx += p * TAU * tours
      a.rz += k * 2
    },
  chute:
    (H = 16) =>
    (p, i, a, b) => {
      if (p < 0.4) {
        const e = p / 0.4
        a.y -= e * e * H
        a.rx += e * 4
      } else {
        const e = (p - 0.4) / 0.6
        const y = b.y + pow(1 - e, 2) * H
        lerp(a, b, 1)
        a.y = y + (e > 0.8 ? abs(sin((e - 0.8) * 15.7)) * 0.25 * (1 - e) * 5 : 0)
        a.rx += (1 - e) * 5
      }
    },
  pousse: () => (p, i, a, b) => {
    if (p < 0.35) {
      a.s *= 1 - p / 0.35
      a.y -= p * 2
    } else {
      const e = rebond((p - 0.35) / 0.65)
      lerp(a, b, 1)
      a.s = b.s * max(e, 0)
      a.y = b.y - (1 - e) * 2.4
      a.ry += (1 - e) * 3
    }
  },
  tourbillon:
    (R5 = 5, n = 1) =>
    (p, i, a, b) => {
      const e = p * p * (3 - 2 * p),
        k = sin(p * PI),
        g = p * TAU * n + R1[i] * TAU
      lerp(a, b, e)
      a.x += cos(g) * R5 * k * (0.4 + R2[i])
      a.z += sin(g) * R5 * k * (0.4 + R2[i])
      a.y += k * (R3[i] - 0.3) * R5 * 0.6
      a.ry += e * 6
    },
  mecanique: () => (p, i, a, b) => {
    const e = (x) => {
      x = cl(x)
      return x * x * (3 - 2 * x)
    }
    const y0 = a.y,
      x0 = a.x,
      z0 = a.z
    lerp(a, b, e(p))
    a.y = mix(y0, b.y, e(p * 3))
    a.x = mix(x0, b.x, e(p * 3 - 1))
    a.z = mix(z0, b.z, e(p * 3 - 2))
  },
  bascule:
    (axe = 'rx', n = 1) =>
    (p, i, a, b) => {
      if (p < 0.5) {
        a[axe] += p * PI * n
      } else {
        lerp(a, b, 1)
        a[axe] -= (1 - p) * PI * n
      }
      a.z += sin(p * PI) * 0.5
    },
  flamme: () => (p, i, a, b, t) => {
    const e = p * p * (3 - 2 * p),
      k = sin(p * PI)
    lerp(a, b, e)
    a.y += k * (2 + R1[i] * 5)
    a.x += sin(t * 6 + i) * k * 0.7
    a.s *= 1 - k * 0.35
    a.r += k * 1.6
    a.g += k * 0.5
  },
  envol: () => (p, i, a, b, t) => {
    const e = p * p * (3 - 2 * p),
      k = sin(p * PI)
    lerp(a, b, e)
    a.x += k * (5 + R1[i] * 6)
    a.y += k * (sin(p * 5 + R2[i] * 6) * 2 + 2)
    a.z += k * (R3[i] - 0.5) * 7
    a.ry += k * 5
    a.rx += k * 3 * R1[i]
  },
  onde:
    (H = 3) =>
    (p, i, a, b) => {
      const e = p * p * (3 - 2 * p)
      lerp(a, b, e)
      a.y += sin(p * PI) * H * sin(b.x * 0.5 + p * 4)
      a.z += sin(p * PI) * H * 0.6
    },
  aspire: () => (p, i, a, b) => {
    const e = p < 0.5 ? 2 * p * p : 1 - 2 * pow(1 - p, 2),
      k = sin(p * PI)
    lerp(a, b, e)
    a.x *= 1 - k * 0.75
    a.y = mix(a.y, 6, k * 0.7)
    a.z -= k * 5
    a.rz += k * 5
    a.s *= 1 - 0.4 * k
  },
  claque: () => (p, i, a, b) => {
    const e = p < 0.5 ? 0 : 1
    const k = p < 0.5 ? p * 2 : (1 - p) * 2
    if (e) lerp(a, b, 1)
    a.s *= 1 - k * 0.92
  },
  roule: () => (p, i, a, b) => {
    const e = p * p * (3 - 2 * p),
      d = b.x - a.x
    lerp(a, b, e)
    a.y = max(0.25, a.y - sin(p * PI) * 6)
    a.rz -= d * e * 0.8
  },
}
export const X = {
  gerbe:
    (F = 9, g = 9) =>
    (i, q, o, A) => {
      const u = R1[i] * TAU,
        v = R2[i] * 1.9 - 0.5,
        f = F * (0.4 + R3[i]) * (R4[i] > 0.45 ? 1 : 0),
        k = q * exp1(q)
      o.x += cos(u) * f * k
      o.y += (v * f + 2) * k * (f ? 1 : 0) - (f ? g * k * k * 0.3 : 0)
      o.z += sin(u) * f * k * 0.8
      o.rx += k * 6
    },
  onde:
    (F = 2.2) =>
    (i, q, o, A) => {
      const d = hypot(o.x - A[0], o.y - A[1]),
        k = Math.exp(-pow((d - q * 14) * 0.55, 2)) * Math.exp(-q * 1.1)
      o.z += k * F
      o.s *= 1 + k * 0.9
      o.r += k * 0.6
      o.g += k * 0.6
      o.b += k * 0.6
    },
  spirale:
    (F = 6) =>
    (i, q, o, A) => {
      const k = sin(cl(q / 1.8) * PI),
        d = R4[i] > 0.4 ? 1 : 0,
        a = q * 5 + R1[i] * TAU
      o.x += cos(a) * F * k * R2[i] * d
      o.z += sin(a) * F * k * R2[i] * d
      o.y += k * 3 * R3[i] * d
    },
  saute:
    (F = 4) =>
    (i, q, o) => {
      const p = cl(q * 1.4 - R1[i] * 0.5)
      o.y += sin(p * PI) * F * R2[i]
      o.rx += p * TAU
    },
  souffle:
    (F = 8) =>
    (i, q, o, A) => {
      const k = sin(cl(q / 1.9) * PI) * (R4[i] > 0.5 ? 1 : 0)
      o.x += k * F * (0.3 + R1[i])
      o.y += k * F * 0.4 * R2[i]
      o.rz += k * 7
    },
  fontaine:
    (F = 11) =>
    (i, q, o, A) => {
      if (R4[i] < 0.5) return
      const p = cl(q / 2.1),
        a = R1[i] * TAU,
        r = p * F * R2[i]
      if (p < 1 && p > 0) {
        const k = sin(p * PI) ** 0.5
        o.x = mix(o.x, A[0] + cos(a) * r, k)
        o.z = mix(o.z, A[2] + sin(a) * r * 0.5, k)
        o.y = mix(o.y, 0.5 + p * F * 3.2 * (1 - p) * (0.6 + R3[i]), k)
      }
    },
}
export const exp1 = (q) => Math.exp(-q * 0.55) * cl((2.2 - q) * 2.2)
export const T = {
  colonne:
    (e = 0.34, l = 2) =>
    (j, o) => {
      const c = j % (l * l),
        r = floor(j / (l * l))
      o.x += ((c % l) - (l - 1) / 2) * e
      o.z += (floor(c / l) - (l - 1) / 2) * e
      o.y += r * e + e / 2
    },
  pyramide:
    (e = 0.4) =>
    (j, o) => {
      let n = 0,
        k = 0
      while (n + k + 1 <= j) {
        n += k + 1
        k++
      }
      const c = j - n
      o.x += (c - k / 2) * e
      o.y += k * e * 0.86 + e / 2
    },
  anneaux:
    (e = 0.36, n = 8) =>
    (j, o) => {
      const a = (j / n) * TAU,
        r = ((e * n) / TAU) * 1.05
      o.x += cos(a) * r
      o.z += sin(a) * r
      o.y += floor(j / n) * e * 0.95 + e / 2
      o.ry = -a
    },
  grappe:
    (e = 0.3) =>
    (j, o) => {
      const a = j * 2.39996,
        r = sqrt(j + 0.5) * e * 0.62
      o.x += cos(a) * r
      o.y += sin(a) * r
      o.z += (j % 3) * e * 0.4
    },
  disque:
    (e = 0.3) =>
    (j, o) => {
      const a = j * 2.39996,
        r = sqrt(j + 0.5) * e * 0.62
      o.x += cos(a) * r
      o.z += sin(a) * r
      o.y += e / 2 + (j % 2) * e * 0.5
    },
  rangee:
    (e = 0.3, n = 1) =>
    (j, o) => {
      o.x += floor(j / n) * e
      o.y += (j % n) * e + e / 2
    },
  ligneZ:
    (e = 0.3, n = 2) =>
    (j, o) => {
      o.z += floor(j / n) * e
      o.x += ((j % n) - (n - 1) / 2) * e
      o.y += e / 2
    },
  mur:
    (e = 0.32, n = 5) =>
    (j, o) => {
      o.x += ((j % n) - (n - 1) / 2) * e
      o.y += floor(j / n) * e + e / 2
    },
  pend:
    (e = 0.32, n = 2) =>
    (j, o) => {
      o.x += ((j % n) - (n - 1) / 2) * e
      o.y -= floor(j / n) * e
    },
  helice:
    (e = 0.2, r = 0.5) =>
    (j, o) => {
      const a = j * 0.55
      o.x += cos(a) * r
      o.z += sin(a) * r
      o.y += j * e * 0.55 + 0.2
      o.ry = -a
    },
  arc:
    (e = 0.3, R5 = 1.1) =>
    (j, o) => {
      const n = 20,
        a = ((j % n) / n) * TAU,
        r = R5 + floor(j / n) * e
      o.x += cos(a) * r
      o.y += sin(a) * r
      o.rz = a
    },
}
export const G = {
  arc:
    (R5 = 9, y = 6, s = 1.35) =>
    (k, n) => {
      const a = n < 2 ? 0 : (k / (n - 1) - 0.5) * 2.2
      return [sin(a) * R5 * 1.15, y + cos(a) * 3 - 2, 3 - cos(a) * 2, s]
    },
  cercle:
    (R5 = 4.6, y = 6.3, s = 1.3) =>
    (k, n) => {
      const a = -PI / 2 + (k / n) * TAU
      return [cos(a) * R5 * 1.75, y + sin(a) * R5, 3, s]
    },
  rangs:
    (l = 5, dx = 4.2, dy = 4.2, y = 8.2, s = 1.6) =>
    (k, n) => {
      const r = floor(k / l),
        c = k % l,
        m = min(l, n - r * l)
      return [(c - (m - 1) / 2) * dx, y - r * dy, 3, s]
    },
  quinconce:
    (dx = 3.1, y = 6, dy = 2, s = 1.6) =>
    (k, n) => [(k - (n - 1) / 2) * dx, y + (k % 2 ? dy : -dy), 3 + (k % 2) * 0.3, s],
  vague:
    (dx = 3.05, y = 6, a = 1.6, s = 1.4) =>
    (k, n) => [(k - (n - 1) / 2) * dx, y + sin(k * 0.9) * a, 3 + cos(k * 0.9), s],
  escalier:
    (dx = 2.9, y0 = 2.6, dy = 0.8, s = 1.35) =>
    (k, n) => [(k - (n - 1) / 2) * dx, y0 + k * dy, 3 - k * 0.1, s],
  triangle:
    (d = 3.5, y = 10.4, s = 1.5) =>
    (k, n) => {
      let r = 0,
        c = k
      while (c > r) {
        c -= r + 1
        r++
      }
      return [(c - r / 2) * d, y - r * d * 0.82, 3 + r * 0.2, s]
    },
  deuxCotes:
    (y = 9.4, dy = 3.1, x = 6.4, s = 1.45) =>
    (k, n) => {
      const c = k % 2 ? 1 : -1,
        r = floor(k / 2)
      return [c * (x + (r % 2) * 3.3), y - r * dy * 0.62, 3, s]
    },
}
export const cams = (a, e, d, ma, me, md, tri = a + 0.32) => ({
  0: [a * 0.4, e, d * 1.12, ma, me, 0],
  1: [0, e * 0.7, d * 0.86, ma * 0.8, me * 0.5, md],
  2: [
    [a, e * 1.6, d * 1.5, ma, me, md * 2],
    [-a, e, d * 1.2, ma, me, md],
    [0, e * 0.8, d, ma * 0.8, me, md],
    [0, e * 0.5, d * 0.8, ma * 0.6, 0, md],
    [a * 0.5, e * 1.3, d * 1.3, -ma, me, 0],
  ],
  3: [
    [-tri, e, d * 0.98, ma * 0.5, 0, md * 0.4],
    [0, e * 0.5, d * 0.9, -ma * 0.4, 0, md * 0.4],
    [tri, e * 1.4, d * 1.02, ma * 0.5, 0, md * 0.4],
  ],
  4: [
    [a, e * 1.2, d * 1.15, ma, me, md],
    [a * 0.5, e * 0.6, d * 0.82, ma, 0, 0],
    [0, e, d * 1.02, ma * 0.5, me, md * 0.5],
  ],
  5: [0, e * 0.5, d * 0.92, ma * 0.4, 0, md],
  6: [0, e * 0.6, d * 0.98, ma * 0.7, 0, 0],
  7: [
    [-a, e, d, ma, me, md],
    [0, e * 0.4, d * 0.85, 0, 0, md * 0.6],
  ],
  8: [
    [0, e + 0.12, d * 1.25, ma * 0.4, 0, 0],
    [0, e + 0.05, d * 1.05, ma * 0.4, 0, 0],
  ],
  9: [
    [tri * 0.7, e, d * 1.02, -ma * 0.5, 0, 0],
    [0, e * 0.6, d * 0.95, ma * 0.5, 0, 0],
    [-tri * 0.7, e * 1.3, d * 1.05, ma * 0.5, 0, 0],
    [0, e * 1.8, d, ma * 0.6, 0, 0],
  ],
  10: [0, e * 0.4, d * 0.9, 0, 0, -d * 0.22],
  11: [
    [-a, e * 0.6, d * 0.9, ma, me, md],
    [a * 0.6, e, d * 0.95, ma * 0.4, 0, 0],
  ],
  12: [a * 0.6, e, d * 0.95, ma, me, 0],
  13: [0, e * 0.4, d * 1.12, ma * 0.5, me * 0.6, -md * 0.6],
  14: [0, e * 0.8, d, ma * 0.6, me * 0.4, 0],
  15: [
    [0, e * 0.7, d * 0.9, ma * 0.6, 0, 0],
    [a * 0.5, e, d * 0.92, -ma * 0.6, 0, 0],
    [-a * 0.5, e * 0.8, d * 0.9, ma * 0.6, 0, 0],
  ],
})
export const CAM = {
  grue: (d = 22) => cams(0.3, 0.2, d, 0.22, 0.22, -5),
  travelling: (d = 22) => cams(0.35, 0.08, d, 0.6, 0, -1),
  frontal: (d = 22) => cams(0.03, 0.03, d, 0.05, 0.02, -4, 0.02),
  orbite: (d = 23) => cams(0.5, 0.15, d, 0.9, 0.05, 0, 0.5),
  ras: (d = 21) => cams(0.25, -0.05, d, 0.3, 0.06, -3),
  plongee: (d = 24) => cams(0.2, 0.55, d, 0.35, 0.1, -3),
  drone: (d = 25) => cams(0.12, 1.12, d, 0.2, 0.08, -4, 0.15),
  epaule: (d = 20) => cams(0.18, 0.1, d, 0.2, 0.12, -2.5),
  iso: (d = 60) => {
    const c = cams(0.55, 0.42, d, 0.06, 0.02, -4, 0.6)
    return c
  },
}
export const poser = (o, x, y, z, s, c, k = 1) => {
  o.x = x
  o.y = y
  o.z = z
  o.s = s
  o.r = c[0] * k
  o.g = c[1] * k
  o.b = c[2] * k
}
export const fig =
  (nom, fn) =>
  (s = 0.3, part = 0.6, o = {}) =>
  (reg) =>
    reg.F(nom + reg.E.m, () => {
      const A = reg.ancre(reg.E.m),
        W = reg.W,
        n = floor(reg.P.N * part),
        c1 = rvb(W.or?.[0] || W.pal[2]),
        c = rvb(W.or?.[1] || W.pal[3])
      return (i, t, q) => {
        if (i >= n) return W.repos(i, t, q)
        fn(i, t, q, i / n, n, o)
        q.x += A[0]
        q.y += A[1]
        q.z += A[2]
        q.s = s * (q.s || 1)
        const k = R4[i]
        q.r = mix(c1[0], c[0], k)
        q.g = mix(c1[1], c[1], k)
        q.b = mix(c1[2], c[2], k)
      }
    })
export const AU = {
  anneau: fig('anneau', (i, t, q, u, n, o) => {
    const a = R1[i] * TAU + t * (o.v ?? 0.4),
      r = (o.r ?? 4.6) + (R2[i] - 0.5) * (o.e ?? 1.6)
    q.x = cos(a) * r * (o.lx ?? 1)
    q.y = sin(a) * r
    q.z = (R3[i] - 0.5) * 2
    q.rz = a
  }),
  soleil: fig('soleil', (i, t, q, u, n, o) => {
    const k = o.k ?? 24,
      a = ((i % k) / k) * TAU + t * (o.v ?? 0.12),
      r = (o.r ?? 4) + (floor(i / k) / (n / k)) * (o.l ?? 6) * (0.75 + 0.25 * sin(t * 2 + (i % k)))
    q.x = cos(a) * r
    q.y = sin(a) * r
    q.z = -1
    q.rz = a
  }),
  fleur: fig('fleur', (i, t, q, u, n, o) => {
    const a = u * TAU * 5 + t * 0.15,
      r = (o.r ?? 4.2) + abs(cos(a * (o.k ?? 4))) * (o.l ?? 3.4) * sqrt(R1[i])
    q.x = cos(a) * r
    q.y = sin(a) * r
    q.z = -R2[i] * 1.5
    q.rz = a
  }),
  cadre: fig('cadre', (i, t, q, u, n, o) => {
    const L = o.lx ?? 5,
      H = o.ly ?? 4.6,
      a = R1[i] * 4,
      c = floor(a),
      f = (a - c) * 2 - 1,
      e = R2[i] * (o.e ?? 1.4)
    q.x = c === 0 ? f * (L + e) : c === 1 ? L + e : c === 2 ? f * (L + e) : -L - e
    q.y = c === 0 ? H + e : c === 2 ? -H - e : f * (H + e)
    q.z = (R3[i] - 0.5) * 0.8
  }),
  arche: fig('arche', (i, t, q, u, n, o) => {
    const a = R1[i],
      R5 = (o.r ?? 5) + R2[i] * 1.6
    if (a < 0.5) {
      const b = a * 2 * PI
      q.x = cos(b) * R5
      q.y = sin(b) * R5 + 1
    } else {
      q.x = (a < 0.75 ? -1 : 1) * R5
      q.y = 1 - ((a * 4) % 1) * 7
    }
    q.z = (R3[i] - 0.5) * 1.5
  }),
  spirale: fig('spirale', (i, t, q, u, n, o) => {
    const a = u * TAU * (o.n ?? 6) - t * (o.v ?? 0.7),
      r = (o.r ?? 3.8) + u * (o.l ?? 6)
    q.x = cos(a) * r
    q.y = sin(a) * r * 0.8
    q.z = -u * 5
    q.rz = a
  }),
  ailes: fig('ailes', (i, t, q, u, n, o) => {
    const c = i % 2 ? 1 : -1,
      a = R1[i] * 1.5 - 0.5,
      r = 4 + R2[i] * (o.l ?? 6) * (0.6 + 0.4 * cos(a)),
      b = sin(t * 1.6) * 0.18
    q.x = c * cos(a + b) * r
    q.y = sin(a + b) * r * 0.9 + 0.6
    q.z = -R2[i] * 2
    q.rz = c * a
  }),
  colonnes: fig('colonnes', (i, t, q, u, n, o) => {
    const k = o.k ?? 6,
      c = i % k,
      x = (c - (k - 1) / 2) * (o.d ?? 2.9)
    q.x = x + (R1[i] - 0.5) * 0.9 + (x < 0 ? -1.6 : 1.6)
    q.y = ((R2[i] + t * (o.v ?? 0.08)) % 1) * 15 - 6.5
    q.z = -1.5 + (R3[i] - 0.5)
  }),
  coupole: fig('coupole', (i, t, q, u, n, o) => {
    const y = R1[i],
      a = R2[i] * TAU + t * 0.25,
      r = sqrt(1 - y * y) * 8
    q.x = cos(a) * r
    q.z = sin(a) * r - 2
    q.y = y * 7 - 1
  }),
}
export const LI = {
  arc: fig('larc', (i, t, q, u, n, o) => {
    const x = R1[i] * 2 - 1
    q.x = x * 6
    q.y = (1 - x * x) * (o.h ?? 4) + (R2[i] - 0.5) * (o.e ?? 1) + 0.5 + sin(x * 5 + t * 2) * 0.2
    q.z = (R3[i] - 0.5) * 1.4
  }),
  helice: fig('lhel', (i, t, q, u, n, o) => {
    const x = R1[i] * 2 - 1,
      a = x * 7 + t * 1.6 + (i % 2) * PI
    q.x = x * 7
    q.y = sin(a) * (o.r ?? 1.7) + 0.6 + (R2[i] - 0.5) * 0.4
    q.z = cos(a) * 1.7
    q.rx = a
  }),
  infini: fig('linf', (i, t, q, u, n, o) => {
    const a = R1[i] * TAU + t * 0.3,
      d = 1 + sin(a) * sin(a)
    q.x = (cos(a) / d) * 9.4 + (R2[i] - 0.5) * 0.8
    q.y = ((sin(a) * cos(a)) / d) * 11 + 0.6 + (R3[i] - 0.5) * 0.8
    q.z = -0.5
  }),
  guirlande: fig('lgui', (i, t, q, u, n, o) => {
    const k = i % 3,
      x = R1[i] * 2 - 1
    q.x = x * 11
    q.y = x * x * (2.4 + k) + 1.5 - k * 2.2 + sin(t + k) * 0.25 + (R2[i] - 0.5) * 0.4
    q.z = -1 + k * 0.4
  }),
  coeur: fig('lco', (i, t, q, u, n, o) => {
    const a = R1[i] * TAU,
      k = (0.86 + 0.14 * R2[i]) * (0.52 + 0.02 * sin(t * 3))
    q.x = 16 * pow(sin(a), 3) * k * 0.85
    q.y = (13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a)) * k * 0.72 + 0.8
    q.z = -1.5 + R3[i]
  }),
  tresse: fig('ltr', (i, t, q, u, n, o) => {
    const x = R1[i] * 2 - 1,
      k = i % 3,
      a = x * 6 + (k * TAU) / 3 + t
    q.x = x * 10
    q.y = sin(a) * 1.2 + 0.6
    q.z = sin(a * 2) * 0.7 - 0.5
    q.rz = cos(a) * 0.6
  }),
}
export const base = {
  podium: [[0, 7.6, 1, 2.6], [-6.6, 5, 1.4, 2.2], [6.6, 4.4, 1.4, 2.2]], cam: CAM.grue(), mises: ['bas', 'gauche', 'droite'], retard: (i, a, b) => b[i], N: 3600, densite: 0.012, serre: 1.3, serreT: 1.2, ancre: [0, 6.2, 0] }
export const monde = (o) => ({ ...base, ...o, cam: { ...(o.style || base.cam), ...(o.cam || {}) } })
