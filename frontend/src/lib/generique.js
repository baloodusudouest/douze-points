// 1.21 : la vidéo du générique de l'ouverture « tout le monde est là » (Réglages › Vidéos).
//
// Ultron (constat 3) : le générique part longtemps après le dernier clic, et Safari sur iPhone refuse de lire une vidéo
// avec le son sans geste. On « amorce » donc un seul élément vidéo pendant un geste (clic « Démarrer la soirée »,
// « Allumer l'écran télé ») : lu en muet puis arrêté, il garde ensuite le droit de jouer avec le son. L'ouverture
// reprend ce même élément ; si la lecture avec le son échoue quand même, elle passe en muet et propose « Toucher pour
// le son ».

let element = null

function creer() {
  if (element || typeof document === 'undefined') return element
  element = document.createElement('video')
  element.playsInline = true
  element.setAttribute('playsinline', '')
  element.preload = 'metadata'
  element.className = 'generique-video'
  return element
}

/** À appeler dans un geste de l'utilisateur. Sans vidéo déposée (404), rien ne se passe. */
export function amorcer() {
  const v = creer()
  if (!v) return
  try {
    if (!v.src) v.src = `/api/videos/generique?amorce=${Date.now()}`
    v.muted = true
    const p = v.play()
    if (p && p.then) p.then(() => { v.pause(); v.currentTime = 0 }).catch(() => {})
  } catch { /* pas de vidéo : rien */ }
}

/** L'élément vidéo, prêt à lire la version donnée du générique ; 1.22 : ou une autre adresse (le film de l'ouverture,
 * lu par le même élément amorcé). */
export function prendre(version, adresse = null) {
  const v = creer()
  const src = adresse ?? `/api/videos/generique?v=${version || 0}`
  if (!v.src.endsWith(src)) v.src = src
  v.currentTime = 0
  return v
}

/** Lecture avec le son si possible ; sinon en muet. Rend vrai si le son passe. */
export async function lire(v, { muet = false } = {}) {
  v.muted = muet
  try { await v.play(); return !muet } catch { /* son refusé */ }
  v.muted = true
  try { await v.play() } catch { /* même muette : l'appelant passe à la suite sur « error » */ }
  return false
}

/** 1.22 : l'élément tel qu'il est (sans le remettre au début) : « Toucher pour le son » ne relance pas la vidéo. */
export function courant() { return element }

export function arreter() {
  if (!element) return
  try { element.pause() } catch { /* rien */ }
  element.remove()
}
