// 1.61 : le dessin des arrivées en grand spectacle. Une seule surface, un seul programme par scène (WebGL 2, sans three.js : rien à
// charger de plus). Les décors sont des images générées une fois pour toutes ; la photo de l'invité ne quitte jamais la maison.
import * as coffre from './coffre.js'
import * as coulee from './coulee.js'
import { doux, graineDe, quiEst, REVELE } from './temps.js'

export const SCENES = { coffre, coulee }
const SOMMET = `#version 300 es
in vec2 p; out vec2 v; void main(){ v = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }`
const COTE = 1024
const image = (src) => new Promise((ok, non) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => non(new Error(`Image illisible : ${src}`)); i.src = src })
const toile = (l, h) => Object.assign(document.createElement('canvas'), { width: l, height: h })

/** Le carré montré : la photo entière en largeur, un peu plus haut que le milieu ; sans photo, l'initiale. */
export function carre(photo, { prenom = '', jury = false } = {}) {
  const c = toile(COTE, COTE), g = c.getContext('2d')
  if (photo) {
    const l = photo.naturalWidth || photo.width, h = photo.naturalHeight || photo.height, e = Math.max(COTE / l, COTE / h)
    g.imageSmoothingQuality = 'high'; g.drawImage(photo, (COTE - l * e) / 2, (COTE - h * e) * 0.3, l * e, h * e)
    return c
  }
  const d = g.createRadialGradient(COTE * 0.4, COTE * 0.35, 60, COTE / 2, COTE / 2, COTE * 0.75)
  for (const [k, x] of (jury ? [[0, '#6b4a1c'], [1, '#1c1008']] : [[0, '#3d4f6b'], [1, '#0c1220']])) d.addColorStop(k, x)
  g.fillStyle = d; g.fillRect(0, 0, COTE, COTE)
  const m = g.createLinearGradient(0, 240, 0, 760)
  for (const [k, x] of (jury ? [[0, '#fff0c4'], [0.5, '#e0aa48'], [1, '#a06a1e']] : [[0, '#ffffff'], [0.5, '#b9c6da'], [1, '#6f7f98']])) m.addColorStop(k, x)
  g.fillStyle = m; g.font = '700 660px "Barlow Condensed", Inter, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'
  g.fillText(([...prenom.trim()][0] || '?').toLocaleUpperCase('fr'), COTE / 2, COTE * 0.5)
  return c
}
function motDuRole(jury) {
  const c = toile(1024, 296), g = c.getContext('2d')
  g.font = '700 190px "Barlow Condensed", Inter, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff'
  g.fillText(jury ? 'Jury' : 'Public', 512, 158)
  return c
}

const lus = new Map()
/** Les décors d'une scène, chargés une seule fois. */
export function precharger(genre) {
  return Promise.all(SCENES[genre].decors.map((n) => { if (!lus.has(n)) { const p = image(`/arrivees/${n}.webp`); lus.set(n, p); p.catch(() => lus.delete(n)) } return lus.get(n).then((i) => [n, i]) }))
}

/** `gens` : [{ prenom, jury, photo }] (photo : image ou null). Lève une erreur si la carte graphique refuse : le sachet prend la suite. */
export async function creer(genre, gens, { largeur = 1920 } = {}) {
  if (globalThis.__DOUZE_POINTS_ARRIVEE?.sans) throw new Error('arrivée en grand spectacle refusée (test)')
  const scene = SCENES[genre], decors = await precharger(genre)
  const c = toile(largeur, Math.round(largeur * 9 / 16)), g = c.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' })
  if (!g) throw new Error('pas de WebGL 2')
  let perdu = false
  c.addEventListener('webglcontextlost', (e) => { e.preventDefault(); perdu = true })
  const pg = g.createProgram()
  for (const [sorte, texte] of [[g.VERTEX_SHADER, SOMMET], [g.FRAGMENT_SHADER, scene.fragment]]) {
    const s = g.createShader(sorte); g.shaderSource(s, texte); g.compileShader(s)
    if (!g.getShaderParameter(s, g.COMPILE_STATUS)) throw new Error(`dessin refusé : ${g.getShaderInfoLog(s)}`)
    g.attachShader(pg, s)
  }
  g.linkProgram(pg)
  if (!g.getProgramParameter(pg, g.LINK_STATUS)) throw new Error(`dessin refusé : ${g.getProgramInfoLog(pg)}`)
  g.useProgram(pg)
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW)
  const ap = g.getAttribLocation(pg, 'p'); g.enableVertexAttribArray(ap); g.vertexAttribPointer(ap, 2, g.FLOAT, false, 0, 0)
  const ou = {}, u = (n) => (ou[n] ??= g.getUniformLocation(pg, n))
  const matiere = (source) => {
    const x = g.createTexture(); g.bindTexture(g.TEXTURE_2D, x); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, source)
    g.generateMipmap(g.TEXTURE_2D)
    for (const [k, val] of [[g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, val)
    return x
  }
  const carres = gens.map((x) => carre(x.photo, x)), photos = carres.map(matiere), roles = genre === 'coulee' ? [true, false].map((j) => matiere(motDuRole(j))) : null
  decors.forEach(([n, i], k) => { const x = matiere(i); g.activeTexture(g.TEXTURE3 + k); g.bindTexture(g.TEXTURE_2D, x); g.uniform1i(u(n), 3 + k); g.activeTexture(g.TEXTURE0) })
  g.uniform1i(u('photoA'), 0); g.uniform1i(u('photoB'), 1); if (roles) g.uniform1i(u('role'), 2)
  for (const [n, val] of Object.entries(scene.matrices ?? {})) g.uniformMatrix3fv(u(n), false, val)
  g.uniform1f(u('R'), REVELE[genre]); g.uniform1f(u('graine'), graineDe(gens[0]?.prenom))
  return {
    toile: c, carres,
    get perdu() { return perdu || g.isContextLost() },
    get largeur() { return c.width },
    taille(l) { c.width = l; c.height = Math.round(l * 9 / 16) },
    peindre(t) {
      const q = quiEst(genre, t, gens.length), R = REVELE[genre], ici = q.m < 0.5 ? q.k : q.suivant
      g.viewport(0, 0, c.width, c.height)
      g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, photos[q.k])
      g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, photos[q.suivant])
      if (roles) { g.activeTexture(g.TEXTURE2); g.bindTexture(g.TEXTURE_2D, roles[gens[ici]?.jury ? 0 : 1]) }
      const ja = gens[q.k]?.jury ? 1 : 0, jb = gens[q.suivant]?.jury ? 1 : 0
      g.uniform2f(u('taille'), c.width, c.height); g.uniform1f(u('t'), t); g.uniform1f(u('m'), q.m); g.uniform1f(u('jury'), ja + (jb - ja) * doux(0.3, 0.7, q.m))
      g.uniform1f(u('chaleur'), Math.max(1 - doux(R - 1.5, R, t), q.m > 0 ? Math.min(doux(0, 0.42, q.m), 1 - doux(0.58, 1, q.m)) : 0))
      g.drawArrays(g.TRIANGLES, 0, 3)
    },
    detruire() { g.getExtension('WEBGL_lose_context')?.loseContext() },
  }
}
