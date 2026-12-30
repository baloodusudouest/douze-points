<script module>
  // la vidéo, chargée d'avance par l'écran télé pendant l'émission : { cle, url } (une à la fois)
  let garde = null
  const adresse = (soiree, version) => `/api/soirees/${soiree}/devoilement/film?v=${version}`
  export async function precharger(soiree, version) {
    const cle = `${soiree}-${version}`
    if (garde?.cle === cle) return
    if (garde?.url) URL.revokeObjectURL(garde.url)
    const ici = (garde = { cle, url: null })
    try {
      const r = await fetch(adresse(soiree, version), { credentials: 'same-origin' })
      if (!r.ok) throw new Error(String(r.status))
      const b = await r.blob()
      if (garde === ici) ici.url = URL.createObjectURL(b)
    } catch { if (garde === ici) garde = null }
  }
</script>
<script>
  // 1.70 : la vidéo du dévoilement, calée sur la musique (`ms()` : où elle en est, null en pause). Au moindre ennui (elle ne se lit pas, elle
  // s'arrête, elle n'arrive pas à suivre), `onpanne` : l'écran en direct, qui tourne dessous, reprend aussitôt.
  import { onMount } from 'svelte'
  import { envoyerVue } from './spectacles/direct.svelte.js'
  let { soiree, film, ms = () => null, onpret = () => {}, onpanne = () => {} } = $props()
  let v = $state(null), pret = $state(false)
  const src = (() => (garde?.cle === `${soiree}-${film.version}` && garde.url) || adresse(soiree, film.version))()
  onMount(() => {
    let boucle = 0, fini = false, retard = performance.now(), saute = -9e9, sauts = 0, avant = null
    const vide = Object.assign(document.createElement('canvas'), { width: 1, height: 1 })
    const panne = (p) => { if (fini) return; fini = true; cancelAnimationFrame(boucle); console.warn(`Vidéo du dévoilement : ${p} ; le direct prend la suite`); try { v?.pause() } catch { /* rien */ } onpanne(p) }
    v.onerror = () => panne('illisible')
    const tour = () => {
      if (fini) return
      boucle = requestAnimationFrame(tour)
      const m = ms(), h = performance.now()
      if (m === null || document.hidden) { if (!v.paused) v.pause(); retard = h; return }
      const vise = Math.min(m / 1000, (v.duration || film.duree) - 0.05), ecart = v.currentTime - vise, fin = vise >= (v.duration || film.duree) - 0.1
      const geste = avant && Math.abs(vise - avant[0] - (h - avant[1]) / 1000) > 0.5       // « Suivant », « Revenir » : la musique a sauté, pas la vidéo
      avant = [vise, h]
      if (geste) { sauts = 0; retard = h; saute = -9e9 }
      if (v.readyState < 2 || v.seeking) { if (h - retard > 2500) panne('trop lente'); return }
      if (Math.abs(ecart) > 0.4 && h - saute > 700) {
        saute = h; if (pret && ++sauts > 8) return panne('elle ne suit pas la musique')
        v.currentTime = vise + 0.08; return
      }
      if (Math.abs(ecart) <= 0.4) { retard = h; if (!pret) { pret = true; onpret() } } else if (h - retard > 2500) return panne('trop lente')
      v.playbackRate = Math.abs(ecart) < 0.04 ? 1 : ecart > 0 ? 0.94 : 1.06
      if (v.paused && !fin) v.play().catch(() => panne('lecture refusée'))
      envoyerVue({ g: vide, d: v }, h)
    }
    boucle = requestAnimationFrame(tour)
    return () => { fini = true; cancelAnimationFrame(boucle); v?.removeAttribute('src') }
  })
</script>

<video bind:this={v} {src} muted playsinline preload="auto" class:pret data-video-devoilement={pret ? 'joue' : 'attente'} aria-hidden="true"></video>

<style>
  video { position: absolute; inset: 0; z-index: 60; width: 100%; height: 100%; object-fit: fill; pointer-events: none; visibility: hidden; background: #000; }
  video.pret { visibility: visible; }
</style>
