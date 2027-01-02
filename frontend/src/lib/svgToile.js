// 1.86 (demande du propriétaire du 02/01/2027) : les dessins SVG du direct (Remontee.svelte, Medaillon.svelte, Rinceau.svelte) repeints sur un canvas, à
// l'heure voulue, pour la vidéo du dévoilement. Le composant reste la seule source du dessin : ici on lit ses balises (g, path, circle, rect, image,
// clipPath, dégradés) et on rejoue ses animations CSS d'après l'heure. Une balise ou une animation neuve là-bas est à ajouter ici.
/** Une courbe de CSS : cubic-bezier(a, b, c, d) à l'instant `x` (0 à 1). */
export function courbe(a, b, c, d) {
  const de = (p, q, s) => 3 * p * s * (1 - s) ** 2 + 3 * q * s * s * (1 - s) + s ** 3
  return (x) => { if (x <= 0) return 0; if (x >= 1) return 1; let g = 0, h = 1; for (let i = 0; i < 24; i++) { const m = (g + h) / 2; if (de(a, c, m) < x) g = m; else h = m } return de(b, d, (g + h) / 2) }
}
const POSER = courbe(0.2, 0.9, 0.2, 1.2), GRANDIR = courbe(0.2, 0.9, 0.2, 1.1), SORTIR = courbe(0.2, 0.9, 0.2, 1.3), EASE_OUT = courbe(0, 0, 0.58, 1), EASE_IN_OUT = courbe(0.42, 0, 0.58, 1)
const borne = (x) => Math.min(1, Math.max(0, x))
const POULS = [[0, 1], [0.08, 1.05], [0.2, 1.005], [0.29, 1.035], [0.45, 1], [1, 1]]
function pouls(u) { let i = 0; while (i < POULS.length - 2 && u >= POULS[i + 1][0]) i++; const [a, x] = POULS[i], [b, y] = POULS[i + 1]; return x + (y - x) * EASE_OUT((u - a) / (b - a)) }

const traces = new Map(), longueurs = new Map(), boites = new Map()
const garder = (m, cle, faire) => { let v = m.get(cle); if (v === undefined) { if (m.size > 4000) m.clear(); m.set(cle, (v = faire())) } return v }
const trace = (d) => garder(traces, d, () => new Path2D(d))
const dansLaPage = (d, f) => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); s.style.cssText = 'position:fixed;left:-9999px;width:10px;height:10px;visibility:hidden'; p.setAttribute('d', d); s.append(p); document.body.append(s); try { return f(p) } finally { s.remove() } }
const longueur = (d) => garder(longueurs, d, () => dansLaPage(d, (p) => p.getTotalLength()))
const boite = (d) => garder(boites, d, () => dansLaPage(d, (p) => { const b = p.getBBox(); return [b.x, b.y, b.width, b.height] }))
function transparente(c, a) {
  if (a >= 1) return c
  let m = /^#([\da-f]{3}|[\da-f]{6})$/i.exec(c)
  if (m) { const x = m[1].length === 3 ? [...m[1]].map((y) => y + y) : m[1].match(/../g); return `rgba(${x.map((y) => parseInt(y, 16)).join(',')},${a})` }
  m = /^rgba?\(([^)]*)\)/.exec(c); if (!m) return c
  const [r, v, b, d = 1] = m[1].split(',').map(Number); return `rgba(${r},${v},${b},${d * a})`
}
const HERITES = ['fill', 'stroke', 'stroke-width', 'fill-opacity', 'stroke-opacity', 'stroke-linecap', 'stroke-linejoin', 'stroke-dasharray']
const DEPART = { fill: '#000', stroke: 'none', 'stroke-width': '1', 'fill-opacity': '1', 'stroke-opacity': '1', 'stroke-linecap': 'butt', 'stroke-linejoin': 'miter', 'stroke-dasharray': 'none', alpha: 1 }

/** Peint `svg` : `base`, la matrice de son repère (viewBox) vers le canvas ; `t`, ms depuis que le composant est apparu ; `couleurs`, les variables
 * « --e-… » de l'habillage ; `images`, adresse → canvas. */
