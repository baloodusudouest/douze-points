// 1.67 (demande du propriétaire du 29/12/2026 : « les drapeaux sont étirés, on perd la proportion ») : un drapeau garde ses proportions, quelle que
// soit la place à remplir. Plus large que lui (tout l'écran) : ses bords haut et bas dépassent un peu. Plus haute que lui (une marche du podium) : le
// drapeau entier en haut, sur un socle sombre.
const JEU = 1.15                          // l'étirement qui ne se voit pas
const faits = new WeakMap(), tons = new WeakMap()
// 1.84.2 (vidéo du propriétaire du 02/01/2027 : des marches noires) : la carte graphique peut redémarrer en pleine soirée, et ce qu'elle gardait
// est perdu. `willReadFrequently` : ces images restent dans la mémoire de l'ordinateur ; lire la teinte n'arrête plus la carte à chaque image.
const MEMOIRE = { willReadFrequently: true }
/** La teinte moyenne d'un drapeau, lue une seule fois. */
function teinteDe(image) {
  if (!tons.has(image)) { const g = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', MEMOIRE); g.drawImage(image, 0, 0, 1, 1); tons.set(image, [...g.getImageData(0, 0, 1, 1).data].slice(0, 3)) }
  return tons.get(image)
}

/** `image` (un canvas ou une image chargée) prête à remplir `l` × `b` sans déformation : un canvas aux mêmes proportions que la place. */
export function drapeauJuste(image, l, b) {
  const iw = image?.naturalWidth || image?.width, ih = image?.naturalHeight || image?.height
  if (!iw || !ih || !(l > 0) || !(b > 0)) return image
  const r = l / b, n = iw / ih
  if (r <= n * JEU && r >= n / JEU) return image
  let f = faits.get(image); if (!f) faits.set(image, (f = new Map()))
  const cle = r > n ? Math.round(r * 50) : -Math.round((iw / r) / 2)
  if (f.has(cle)) return f.get(cle)
  const c = Object.assign(document.createElement('canvas'), r > n ? { width: iw, height: Math.max(1, Math.round((iw * JEU) / r)) } : { width: iw, height: Math.max(1, Math.round(iw / r)) }), g = c.getContext('2d', MEMOIRE)
  if (r > n) g.drawImage(image, 0, (c.height - ih) / 2, iw, ih)
  else {                                     // le socle : la teinte moyenne du drapeau, très sombre, sous un filet clair
    const [x, y, z] = teinteDe(image), ton = (q) => `rgb(${[x, y, z].map((v) => Math.round(v * q + 8))})`
    const d = g.createLinearGradient(0, ih, 0, c.height); d.addColorStop(0, ton(0.3)); d.addColorStop(1, ton(0.12)); g.fillStyle = d; g.fillRect(0, 0, iw, c.height)
    g.drawImage(image, 0, 0, iw, ih); g.fillStyle = 'rgba(255,255,255,.55)'; g.fillRect(0, ih, iw, Math.max(1, iw * 0.012))
  }
  if (f.size > 24) f.clear()                 // une marche qui monte passe par toutes les hauteurs
  f.set(cle, c)
  return c
}
/** La même chose pour les cœurs : la hauteur à lire dans le drapeau (0 à 1) et sa lumière (0 : le socle), pour `v` (0 à 1) dans une place de proportions `r`. */
export function lireJuste(v, r, n = 4 / 3) {
  if (r > n * JEU) { const part = (n * JEU) / r; return [0.5 + (v - 0.5) * part, 1] }
  if (r >= n / JEU) return [v, 1]
  const x = (v * n) / r
  return x < 1 ? [x, 1] : [0.999, 0]
}
