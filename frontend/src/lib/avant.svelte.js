// 1.75 (demande du propriétaire du 31/12/2026) : la vidéo avant le dévoilement, en boucle avec son propre son jusqu'à ce que l'hôte lance. Elle
// traverse deux écrans (l'attente, puis la mise en place des lampes) : son état vit ici, lib/AvantVideo.svelte la dessine par-dessus.
// La boucle est sans coupure : le son est décodé en entier et tourne sur l'horloge audio, l'image muette le suit. Trop lourde, ou sans piste
// lisible : la vidéo joue elle-même son son.
import * as sons from './sons.js'

export const avant = $state({ cle: '', url: '', visible: false, sort: false, panne: '' })
export const cleDe = (v) => (v ? `/api/videos/${v.nom}?v=${v.version}` : '')
const LOURDE = 150 * 1024 * 1024, FONDU = 0.5
let demandee = '', tampon = null, lecture = null, fin = null

/** Lue d'avance pendant l'émission : elle part aussitôt. */
export async function precharger(v) {
  const cle = cleDe(v)
  if (!cle || demandee === cle) return
  demandee = cle; tampon = null
  if (avant.url) URL.revokeObjectURL(avant.url)
  Object.assign(avant, { cle, url: '' })
  try {
    const r = await fetch(cle, { credentials: 'same-origin' })
    if (!r.ok) throw new Error(String(r.status))
    const b = await r.blob()
    if (demandee !== cle) return
    if (b.size <= LOURDE) {
      const ctx = sons.contexte()
      if (ctx) try { const t = await ctx.decodeAudioData(await b.arrayBuffer()); if (demandee === cle) tampon = t } catch { /* pas de piste son lisible */ }
    }
    if (demandee === cle) avant.url = URL.createObjectURL(b)
  } catch { if (demandee === cle) avant.panne = cle }
}

export function montrer(v) {
  precharger(v)
  clearTimeout(fin); fin = null
  avant.sort = false; avant.visible = true
}

/** Au lancement : l'image et le son s'effacent vite, puis le dévoilement est là. */
export function partir() {
  if (!avant.visible || avant.sort) return
  avant.sort = true
  const l = lecture
  lecture = null
  l?.taire(FONDU)
  fin = setTimeout(() => { avant.visible = false; avant.sort = false }, FONDU * 1000)
}

/** Elle ne se lit pas : l'écran d'avant (« On veut les notes ! ») prend la suite. */
export function enPanne() {
  lecture?.taire(0); lecture = null
  Object.assign(avant, { panne: avant.cle, visible: false, sort: false })
}

/** Lance l'image `v` et son son. Rend de quoi arrêter. */
export async function jouer(v) {
  const ctx = sons.contexte()
  let source = null, gain = null, minuterie = 0, debut = 0, tour = 0, muette = false
  v.loop = true
  if (ctx && ctx.state === 'running' && tampon) {
    v.muted = muette = true
    await v.play()
    tour = Math.min(Number.isFinite(v.duration) ? v.duration : tampon.duration, tampon.duration)
    source = ctx.createBufferSource(); gain = ctx.createGain()
    source.buffer = tampon; source.loop = true; source.loopEnd = tour
    source.connect(gain).connect(sons.sortieGenerale() || ctx.destination)
    debut = ctx.currentTime - v.currentTime
    source.start(0, v.currentTime % tour)
    // l'image suit le son : recalée si elle s'écarte, jamais au bord de la boucle
    minuterie = setInterval(() => {
      const ou = (ctx.currentTime - debut) % tour, e = v.currentTime - ou
      if (Math.abs(e) > 0.15 && Math.abs(e) < tour - 0.5 && ou > 0.3 && ou < tour - 0.5) v.currentTime = ou
    }, 500)
  } else {
    const e = sons.etat()
    v.volume = e.actifs && !e.muet ? e.volume : 0
    v.muted = false
    await v.play().catch(() => { v.muted = true; return v.play() })
  }
  const ici = (lecture = {
    taire(s) {
      clearInterval(minuterie)
      if (muette) {
        const t = ctx.currentTime
        gain.gain.setValueAtTime(1, t); gain.gain.linearRampToValueAtTime(0, t + s)
        try { source.stop(t + s + 0.05) } catch { /* déjà */ }
      } else { const pas = v.volume / 10; const id = setInterval(() => { v.volume = Math.max(0, v.volume - pas); if (!v.volume) clearInterval(id) }, s * 100) }
    },
  })
  return () => { if (lecture === ici) { ici.taire(0); lecture = null } }
}