export function peindreSvg(g, svg, { base, t = 1e9, couleurs = {}, images = new Map(), alpha = 1 }) {
  const ref = (v) => { const m = /url\(["']?#([^"')]+)/.exec(v ?? ''); return m ? [...svg.querySelectorAll('[id]')].find((e) => e.id === m[1]) ?? null : null }
  const refs = new Map(), trouver = (v) => { if (!refs.has(v)) refs.set(v, ref(v)); return refs.get(v) }
  const couleur = (v) => { const m = /^var\((--[\w-]+)(?:,\s*([^)]*))?\)$/.exec(v); return m ? couleurs[m[1]] ?? m[2] ?? '#000' : v }
  const nb = (n, a, d = 0) => { const v = n.getAttribute(a); return v === null ? d : parseFloat(v) }
  const style = (n, a) => n.style?.[a] ?? ''
  const poser = (m) => g.setTransform(m.a, m.b, m.c, m.d, m.e, m.f)
  function forme(n) {
    if (n.tagName === 'path') return trace(n.getAttribute('d') ?? '')
    const p = new Path2D()
    if (n.tagName === 'circle') p.arc(nb(n, 'cx'), nb(n, 'cy'), Math.max(0, nb(n, 'r')), 0, 2 * Math.PI)
    else if (n.tagName === 'rect') p.rect(nb(n, 'x'), nb(n, 'y'), Math.max(0, nb(n, 'width')), Math.max(0, nb(n, 'height')))
    return p
  }
  const cadre = (n) => (n.tagName === 'circle' ? [nb(n, 'cx') - nb(n, 'r'), nb(n, 'cy') - nb(n, 'r'), 2 * nb(n, 'r'), 2 * nb(n, 'r')] : n.tagName === 'rect' ? [nb(n, 'x'), nb(n, 'y'), nb(n, 'width'), nb(n, 'height')] : boite(n.getAttribute('d')))
  function degrade(n, d, p, m) {                                            // dans la boîte de la forme, comme objectBoundingBox
    const [x, y, l, h] = cadre(n), v = (a, z) => { const s = d.getAttribute(a); return s === null ? z : s.endsWith('%') ? parseFloat(s) / 100 : parseFloat(s) }
    if (!(l > 0 && h > 0)) return
    const gr = d.tagName === 'linearGradient' ? g.createLinearGradient(v('x1', 0), v('y1', 0), v('x2', 1), v('y2', 0)) : g.createRadialGradient(v('cx', 0.5), v('cy', 0.5), 0, v('cx', 0.5), v('cy', 0.5), v('r', 0.5))
    for (const s of d.querySelectorAll('stop')) gr.addColorStop(borne(nb(s, 'offset')), transparente(couleur(s.getAttribute('stop-color') ?? '#000'), nb(s, 'stop-opacity', 1)))
    g.save(); g.clip(p); poser(m.translate(x, y).scale(l, h)); g.fillStyle = gr; g.fillRect(-0.01, -0.01, 1.02, 1.02); g.restore()
  }
  /** L'animation CSS d'une classe, à l'heure `t` : [matrice, opacité]. */
  function anime(n, m, c) {
    const autour = (x, y, sx, sy, tour = 0) => m.translate(x, y).rotate(tour).scale(sx, sy).translate(-x, -y), [ox, oy] = (style(n, 'transformOrigin').match(/-?[\d.]+/g) ?? [0, 0]).map(Number), retard = style(n, 'animationDelay'), d = (parseFloat(retard) || 0) * (/ms$/.test(retard) ? 1 : 1000)
    if (c.contains('entre')) { const u = (t - d) / 450; if (u < 1) { const k = POSER(u), z = Math.max(0, 0.3 + 0.7 * k); return [autour(ox, oy, z, z), borne(k)] } }
    else if (c.contains('aile')) { const u = Math.max(0, t - d) / 900, k = EASE_IN_OUT(Math.floor(u) % 2 ? 1 - (u % 1) : u % 1); return [autour(ox, oy, 1 - 0.55 * k, 1), 1] }
    else if (c.contains('tourne')) return [autour(50, 50, 1, 1, (t / 60000) * 360), 1]
    else if (c.contains('pouls')) { const z = pouls((t / 1250) % 1); return [autour(50, 50, z, z), 1] }
    else if (c.contains('feuille') && svg.classList.contains('pousse')) { const z = Math.max(0, SORTIR((t - d) / 500)); return [m.scale(z, z), 1] }
    return [m, 1]
  }
  function visiter(n, m, e) {
    const nom = n.tagName
    if (nom === 'defs' || nom === 'clipPath' || nom === 'radialGradient' || nom === 'linearGradient') return
    e = { ...e }
    for (const a of HERITES) { const v = n.getAttribute(a); if (v !== null) e[a] = v }
    e.alpha *= nb(n, 'opacity', 1)
    for (const [, op, args] of (n.getAttribute('transform') ?? '').matchAll(/(\w+)\(([^)]*)\)/g)) {
      const v = args.split(/[\s,]+/).filter(Boolean).map(Number)
      m = op === 'translate' ? m.translate(v[0], v[1] ?? 0) : op === 'scale' ? m.scale(v[0], v[1] ?? v[0]) : op === 'rotate' ? (v.length > 1 ? m.translate(v[1], v[2]).rotate(v[0]).translate(-v[1], -v[2]) : m.rotate(v[0])) : m
    }
    if (n.classList.length) { const [q, a] = anime(n, m, n.classList); m = q; e.alpha *= a }
    if (e.alpha <= 0) return
    const coupe = n.getAttribute('clip-path'), c = coupe && trouver(coupe)
    if (c) { const p = new Path2D(); for (const x of c.children) p.addPath(forme(x)); g.save(); poser(m); g.clip(p) }
    if (nom === 'g') for (const x of n.children) visiter(x, m, e)
    else if (nom === 'image') { const im = images.get(n.getAttribute('href')); if (im) { poser(m); g.globalAlpha = e.alpha; g.drawImage(im, nb(n, 'x'), nb(n, 'y'), nb(n, 'width'), nb(n, 'height')) } }
    else if (nom === 'path' || nom === 'circle' || nom === 'rect') peindre(n, m, e)
    if (c) g.restore()
  }
  function peindre(n, m, e) {
    let p = forme(n)
    poser(m)
    if (e.fill !== 'none') {
      g.globalAlpha = e.alpha * parseFloat(e['fill-opacity'])
      if (e.fill.startsWith('url')) { const d = trouver(e.fill); if (d) degrade(n, d, p, m) } else { g.fillStyle = couleur(e.fill); g.fill(p) }
    }
    const l = parseFloat(e['stroke-width'])
    if (e.stroke === 'none' || !(l > 0)) return
    if (n.getAttribute('vector-effect') === 'non-scaling-stroke') { const q = new Path2D(); q.addPath(p, base.inverse().multiply(m)); p = q; poser(base) }
    g.globalAlpha = e.alpha * parseFloat(e['stroke-opacity']); g.strokeStyle = couleur(e.stroke); g.lineWidth = l; g.lineCap = e['stroke-linecap']; g.lineJoin = e['stroke-linejoin']; g.miterLimit = 4
    const tracee = n.parentNode?.classList?.contains('trace') && n.getAttribute('pathLength')
    if (tracee) {                                                          // la ligne qui se trace (`.trace`)
      const u = EASE_OUT(t / (parseFloat(n.parentNode.style.getPropertyValue('--duree')) || 1)), L = longueur(n.getAttribute('d'))
      if (u <= 0) return
      g.setLineDash(u >= 1 ? [] : [L * u, L * 2])
    } else g.setLineDash(e['stroke-dasharray'] === 'none' ? [] : e['stroke-dasharray'].split(/[\s,]+/).map(Number))
    g.stroke(p); g.setLineDash([])
  }
  g.save()
  let m = base, a = alpha
  if (svg.classList.contains('pousse') && svg.querySelector('.feuille') === null) { const u = t / 700; if (u < 1) { const k = GRANDIR(u), z = Math.max(0, 0.7 + 0.3 * k); m = m.translate(50, 50).scale(z, z).translate(-50, -50); a *= borne(k) } }
  for (const x of svg.children) visiter(x, m, { ...DEPART, alpha: a })
  g.restore()
}
